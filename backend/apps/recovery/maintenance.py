from datetime import date

from django.utils import timezone

from apps.accounts.models import User
from apps.notifications.senders import notify_users

from .models import MaintenanceReminderSent, MaintenanceTask

MILESTONES = (30, 15, 7, 1, 0)
RECEIPT_MAX_BYTES = 5 * 1024 * 1024


def compute_countdown(
    next_due_date: date | None,
    *,
    next_due_km: int | None = None,
    current_km: int | None = None,
    today: date | None = None,
) -> dict:
    """Calculate maintenance countdown dynamically on read (never stored)."""
    if today is None:
        today = timezone.localdate()

    km_due = (
        next_due_km is not None and current_km is not None and current_km >= next_due_km
    )
    if next_due_date is None:
        if km_due:
            return {"days_left": 0, "label": "Overdue by distance", "state": "overdue"}
        if next_due_km is not None and current_km is not None:
            left = next_due_km - current_km
            return {"days_left": None, "label": f"Due in {left:,} km", "state": "soon" if left <= 500 else "ok"}
        return {"days_left": None, "label": "No due date", "state": "ok"}

    days_left = (next_due_date - today).days
    if days_left < 0:
        return {
            "days_left": days_left,
            "label": f"Overdue by {abs(days_left)} days",
            "state": "overdue",
        }
    if days_left == 0:
        return {"days_left": 0, "label": "Due today", "state": "today"}
    if km_due:  # the distance ran out before the date did
        return {"days_left": days_left, "label": "Overdue by distance", "state": "overdue"}
    if days_left == 1:
        return {"days_left": 1, "label": "Due tomorrow", "state": "soon"}
    if days_left <= 30:
        state = "soon" if days_left <= 15 else "ok"
        return {"days_left": days_left, "label": f"Due in {days_left} days", "state": state}
    return {"days_left": days_left, "label": f"Due in {days_left} days", "state": "ok"}


def detect_receipt_type(raw: bytes) -> tuple[str, str] | None:
    if raw.startswith(b"%PDF-"):
        return "application/pdf", ".pdf"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", ".jpg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", ".png"
    return None


def maintenance_alerts(today: date | None = None) -> int:
    """Send reminders at 30, 15, 7, 1, 0 days and daily while overdue (idempotent)."""
    if today is None:
        today = timezone.localdate()
    recipients = list(
        User.objects.filter(
            role__in=(User.Role.OWNER, User.Role.STAFF, User.Role.MECHANIC),
            is_active=True,
        )
    )
    sent_count = 0
    for task in MaintenanceTask.objects.select_related("vehicle").all():
        info = compute_countdown(
            task.next_due_date,
            next_due_km=task.next_due_km,
            current_km=task.vehicle.odometer_km,
            today=today,
        )
        days_left = info["days_left"]
        milestone = None
        if info["state"] == "overdue":
            milestone = f"OVERDUE:{today.isoformat()}"
        elif days_left in MILESTONES:
            milestone = f"D{days_left}"
        if not milestone:
            continue
        _, created = MaintenanceReminderSent.objects.get_or_create(
            task=task, milestone=milestone, on_date=today
        )
        if not created:
            continue
        msg = f"FirstGear Maintenance: {task.vehicle.name} — {task.name} ({info['label']})."
        notify_users(recipients, msg, subject="Vehicle maintenance due")
        sent_count += 1
    return sent_count
