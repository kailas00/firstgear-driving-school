from datetime import date, datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.courses.models import Course
from apps.crm.assignment import set_duty
from apps.crm.models import Activity, Contact, Enquiry, FollowUp, TrialRequest, TrialWindow
from apps.crm.trials import request_trial
from apps.learners.models import Learner

DEMO_ENQUIRIES = [
    {
        "phone": "+919820000101",
        "name": "Tanvi Gokhale",
        "source": Enquiry.Source.WHATSAPP,
        "course": Course.Code.CAR_LICENCE,
        "status": Enquiry.Status.NEW,
        "tags": [Enquiry.Tag.FEMALE_INSTRUCTOR, Enquiry.Tag.FIRST_TIMER],
        "preferred_time": "Morning 7-9 AM",
        "pickup_address": "Aundh, Near Parihar Chowk, Pune",
        "notes": "Asked about female instructor availability.",
        "staff": "staff1",
        "minutes_ago": 55,
    },
    {
        "phone": "+919820000102",
        "name": "Rohan Deshmukh",
        "source": Enquiry.Source.MISSED_CALL,
        "course": Course.Code.CAR_LEARNER,
        "status": Enquiry.Status.NEW,
        "tags": [Enquiry.Tag.EARLY_MORNING],
        "preferred_time": "6-7 AM",
        "pickup_address": "Kothrud, Near Karve Statue, Pune",
        "notes": "Missed call at reception desk.",
        "staff": "staff2",
        "minutes_ago": 10,
    },
    {
        "phone": "+919820000103",
        "name": "Omkar Shinde",
        "source": Enquiry.Source.CALL,
        "course": Course.Code.CAR_LEARNER,
        "status": Enquiry.Status.CONTACTED,
        "tags": [Enquiry.Tag.WEEKEND_ONLY],
        "preferred_time": "Evening 5-7 PM",
        "pickup_address": "Wakad, Datta Mandir Road, Pune",
        "notes": "Callback scheduled for Saturday morning.",
        "staff": "staff1",
        "minutes_ago": 240,
        "contacted_after_min": 12,
    },
    {
        "phone": "+919820000104",
        "name": "Isha Pawar",
        "source": Enquiry.Source.WALK_IN,
        "course": Course.Code.TWO_WHEELER,
        "status": Enquiry.Status.TRIAL_REQUESTED,
        "tags": [Enquiry.Tag.FIRST_TIMER, Enquiry.Tag.NERVOUS],
        "preferred_time": "Morning 11 AM",
        "pickup_address": "Shivajinagar, FC Road, Pune",
        "notes": "Prefers scooter training before college.",
        "staff": "staff2",
        "minutes_ago": 360,
        "contacted_after_min": 18,
        "trial_type": TrialWindow.VehicleType.SCOOTER,
    },
    {
        "phone": "+919820000105",
        "name": "Saurabh Joshi",
        "source": Enquiry.Source.WEBSITE,
        "course": Course.Code.CAR_LICENCE,
        "status": Enquiry.Status.TRIAL_REQUESTED,
        "tags": [Enquiry.Tag.NEEDS_PICKUP],
        "preferred_time": "Morning 7 AM",
        "pickup_address": "Baner, Pancard Club Road, Pune",
        "notes": "Requested a morning trial via web form.",
        "staff": "staff1",
        "minutes_ago": 420,
        "contacted_after_min": 15,
        "trial_type": TrialWindow.VehicleType.CAR,
    },
    {
        "phone": "+919820000106",
        "name": "Snehal Kulkarni",
        "source": Enquiry.Source.GOOGLE,
        "course": Course.Code.CAR_LEARNER,
        "status": Enquiry.Status.TRIAL_BOOKED,
        "tags": [Enquiry.Tag.FEMALE_INSTRUCTOR, Enquiry.Tag.NERVOUS],
        "preferred_time": "Evening 5 PM",
        "pickup_address": "Viman Nagar, Near Symbiosis, Pune",
        "notes": "Trial booked with instructor Priya.",
        "staff": "staff1",
        "minutes_ago": 1440,
        "contacted_after_min": 10,
    },
    {
        "phone": "+919820000107",
        "name": "Aditya Patil",
        "source": Enquiry.Source.REFERRAL,
        "source_detail": "ref-AARAV",
        "course": Course.Code.CAR_LICENCE,
        "status": Enquiry.Status.TRIAL_DONE,
        "tags": [Enquiry.Tag.EARLY_MORNING],
        "preferred_time": "Morning 7 AM",
        "pickup_address": "Deccan Gymkhana, Pune",
        "notes": "Ready to enrol after trial.",
        "staff": "staff2",
        "minutes_ago": 2880,
        "contacted_after_min": 8,
    },
    {
        "phone": "+919820000108",
        "name": "Karan Mehta",
        "source": Enquiry.Source.WEBSITE,
        "course": Course.Code.REFRESHER,
        "status": Enquiry.Status.ENROLLED,
        "tags": [Enquiry.Tag.LICENCE_HOLDER, Enquiry.Tag.WEEKEND_ONLY],
        "preferred_time": "Weekend afternoons",
        "pickup_address": "Koregaon Park, Lane 7, Pune",
        "notes": "Holds DL, enrolled for highway confidence.",
        "staff": "staff1",
        "minutes_ago": 5760,
        "contacted_after_min": 14,
    },
    {
        "phone": "+919820000109",
        "name": "Pooja Sawant",
        "source": Enquiry.Source.GOOGLE,
        "course": Course.Code.TWO_WHEELER,
        "status": Enquiry.Status.ENROLLED,
        "tags": [Enquiry.Tag.FIRST_TIMER],
        "preferred_time": "Morning 11 AM",
        "pickup_address": "Hinjewadi Phase 1, Pune",
        "notes": "Converted after scooter trial.",
        "staff": "staff2",
        "minutes_ago": 7200,
        "contacted_after_min": 20,
    },
    {
        "phone": "+919820000110",
        "name": "Nikhil More",
        "source": Enquiry.Source.CALL,
        "course": Course.Code.CAR_LICENCE,
        "status": Enquiry.Status.LOST,
        "lost_reason": Enquiry.LostReason.DISTANCE,
        "lost_note": "Relocated out of Pune.",
        "tags": [],
        "preferred_time": "Evening 6-8 PM",
        "pickup_address": "Pimpri, Near Finolex Chowk, Pune",
        "notes": "Moved to Mumbai before starting.",
        "staff": "staff1",
        "minutes_ago": 8640,
        "contacted_after_min": 22,
    },
    {
        "phone": "+919820000111",
        "name": "Vivek Bhosale",
        "source": Enquiry.Source.WHATSAPP,
        "course": Course.Code.CAR_LEARNER,
        "status": Enquiry.Status.LOST,
        "lost_reason": Enquiry.LostReason.PRICE,
        "lost_note": "Found a cheaper local school.",
        "tags": [Enquiry.Tag.NEEDS_PICKUP],
        "preferred_time": "Morning 8 AM",
        "pickup_address": "Hadapsar, Magarpatta, Pune",
        "notes": "Comparing quotes.",
        "staff": "staff2",
        "minutes_ago": 10080,
        "contacted_after_min": 35,
    },
    {
        "phone": "+919820000112",
        "name": "Neha Rane",
        "source": Enquiry.Source.GOOGLE,
        "course": Course.Code.REFRESHER,
        "status": Enquiry.Status.CONTACTED,
        "tags": [Enquiry.Tag.LICENCE_HOLDER, Enquiry.Tag.FEMALE_INSTRUCTOR],
        "preferred_time": "Morning 9 AM",
        "pickup_address": "Kalyani Nagar, Pune",
        "notes": "Needs parallel parking practice.",
        "staff": "staff1",
        "minutes_ago": 180,
        "contacted_after_min": 9,
    },
    {
        "phone": "+919820000113",
        "name": "Manasi Gokhale",
        "source": Enquiry.Source.REFERRAL,
        "source_detail": "ref-DIYA",
        "course": Course.Code.TWO_WHEELER,
        "status": Enquiry.Status.NEW,
        "tags": [Enquiry.Tag.FIRST_TIMER],
        "preferred_time": "Evening 4-5 PM",
        "pickup_address": "Karve Nagar, Pune",
        "notes": "Referred by enrolled learner Diya.",
        "staff": None,
        "minutes_ago": 20,
    },
    {
        "phone": "+919820000114",
        "name": "Prasad Chavan",
        "source": Enquiry.Source.WALK_IN,
        "course": Course.Code.CAR_LEARNER,
        "status": Enquiry.Status.LOST,
        "lost_reason": Enquiry.LostReason.TIMING,
        "lost_note": "Night shift schedule.",
        "tags": [Enquiry.Tag.WEEKEND_ONLY],
        "preferred_time": "Late evening",
        "pickup_address": "Balewadi, Pune",
        "notes": "May revisit next quarter.",
        "staff": "staff2",
        "minutes_ago": 11520,
        "contacted_after_min": 16,
    },
    {
        "phone": "+919820000115",
        "name": "Shraddha Kulkarni",
        "source": Enquiry.Source.WEBSITE,
        "course": Course.Code.CAR_LICENCE,
        "for_whom": Enquiry.ForWhom.CHILD,
        "learner_name": "Aryan Kulkarni",
        "status": Enquiry.Status.CONTACTED,
        "tags": [Enquiry.Tag.AGE_PENDING, Enquiry.Tag.FIRST_TIMER],
        "preferred_time": "Morning 7 AM",
        "pickup_address": "Model Colony, Shivajinagar, Pune",
        "notes": "Parent enquiring early for son turning 18 next year.",
        "staff": "staff1",
        "minutes_ago": 720,
        "contacted_after_min": 11,
        "underage_car": True,
    },
]


class Command(BaseCommand):
    help = "Seed CRM demo data: trial windows, staff duty, enquiries, activities, trials (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()
        now = timezone.now()
        tz = timezone.get_current_timezone()

        courses = {c.code: c for c in Course.objects.all()}
        staff_map = {
            u.username: u
            for u in User.objects.filter(role__in=[User.Role.STAFF, User.Role.OWNER])
        }

        for username in ("staff1", "staff2"):
            if username in staff_map:
                set_duty(staff_map[username], True, today=today)

        # Daily trial windows across all 7 weekdays
        window_specs = [
            (time(7, 0), TrialWindow.VehicleType.CAR, 2),
            (time(11, 0), TrialWindow.VehicleType.SCOOTER, 2),
            (time(17, 0), TrialWindow.VehicleType.CAR, 2),
        ]
        windows_by_type: dict[str, list[TrialWindow]] = {
            TrialWindow.VehicleType.CAR: [],
            TrialWindow.VehicleType.SCOOTER: [],
        }
        for weekday in range(7):
            for start_t, vtype, cap in window_specs:
                w, _ = TrialWindow.objects.update_or_create(
                    weekday=weekday,
                    date=None,
                    start_time=start_t,
                    vehicle_type=vtype,
                    defaults={"capacity": cap, "is_active": True},
                )
                windows_by_type[vtype].append(w)

        first_learner = Learner.objects.first()
        created_count = 0
        tomorrow = today + timedelta(days=1)

        for data in DEMO_ENQUIRIES:
            contact, _ = Contact.objects.update_or_create(
                phone=data["phone"],
                defaults={
                    "name": data["name"],
                    "consent_at": now - timedelta(minutes=data["minutes_ago"]),
                    "consent_version": "v1",
                },
            )
            existing = Enquiry.objects.filter(contact=contact).first()
            if existing is not None:
                continue

            dob = None
            if data.get("underage_car"):
                try:
                    dob = date(today.year - 17, today.month, today.day)
                except ValueError:
                    dob = date(today.year - 17, 2, 28)

            created_at = now - timedelta(minutes=data["minutes_ago"])
            first_contacted_at = (
                created_at + timedelta(minutes=data["contacted_after_min"])
                if "contacted_after_min" in data
                else None
            )
            assigned_to = staff_map.get(data["staff"]) if data.get("staff") else None

            enquiry = Enquiry.objects.create(
                contact=contact,
                for_whom=data.get("for_whom", Enquiry.ForWhom.SELF),
                learner_name=data.get("learner_name", ""),
                learner_date_of_birth=dob,
                source=data["source"],
                source_detail=data.get("source_detail", ""),
                course_interest=courses.get(data["course"]),
                preferred_time=data["preferred_time"],
                pickup_address=data["pickup_address"],
                tags=data.get("tags", []),
                status=data["status"],
                lost_reason=data.get("lost_reason", ""),
                lost_note=data.get("lost_note", ""),
                assigned_to=assigned_to,
                first_contacted_at=first_contacted_at,
                converted_learner=first_learner
                if data["status"] == Enquiry.Status.ENROLLED
                else None,
                notes=data["notes"],
            )
            Enquiry.objects.filter(pk=enquiry.pk).update(created_at=created_at)
            enquiry.refresh_from_db()

            Activity.objects.create(
                enquiry=enquiry,
                kind=Activity.Kind.NOTE,
                summary=f"Enquiry arrived via {enquiry.source}",
                actor=assigned_to,
            )
            if first_contacted_at is not None and assigned_to is not None:
                Activity.objects.create(
                    enquiry=enquiry,
                    kind=Activity.Kind.CALL_OUT,
                    summary="Called enquiry and shared course details.",
                    actor=assigned_to,
                )

            if data.get("trial_type"):
                matching = [
                    w
                    for w in windows_by_type[data["trial_type"]]
                    if w.weekday == tomorrow.weekday()
                ]
                if matching and not TrialRequest.objects.filter(enquiry=enquiry).exists():
                    request_trial(
                        enquiry,
                        matching[0],
                        tomorrow,
                        actor=assigned_to,
                        today=today,
                    )

            if data.get("underage_car") and dob is not None:
                eligible_on = date(dob.year + 18, dob.month, dob.day)
                due_at = timezone.make_aware(datetime.combine(eligible_on, time(10, 0)), tz)
                FollowUp.objects.create(
                    enquiry=enquiry,
                    due_at=due_at,
                    assigned_to=assigned_to,
                    note="Eligible for car licence (turns 18).",
                    created_by=assigned_to,
                )
            elif enquiry.status == Enquiry.Status.CONTACTED:
                FollowUp.objects.create(
                    enquiry=enquiry,
                    due_at=now - timedelta(hours=2),
                    assigned_to=assigned_to,
                    note="Follow up on preferred trial slot.",
                    created_by=assigned_to,
                )

            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded CRM trial windows (21 daily slots), duty for staff1/staff2, "
                f"and {created_count} new demo enquiries."
            )
        )
