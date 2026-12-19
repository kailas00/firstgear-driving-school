from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import InstructorProfile
from apps.courses.models import Course
from apps.fleet.models import Vehicle
from apps.learners.models import Enrollment, Learner
from apps.lessons.booking import BookingError, SlotTaken, book_lesson
from apps.lessons.models import Lesson


class Command(BaseCommand):
    help = "Seed a non-overlapping demo week of lessons for demo learners (idempotent)."

    def handle(self, *args, **options):
        learners = list(Learner.objects.select_related("user").order_by("user__username"))
        car_course = Course.objects.filter(vehicle_type=Course.VehicleType.CAR).first()
        instructors = list(
            InstructorProfile.objects.select_related("user")
            .filter(is_active=True, teaches_car=True)
            .order_by("user__username")
        )
        cars = list(
            Vehicle.objects.filter(
                vehicle_type=Vehicle.VehicleType.CAR,
                status=Vehicle.Status.AVAILABLE,
            ).order_by("name")
        )
        if not learners or not car_course or not instructors or not cars:
            self.stdout.write("Run seed_demo first.")
            return

        today = timezone.localdate()
        tz = timezone.get_current_timezone()
        created = 0

        for idx, learner in enumerate(learners[:5]):
            enrollment, _ = Enrollment.objects.get_or_create(
                learner=learner,
                course=car_course,
                defaults={
                    "status": Enrollment.Status.ACTIVE,
                    "lessons_total": car_course.lesson_count or 20,
                    "lessons_used": 0,
                    "start_date": today,
                    "price_paise": car_course.price_paise,
                },
            )
            hour = 7 + (idx % 4)
            start_dt = timezone.make_aware(
                datetime.combine(today + timedelta(days=1), time(hour, 0)),
                tz,
            )
            if Lesson.objects.filter(learner=learner, start=start_dt).exists():
                continue
            inst = instructors[idx % len(instructors)].user
            if learner.prefers_female_instructor and inst.gender != inst.Gender.FEMALE:
                women = [i.user for i in instructors if i.user.gender == inst.Gender.FEMALE]
                if not women:
                    continue
                inst = women[idx % len(women)]
            veh = cars[idx % len(cars)]
            try:
                book_lesson(
                    learner,
                    start_dt,
                    Vehicle.VehicleType.CAR,
                    instructor=inst,
                    vehicle=veh,
                    enrollment=enrollment,
                    now=timezone.now() - timedelta(hours=1),
                )
            except (BookingError, SlotTaken):
                continue  # already booked on a previous run
            created += 1

        self.stdout.write(self.style.SUCCESS(f"Seeded {created} non-overlapping lessons."))
