"""Rebuild the demo timetable so it looks like a real driving school week.

Every session starts on the hour and lasts 1 or 2 hours. Each learner gets a few
finished hours (so "hours done" matches their skill ratings) and one or two
booked sessions in the coming days. Demo mode only: it deletes demo lessons.
"""

import random
from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import InstructorProfile
from apps.fleet.models import Vehicle
from apps.learners.models import Enrollment
from apps.lessons.booking import BookingError, SlotTaken, book_lesson, sync_enrollment_used
from apps.lessons.credits import CreditEntry, InsufficientCredits, consume, grant_for_enrollment
from apps.lessons.models import Lesson

HOURS = [7, 8, 9, 10, 11, 16, 17, 18]


class Command(BaseCommand):
    help = "Demo only: replace demo lessons with a tidy week of whole-hour sessions."

    def handle(self, *args, **options):
        if not getattr(settings, "DEMO_MODE", False):
            raise CommandError("tidy_demo_schedule only runs with DEMO_MODE on.")
        rng = random.Random(42)
        tz = timezone.get_current_timezone()
        today = timezone.localdate()

        with transaction.atomic():
            old = Lesson.objects.exclude(kind=Lesson.Kind.TRIAL)
            CreditEntry.objects.filter(lesson__in=old).delete()
            removed, _ = old.delete()

        instructors = [
            p.user
            for p in InstructorProfile.objects.select_related("user").filter(is_active=True, teaches_car=True)
        ]
        cars = list(Vehicle.objects.filter(vehicle_type=Vehicle.VehicleType.CAR, status=Vehicle.Status.AVAILABLE))
        enrollments = list(
            Enrollment.objects.select_related("learner__user", "course")
            .filter(status=Enrollment.Status.ACTIVE, course__vehicle_type="CAR")
            .order_by("learner__user__username")
        )
        if not instructors or not cars:
            self.stdout.write("No instructors or cars; run the demo seed first.")
            return

        def try_book(enrollment, start, hours, now_override):
            for _ in range(len(instructors)):
                inst = rng.choice(instructors)
                veh = rng.choice(cars)
                try:
                    return book_lesson(
                        enrollment.learner,
                        start,
                        Vehicle.VehicleType.CAR,
                        instructor=inst,
                        vehicle=veh,
                        enrollment=enrollment,
                        hours=hours,
                        now=now_override,
                    )
                except (BookingError, SlotTaken, InsufficientCredits, IntegrityError):
                    continue
            return None

        done_hours = booked = 0
        for enrollment in enrollments:
            grant_for_enrollment(enrollment)
            learner = enrollment.learner
            # A few finished sessions in the past two weeks.
            target_done = rng.choice([2, 4, 6, 8])
            day = 14
            while target_done > 0 and day > 1:
                hours = min(target_done, rng.choice([1, 2]))
                start = timezone.make_aware(datetime.combine(today - timedelta(days=day), time(rng.choice(HOURS))), tz)
                lesson = try_book(enrollment, start, hours, start - timedelta(hours=1))
                if lesson:
                    lesson.status = Lesson.Status.COMPLETED
                    lesson.delivered_minutes = hours * 60
                    lesson.save(update_fields=["status", "delivered_minutes", "updated_at"])
                    consume(lesson)
                    target_done -= hours
                    done_hours += hours
                day -= rng.choice([2, 3])
            # One or two booked sessions coming up.
            for offset in rng.sample(range(1, 7), rng.choice([1, 2])):
                start = timezone.make_aware(datetime.combine(today + timedelta(days=offset), time(rng.choice(HOURS))), tz)
                if try_book(enrollment, start, rng.choice([1, 1, 2]), timezone.now()):
                    booked += 1
            sync_enrollment_used(enrollment)

        self.stdout.write(
            self.style.SUCCESS(
                f"Removed {removed} old lessons; added {done_hours} finished hours and {booked} upcoming sessions."
            )
        )
