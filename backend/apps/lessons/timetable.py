"""The one place that decides whether an instructor, a car and a learner are free.

Booking, moving, trial lessons, the waitlist and breakdown recovery all ask this
class, so they can never disagree. It loads one window of time from the database
once and then answers from memory.

Inputs, for every question:
* school opening hours (06:00 to 20:00)
* the instructor's shift, whether they teach this vehicle type, and their leave
* lessons already booked for the instructor, the car and the learner
* cars that are broken down, retired, or booked in for service at that time
* the learner's choice of a female instructor

When more than one instructor or car is free, `rank_*` picks in this order:
* instructor: fewest hours that day, then the one who taught this learner last
* car: the instructor's own car, then the one this learner drove last, then name
"""

from collections import defaultdict
from datetime import datetime, time, timedelta

from django.db import connection
from django.utils import timezone

from apps.accounts.models import InstructorProfile, User
from apps.fleet.models import Breakdown, Vehicle

from .models import Lesson

DAY_START = time(6, 0)
DAY_END = time(20, 0)
MIDDAY = time(13, 0)

INSTRUCTOR, VEHICLE, LEARNER = "instructor", "vehicle", "learner"


TIMETABLE_LOCK = 7_346_001  # any fixed number; names the lock below


def lock_timetable() -> None:
    """Let one timetable change through at a time, until the transaction ends.

    The database rules alone already stop double bookings, but two inserts for the
    same car at the same instant can deadlock. Changes take milliseconds, so queueing
    them is invisible at the size of a driving school. Call this before locking rows.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [TIMETABLE_LOCK])


def clock(on_date, at: time):
    return timezone.make_aware(datetime.combine(on_date, at), timezone.get_current_timezone())


def within_opening_hours(start, end) -> bool:
    day = timezone.localtime(start).date()
    return clock(day, DAY_START) <= start and end <= clock(day, DAY_END)


def shift_covers(shift: str, start, end) -> bool:
    day = timezone.localtime(start).date()
    opens, closes = DAY_START, DAY_END
    if shift == InstructorProfile.Shift.MORNING:
        closes = MIDDAY
    elif shift == InstructorProfile.Shift.EVENING:
        opens = MIDDAY
    return clock(day, opens) <= start and end <= clock(day, closes)


class Timetable:
    """Who and what is busy between `start` and `end`."""

    def __init__(self, start, end):
        from apps.recovery.models import Unavailability

        # Whole days, so "hours that day" is always counted in full.
        self.start = clock(timezone.localtime(start).date(), time.min)
        self.end = clock(timezone.localtime(end).date() + timedelta(days=1), time.min)
        self.busy = defaultdict(list)  # (kind, id) -> [(start, end, lesson_id or None)]
        self.day_hours = defaultdict(float)  # (instructor id, date) -> hours

        for row in Lesson.objects.filter(
            status=Lesson.Status.SCHEDULED, start__lt=self.end, end__gt=self.start
        ).values("id", "instructor_id", "vehicle_id", "learner_id", "start", "end"):
            self.hold(
                row["id"], row["start"], row["end"], row["instructor_id"], row["vehicle_id"], row["learner_id"]
            )
        for row in Unavailability.objects.filter(
            active=True, start__lt=self.end, end__gt=self.start
        ).values("instructor_id", "vehicle_id", "start", "end"):
            kind = INSTRUCTOR if row["instructor_id"] else VEHICLE
            self.busy[kind, row["instructor_id"] or row["vehicle_id"]].append((row["start"], row["end"], None))

        self.profiles = list(
            InstructorProfile.objects.select_related("user")
            .filter(is_active=True, user__is_active=True)
            .order_by("user__username")
        )
        broken = Breakdown.objects.filter(
            status__in=[Breakdown.Status.OPEN, Breakdown.Status.IN_PROGRESS]
        ).values_list("vehicle_id", flat=True)
        self.vehicles = list(
            Vehicle.objects.filter(status=Vehicle.Status.AVAILABLE).exclude(id__in=list(broken)).order_by("name")
        )

    # -- keeping track -----------------------------------------------------

    def hold(self, lesson_id, start, end, instructor_id, vehicle_id, learner_id) -> None:
        self.busy[INSTRUCTOR, instructor_id].append((start, end, lesson_id))
        self.busy[VEHICLE, vehicle_id].append((start, end, lesson_id))
        if learner_id:
            self.busy[LEARNER, learner_id].append((start, end, lesson_id))
        self.day_hours[instructor_id, timezone.localtime(start).date()] += (end - start).total_seconds() / 3600

    def release(self, lesson) -> None:
        """Forget a lesson, so it can be placed again somewhere else."""
        for key in ((INSTRUCTOR, lesson.instructor_id), (VEHICLE, lesson.vehicle_id), (LEARNER, lesson.learner_id)):
            self.busy[key] = [b for b in self.busy[key] if b[2] != lesson.id]
        day = timezone.localtime(lesson.start).date()
        self.day_hours[lesson.instructor_id, day] -= (lesson.end - lesson.start).total_seconds() / 3600

    def is_free(self, kind: str, who, start, end) -> bool:
        return not any(start < b1 and end > b0 for b0, b1, _ in self.busy.get((kind, who), ()))

    # -- questions ---------------------------------------------------------

    def suitable_instructors(self, vehicle_type: str, learner=None) -> list:
        return [p for p in self.profiles if not self.instructor_mismatch(p, vehicle_type, learner)]

    @staticmethod
    def instructor_mismatch(profile, vehicle_type: str, learner=None) -> str:
        teaches = profile.teaches_car if vehicle_type == Vehicle.VehicleType.CAR else profile.teaches_scooter
        if not teaches:
            return f"This instructor doesn't teach {vehicle_type.lower()} lessons."
        if learner is not None and learner.prefers_female_instructor and profile.user.gender != User.Gender.FEMALE:
            return "This learner prefers a female instructor."
        return ""

    def free_instructors(self, vehicle_type: str, start, end, learner=None) -> list:
        return [
            p
            for p in self.suitable_instructors(vehicle_type, learner)
            if shift_covers(p.shift, start, end) and self.is_free(INSTRUCTOR, p.user_id, start, end)
        ]

    def free_vehicles(self, vehicle_type: str, start, end) -> list:
        return [
            v for v in self.vehicles if v.vehicle_type == vehicle_type and self.is_free(VEHICLE, v.id, start, end)
        ]

    def learner_free(self, learner, start, end) -> bool:
        return learner is None or self.is_free(LEARNER, learner.id, start, end)

    # -- choosing ----------------------------------------------------------

    def rank_instructors(self, profiles, start, last_instructor_id=None) -> list:
        day = timezone.localtime(start).date()
        return sorted(
            profiles, key=lambda p: (self.day_hours[p.user_id, day], p.user_id != last_instructor_id)
        )

    @staticmethod
    def rank_vehicles(vehicles, profile=None, last_vehicle_id=None) -> list:
        own = getattr(profile, "assigned_vehicle_id", None)
        return sorted(vehicles, key=lambda v: (v.id != own if own else False, v.id != last_vehicle_id))


def last_pairing(learner) -> tuple:
    """The instructor and car of this learner's latest completed lesson."""
    if learner is None:
        return None, None
    row = (
        Lesson.objects.filter(learner=learner, status=Lesson.Status.COMPLETED)
        .order_by("-start")
        .values_list("instructor_id", "vehicle_id")
        .first()
    )
    return row or (None, None)
