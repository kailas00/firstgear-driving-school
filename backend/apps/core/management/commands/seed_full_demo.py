from datetime import date, datetime, time, timedelta

from decouple import config
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import InstructorProfile, User
from apps.billing.models import Payment
from apps.billing.services import create_enrollment_invoice, record_payment
from apps.courses.models import Course
from apps.fleet.models import Breakdown, ServiceRecord, TrafficFine, Vehicle, VehicleDocument
from apps.learners.models import Enrollment, Learner, ParentLink
from apps.lessons.booking import BookingError, SlotTaken, book_lesson, cancel_lesson, submit_report
from apps.lessons.models import Lesson, SkillRating
from apps.notifications.models import Notice
from apps.recovery.engine import FAR_FUTURE_DAYS, create_unavailability
from apps.recovery.models import MaintenanceTask, Unavailability
from apps.recovery.smart import auto_apply
from apps.licensing.models import LicenceRecord, MockTestAttempt, TestAttempt

PUNE_AREAS = [
    "Baner, Pune",
    "Aundh, Pune",
    "Kothrud, Pune",
    "Viman Nagar, Pune",
    "Wakad, Pune",
    "Deccan Gymkhana, Pune",
    "Kalyani Nagar, Pune",
    "Magarpatta, Pune",
    "Koregaon Park, Pune",
    "Shivajinagar, Pune",
]
# A real spot in each area, so pickups land in the right place on the map.
AREA_COORDS = {
    "Baner, Pune": ("18.559000", "73.786800"),
    "Aundh, Pune": ("18.558900", "73.807900"),
    "Kothrud, Pune": ("18.503800", "73.807500"),
    "Viman Nagar, Pune": ("18.567900", "73.914300"),
    "Wakad, Pune": ("18.599100", "73.762900"),
    "Deccan Gymkhana, Pune": ("18.516700", "73.841500"),
    "Kalyani Nagar, Pune": ("18.548600", "73.902300"),
    "Magarpatta, Pune": ("18.515800", "73.927200"),
    "Koregaon Park, Pune": ("18.536200", "73.893900"),
    "Shivajinagar, Pune": ("18.530800", "73.847500"),
}

FIRST_NAMES = [
    "Vivaan", "Saanvi", "Arjun", "Anvi", "Kabir", "Myra", "Reyansh", "Sara",
    "Ishaan", "Ira", "Vihaan", "Aadhya", "Dhruv", "Navya", "Shaurya", "Kiara",
    "Atharva", "Pari", "Pranav", "Rhea", "Kunal", "Tanvi", "Harsh", "Mitali", "Nikhil",
]

LAST_NAMES = [
    "Kulkarni", "Deshmukh", "Patil", "Joshi", "Shinde",
    "Bhosale", "Pawar", "Gokhale", "Rane", "Sawant",
]


class Command(BaseCommand):
    help = "Run all base/demo seeds and top up to a rich, realistic 30-learner demo dataset."

    @transaction.atomic
    def handle(self, *args, **options):
        seed_password = config("SEED_PASSWORD", default="")
        if not seed_password:
            raise CommandError("SEED_PASSWORD environment variable is required.")

        # Login lockout and rate limits keep their counters in this table.
        call_command("createcachetable")
        call_command("vault_init")

        call_command("seed_demo")
        call_command("seed_questions")
        call_command("seed_schedule")
        call_command("seed_sample_documents")

        today = timezone.localdate()
        now = timezone.now()
        tz = timezone.get_current_timezone()

        owner = User.objects.filter(role=User.Role.OWNER).first()
        car_course = Course.objects.get(code=Course.Code.CAR_LEARNER)
        instructors = [
            p.user
            for p in InstructorProfile.objects.select_related("user").filter(
                is_active=True, teaches_car=True
            )
        ]
        cars = list(Vehicle.objects.filter(vehicle_type=Vehicle.VehicleType.CAR).order_by("name"))

        # Top up to 30 learners (using +91900000xxxx test range)
        existing_count = Learner.objects.count()
        learners = list(Learner.objects.select_related("user").order_by("user__username"))
        for i in range(existing_count + 1, 31):
            fname = FIRST_NAMES[(i - 1) % len(FIRST_NAMES)]
            lname = LAST_NAMES[(i - 1) % len(LAST_NAMES)]
            username = f"demo_learner_{i:02d}"
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": fname,
                    "last_name": lname,
                    "email": f"{username}@firstgear.local",
                    "phone": f"+91900000{2000 + i:04d}",
                    "role": User.Role.LEARNER,
                    "gender": User.Gender.FEMALE if i % 2 == 0 else User.Gender.MALE,
                },
            )
            if created:
                user.set_password(seed_password)
                user.save(update_fields=["password"])

            is_minor = i % 7 == 0
            dob = (
                date(today.year - 17, 6, 15)
                if is_minor
                else date(today.year - (19 + (i % 12)), 4, 10)
            )
            learner, _ = Learner.objects.get_or_create(
                user=user,
                defaults={
                    "date_of_birth": dob,
                    "pickup_address": PUNE_AREAS[i % len(PUNE_AREAS)],
                    "pickup_lat": AREA_COORDS[PUNE_AREAS[i % len(PUNE_AREAS)]][0],
                    "pickup_lng": AREA_COORDS[PUNE_AREAS[i % len(PUNE_AREAS)]][1],
                    "prefers_female_instructor": i % 3 == 0,
                },
            )
            learners.append(learner)

            if is_minor:
                p_user, p_created = User.objects.get_or_create(
                    username=f"demo_parent_{i:02d}",
                    defaults={
                        "first_name": "Parent",
                        "last_name": lname,
                        "email": f"demo_parent_{i:02d}@firstgear.local",
                        "phone": f"+91900000{3000 + i:04d}",
                        "role": User.Role.PARENT,
                    },
                )
                if p_created:
                    p_user.set_password(seed_password)
                    p_user.save(update_fields=["password"])
                ParentLink.objects.get_or_create(parent=p_user, learner=learner)

            # Licence records covering WAITING, ELIGIBLE, EXPIRING_SOON, EXPIRED
            ll_offset = (10, 60, 155, 200)[i % 4]
            ll_issued = today - timedelta(days=ll_offset)
            ll_expires = ll_issued + timedelta(days=180)
            lic, _ = LicenceRecord.objects.get_or_create(
                learner=learner,
                defaults={
                    "stage": LicenceRecord.Stage.LL_ISSUED,
                    "ll_number": f"MH12/LL/DEMO/{i:04d}",
                    "ll_issued_on": ll_issued,
                    "ll_expires_on": ll_expires,
                },
            )
            if i % 5 == 0 and not TestAttempt.objects.filter(licence=lic).exists():
                TestAttempt.objects.create(
                    licence=lic,
                    test_date=today - timedelta(days=2),
                    result=TestAttempt.Result.PASSED if i % 10 == 0 else TestAttempt.Result.FAILED,
                )

            # Mock test attempts spanning ~40% to ~90%
            if not MockTestAttempt.objects.filter(learner=learner).exists():
                score = 6 + (i % 9)  # 6..14 out of 15 (40%..93%)
                MockTestAttempt.objects.create(
                    learner=learner,
                    score=score,
                    total=15,
                    taken_at=now - timedelta(days=i % 5),
                )

        # Invoices in every state (PAID, PARTIALLY_PAID, ISSUED)
        for idx, learner in enumerate(learners[:18]):
            enr, _ = Enrollment.objects.get_or_create(
                learner=learner,
                course=car_course,
                defaults={
                    "status": Enrollment.Status.ACTIVE,
                    "lessons_total": 20,
                    "start_date": today - timedelta(days=10),
                    "price_paise": car_course.price_paise,
                },
            )
            if enr.invoices.exists():
                continue
            inv = create_enrollment_invoice(
                enr,
                rto_fee_paise=150000,
                actor=owner,
                split_instalments=True,
            )
            if idx % 3 == 0:
                record_payment(inv, inv.total_paise, Payment.Method.UPI, actor=owner, reference=f"UTR-DEMO-{idx}")
            elif idx % 3 == 1:
                record_payment(inv, inv.total_paise // 2, Payment.Method.CASH, actor=owner, reference=f"CASH-DEMO-{idx}")

        self._fill_diary(learners[:18], today, now, tz)

        # The demo learner always has one unpaid invoice, so "Pay now" has something to pay.
        demo_learner = Learner.objects.filter(user__username="learner1").first()
        if demo_learner and not any(
            i.status in ("ISSUED", "PARTIALLY_PAID") for i in demo_learner.invoices.all()
        ):
            extra_course = Course.objects.get(code=Course.Code.TWO_WHEELER)
            if extra_course:
                extra_enr, _ = Enrollment.objects.get_or_create(
                    learner=demo_learner,
                    course=extra_course,
                    defaults={
                        "status": Enrollment.Status.ACTIVE,
                        "lessons_total": extra_course.lesson_count or 10,
                        "start_date": today,
                        "price_paise": extra_course.price_paise,
                    },
                )
                if not extra_enr.invoices.exists():
                    create_enrollment_invoice(extra_enr, actor=owner)

        # One completed lesson with ratings + one late cancellation + one breakdown & fine
        if len(learners) >= 2 and instructors and cars:
            l_done_start = timezone.make_aware(datetime.combine(today - timedelta(days=1), time(8, 0)), tz)
            if not Lesson.objects.filter(vehicle=cars[0], start=l_done_start).exists():
                done_lesson = Lesson.objects.create(
                    learner=learners[0],
                    instructor=instructors[0],
                    vehicle=cars[0],
                    start=l_done_start,
                    end=l_done_start + timedelta(minutes=45),
                    status=Lesson.Status.SCHEDULED,
                )
                submit_report(
                    done_lesson,
                    written_by=instructors[0],
                    notes="Good clutch and mirror awareness.",
                    ratings=[
                        {"skill": SkillRating.Skill.CLUTCH_CONTROL, "score": 4},
                        {"skill": SkillRating.Skill.STEERING, "score": 4},
                        {"skill": SkillRating.Skill.BRAKING, "score": 5},
                    ],
                )

            late_start = now + timedelta(hours=1)
            if not Lesson.objects.filter(vehicle=cars[1], start=late_start).exists():
                try:
                    enr0 = Enrollment.objects.filter(learner=learners[1], status=Enrollment.Status.ACTIVE).first()
                    if enr0:
                        late_lesson = book_lesson(
                            learners[1],
                            late_start,
                            Vehicle.VehicleType.CAR,
                            instructor=instructors[1 % len(instructors)],
                            vehicle=cars[1],
                            enrollment=enr0,
                        )
                        cancel_lesson(late_lesson, now=now)
                except Exception:
                    pass

            broken, reported = Breakdown.objects.get_or_create(
                vehicle=cars[1],
                description="Flat tyre near Baner",
                defaults={"reported_by": instructors[0], "status": Breakdown.Status.OPEN},
            )
            if reported:
                # The same steps as a real report: the car leaves the road and its lessons move.
                cars[1].status = Vehicle.Status.BROKEN_DOWN
                cars[1].save(update_fields=["status", "updated_at"])
                _, plan = create_unavailability(
                    resource_type=Unavailability.ResourceType.VEHICLE,
                    vehicle=cars[1],
                    start=now,
                    end=now + timedelta(days=FAR_FUTURE_DAYS),
                    reason=Unavailability.Reason.BREAKDOWN,
                    source_ref=f"breakdown:{broken.id}",
                    created_by=instructors[0],
                )
                auto_apply(plan, instructors[0])
            for car, (name, days, km, since) in zip(
                cars, [("Oil change", 90, 5000, 83), ("Brake check", 180, 10000, 120), ("Tyre rotation", None, 8000, 40)]
            ):
                MaintenanceTask.objects.get_or_create(
                    vehicle=car,
                    name=name,
                    defaults={
                        "interval_days": days,
                        "interval_km": km,
                        "last_done_on": today - timedelta(days=since),
                        "last_done_km": max(0, car.odometer_km - km + 900),
                        "next_due_date": today + timedelta(days=days - since) if days else None,
                        "next_due_km": car.odometer_km + 900,
                    },
                )
            # One leave request waiting for the office to say yes or no.
            leave_start = timezone.make_aware(datetime.combine(today + timedelta(days=6), time(0, 0)), tz)
            if not Unavailability.objects.filter(
                instructor=instructors[-1], reason=Unavailability.Reason.LEAVE
            ).exists():
                Unavailability.objects.create(
                    resource_type=Unavailability.ResourceType.INSTRUCTOR,
                    instructor=instructors[-1],
                    start=leave_start,
                    end=leave_start + timedelta(days=2, minutes=-1),
                    reason=Unavailability.Reason.LEAVE,
                    active=False,
                    created_by=instructors[-1],
                )
            TrafficFine.objects.get_or_create(
                challan_number="MH12-DEMO-9001",
                defaults={
                    "vehicle": cars[0],
                    "occurred_at": l_done_start + timedelta(minutes=15),
                    "amount_paise": 100000,
                    "driver": instructors[0],
                    "learner": learners[0],
                },
            )
            VehicleDocument.objects.get_or_create(
                vehicle=cars[0],
                doc_type=VehicleDocument.DocType.PUC,
                number="PUC-DEMO-001",
                defaults={"valid_until": today + timedelta(days=12)},
            )
            ServiceRecord.objects.get_or_create(
                vehicle=cars[0],
                serviced_on=today - timedelta(days=90),
                defaults={
                    "odometer_km": cars[0].odometer_km - 200,
                    "description": "Routine 10k km service",
                    "cost_paise": 450000,
                    "next_due_on": today + timedelta(days=7),
                    "next_due_km": cars[0].odometer_km + 200,
                },
            )

        # Old news: a fresh demo shouldn't open with a pile of unread messages.
        transaction.on_commit(lambda: Notice.objects.filter(read_at__isnull=True).update(read_at=now))

        self.stdout.write(
            self.style.SUCCESS(
                f"Full demo seed ready: {Learner.objects.count()} learners, "
                f"{Lesson.objects.count()} lessons, {LicenceRecord.objects.count()} licences."
            )
        )

    def _fill_diary(self, learners, today, now, tz):
        """Two weeks of finished lessons and a week ahead, booked by the real booking code."""
        if Lesson.objects.filter(status=Lesson.Status.COMPLETED).count() > 20:
            return
        first_instructor = User.objects.get(username="instructor1")
        skills = list(SkillRating.Skill.values)
        finished = []
        for day in range(-14, 7):
            on = today + timedelta(days=day)
            if on.weekday() == 6:
                continue
            for n in range(8):
                learner = learners[(day * 8 + n) % len(learners)]
                start = timezone.make_aware(datetime.combine(on, time(7 + (n * 3) % 12, 0)), tz)
                try:
                    lesson = book_lesson(
                        learner,
                        start,
                        Vehicle.VehicleType.CAR,
                        # The demo instructor always has a morning's work.
                        instructor=first_instructor if n in (0, 1) else None,
                        pickup_required=True,
                        now=start - timedelta(days=1),
                    )
                except (BookingError, SlotTaken):
                    continue
                if lesson.end < now:
                    finished.append(lesson)
        # Reported only once everything is booked, so no two lessons share an instructor or a car.
        for n, lesson in enumerate(finished):
            submit_report(
                lesson,
                written_by=lesson.instructor,
                notes="Good progress. Practise mirrors before turning.",
                ratings=[
                    {"skill": skill, "score": min(5, 3 + n // 60 + (k + n) % 2)} for k, skill in enumerate(skills[:6])
                ],
            )
