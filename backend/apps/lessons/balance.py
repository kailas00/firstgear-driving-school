"""Spread lessons fairly: at rush hour the least busy instructor gets the next booking."""

from datetime import datetime, time, timedelta

from django.utils import timezone

from .models import Lesson


def hours_on_day(instructor_ids, day) -> dict:
    tz = timezone.get_current_timezone()
    lo = timezone.make_aware(datetime.combine(day, time.min), tz)
    hi = lo + timedelta(days=1)
    load = {i: 0.0 for i in instructor_ids}
    for row in Lesson.objects.filter(
        instructor_id__in=instructor_ids, status=Lesson.Status.SCHEDULED, start__lt=hi, end__gt=lo
    ).values("instructor_id", "start", "end"):
        load[row["instructor_id"]] += (row["end"] - row["start"]).total_seconds() / 3600
    return load


def least_busy(users, start):
    """The free instructor with the fewest booked hours that day (ties keep list order)."""
    if not users:
        return None
    load = hours_on_day([u.id for u in users], timezone.localtime(start).date())
    return min(users, key=lambda u: load[u.id])
