from collections import defaultdict
from datetime import date, datetime, time

from django.utils import timezone

from .models import Enquiry
from .workhours import working_minutes_between


def _date_bounds(start: date, end: date):
    tz = timezone.get_current_timezone()
    start_dt = timezone.make_aware(datetime.combine(start, time.min), tz)
    end_dt = timezone.make_aware(datetime.combine(end, time.max), tz)
    return start_dt, end_dt


def _pct(part: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round((part / total) * 100, 1)


def crm_summary(start: date, end: date) -> dict:
    start_dt, end_dt = _date_bounds(start, end)
    enquiries = list(
        Enquiry.objects.filter(created_at__gte=start_dt, created_at__lte=end_dt)
        .select_related("assigned_to")
    )

    source_totals: dict[str, int] = defaultdict(int)
    source_enrolled: dict[str, int] = defaultdict(int)
    staff_info: dict[str, dict] = {}
    lost_counts: dict[str, int] = defaultdict(int)
    response_minutes: list[int] = []

    for e in enquiries:
        source_totals[e.source] += 1
        if e.status == Enquiry.Status.ENROLLED:
            source_enrolled[e.source] += 1

        if e.assigned_to is not None:
            uid = str(e.assigned_to_id)
            if uid not in staff_info:
                staff_info[uid] = {
                    "user_id": uid,
                    "name": e.assigned_to.get_full_name() or e.assigned_to.username,
                    "assigned": 0,
                    "enrolled": 0,
                }
            staff_info[uid]["assigned"] += 1
            if e.status == Enquiry.Status.ENROLLED:
                staff_info[uid]["enrolled"] += 1

        if e.first_contacted_at is not None:
            response_minutes.append(working_minutes_between(e.created_at, e.first_contacted_at))

        if e.status == Enquiry.Status.LOST and e.lost_reason:
            lost_counts[e.lost_reason] += 1

    by_source = [
        {
            "source": src,
            "enquiries": source_totals[src],
            "enrolled": source_enrolled[src],
            "conversion_pct": _pct(source_enrolled[src], source_totals[src]),
        }
        for src in sorted(source_totals.keys())
    ]

    by_staff = [
        {
            "user_id": info["user_id"],
            "name": info["name"],
            "assigned": info["assigned"],
            "enrolled": info["enrolled"],
            "conversion_pct": _pct(info["enrolled"], info["assigned"]),
        }
        for info in sorted(staff_info.values(), key=lambda x: x["name"])
    ]

    avg_response = (
        round(sum(response_minutes) / len(response_minutes), 1)
        if response_minutes
        else None
    )

    lost_reasons = [
        {"reason": reason, "count": count}
        for reason, count in sorted(lost_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]

    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "total_enquiries": len(enquiries),
        "by_source": by_source,
        "by_staff": by_staff,
        "avg_first_response_minutes": avg_response,
        "lost_reasons": lost_reasons,
    }


def export_queryset(start: date, end: date):
    start_dt, end_dt = _date_bounds(start, end)
    return (
        Enquiry.objects.filter(created_at__gte=start_dt, created_at__lte=end_dt)
        .select_related("contact", "assigned_to")
        .order_by("-created_at")
    )
