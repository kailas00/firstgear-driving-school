from datetime import datetime, time, timedelta

from django.conf import settings
from django.utils import timezone


def _parse_hhmm(value: str) -> time:
    hour_str, minute_str = value.strip().split(":", 1)
    return time(int(hour_str), int(minute_str))


def working_minutes_between(start: datetime, end: datetime) -> int:
    """Count whole minutes between start and end inside configured local working hours."""
    if start >= end:
        return 0

    tz = timezone.get_current_timezone()
    start_local = timezone.localtime(start, tz)
    end_local = timezone.localtime(end, tz)

    work_start = _parse_hhmm(settings.CRM_WORK_START)
    work_end = _parse_hhmm(settings.CRM_WORK_END)

    total_seconds = 0.0
    day = start_local.date()
    last_day = end_local.date()

    while day <= last_day:
        window_start = timezone.make_aware(datetime.combine(day, work_start), tz)
        window_end = timezone.make_aware(datetime.combine(day, work_end), tz)
        overlap_start = max(start_local, window_start)
        overlap_end = min(end_local, window_end)
        if overlap_end > overlap_start:
            total_seconds += (overlap_end - overlap_start).total_seconds()
        day += timedelta(days=1)

    return int(total_seconds // 60)


def is_overdue(enquiry, now: datetime | None = None) -> bool:
    if enquiry.status not in ("NEW", "CONTACTED", "TRIAL_REQUESTED", "TRIAL_BOOKED", "TRIAL_DONE"):
        return False
    if getattr(enquiry, "first_contacted_at", None) is not None:
        return False
    if now is None:
        now = timezone.now()
    return working_minutes_between(enquiry.created_at, now) > settings.CRM_RESPONSE_MINUTES
