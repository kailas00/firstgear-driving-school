"""Lessons that lost their car or instructor and still need a new time.

The breakdown handler moves what it can by itself. Whatever is left shows up here:
the learner picks one of the suggested times, or staff pick one for them.
"""

from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.fleet.models import Vehicle
from apps.learners.access import notifiable_parents
from apps.notifications.senders import send_quietly

from .models import Lesson
from .slots import find_slots, lesson_hours

SEARCH_DAYS = 7
SUGGESTIONS = 3


class MoveError(Exception):
    pass


def needs_new_time(qs=None, *, now=None):
    """Upcoming lessons whose car is off the road or whose car/instructor is blocked then."""
    from apps.recovery.models import Unavailability

    now = now or timezone.now()
    qs = (qs if qs is not None else Lesson.objects.all()).filter(
        status=Lesson.Status.SCHEDULED, start__gt=now
    )
    blocked = Q(vehicle__status=Vehicle.Status.BROKEN_DOWN)
    for u in Unavailability.objects.filter(active=True, end__gt=now).values(
        "vehicle_id", "instructor_id", "start", "end"
    ):
        window = Q(start__lt=u["end"], end__gt=u["start"])
        if u["vehicle_id"]:
            blocked |= window & Q(vehicle_id=u["vehicle_id"])
        if u["instructor_id"]:
            blocked |= window & Q(instructor_id=u["instructor_id"])
    return qs.filter(blocked).select_related("learner__user", "vehicle", "instructor").order_by("start")


def suggest_times(lesson, *, now=None, limit=SUGGESTIONS) -> list[dict]:
    """The free times closest to the original one, over the next week."""
    now = now or timezone.now()
    hours = lesson_hours(lesson.start, lesson.end)
    vtype = lesson.vehicle.vehicle_type
    first_day = max(timezone.localdate(), timezone.localtime(lesson.start).date() - timedelta(days=1))
    found = []
    for d in range(SEARCH_DAYS):
        day = first_day + timedelta(days=d)
        for slot in find_slots(day, vtype, lesson.learner, hours=hours, now=now):
            found.append(slot)
    original = lesson.start.timestamp()

    def distance(slot):
        from datetime import datetime

        return abs(datetime.fromisoformat(slot["start"]).timestamp() - original)

    found.sort(key=distance)
    return [
        {
            "start": s["start"],
            "end": s["end"],
            "instructor_name": s.get("instructor_name", ""),
            "vehicle_name": s.get("vehicle_name", ""),
        }
        for s in found[:limit]
    ]


def move_lesson(lesson, new_start, *, now=None) -> Lesson:
    """Move a lesson to a free time (whole hour), picking a free instructor and car then."""
    now = now or timezone.now()
    if lesson.status != Lesson.Status.SCHEDULED:
        raise MoveError("Only upcoming lessons can be moved.")
    if new_start <= now:
        raise MoveError("Pick a time in the future.")
    hours = lesson_hours(lesson.start, lesson.end)
    day = timezone.localtime(new_start).date()
    slot = next(
        (
            s
            for s in find_slots(day, lesson.vehicle.vehicle_type, lesson.learner, hours=hours, now=now)
            if s["start"] == new_start.isoformat() or _same_instant(s["start"], new_start)
        ),
        None,
    )
    if slot is None:
        raise MoveError("That time isn't free any more. Pick another one.")
    with transaction.atomic():
        lesson = Lesson.objects.select_for_update().get(pk=lesson.pk)
        if lesson.status != Lesson.Status.SCHEDULED:
            raise MoveError("Only upcoming lessons can be moved.")
        lesson.start = new_start
        lesson.end = new_start + timedelta(hours=hours)
        lesson.instructor_id = slot["instructor_id"]
        lesson.vehicle_id = slot["vehicle_id"]
        lesson.save(update_fields=["start", "end", "instructor", "vehicle", "updated_at"])
        when = timezone.localtime(new_start).strftime("%d %b, %I:%M %p")
        msg = f"FirstGear: Your lesson is now on {when}."
        phones = [lesson.learner.user.phone] if lesson.learner else []
        if lesson.learner:
            phones += [p.phone for p in notifiable_parents(lesson.learner)]
        for phone in filter(None, phones):
            transaction.on_commit(lambda p=phone: send_quietly(p, msg))
    return lesson


def _same_instant(iso: str, dt) -> bool:
    from datetime import datetime

    return datetime.fromisoformat(iso) == dt
