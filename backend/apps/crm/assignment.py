from datetime import date

from django.db.models import F
from django.utils import timezone

from apps.accounts.models import User

from .models import Activity, Enquiry, StaffDuty

ASSIGNABLE_ROLES = (User.Role.STAFF, User.Role.OWNER)


def is_on_duty(user, today: date | None = None) -> bool:
    if today is None:
        today = timezone.localdate()
    return StaffDuty.objects.filter(user=user, on_duty_date=today).exists()


def set_duty(user, on: bool, *, today: date | None = None) -> StaffDuty:
    if today is None:
        today = timezone.localdate()
    duty, _ = StaffDuty.objects.get_or_create(user=user)
    duty.on_duty_date = today if on else None
    duty.save(update_fields=["on_duty_date", "updated_at"])
    return duty


def pick_assignee(now=None) -> User | None:
    if now is None:
        now = timezone.now()
    today = timezone.localtime(now).date()
    duty = (
        StaffDuty.objects.select_related("user")
        .filter(
            on_duty_date=today,
            user__is_active=True,
            user__role__in=ASSIGNABLE_ROLES,
        )
        .order_by(F("last_assigned_at").asc(nulls_first=True), "user__username")
        .first()
    )
    return duty.user if duty else None


def assign(enquiry: Enquiry, user, *, actor=None, now=None) -> None:
    if now is None:
        now = timezone.now()
    enquiry.assigned_to = user
    enquiry.save(update_fields=["assigned_to", "updated_at"])

    duty, _ = StaffDuty.objects.get_or_create(user=user)
    duty.last_assigned_at = now
    duty.save(update_fields=["last_assigned_at", "updated_at"])

    target_name = user.get_full_name() or user.username
    Activity.objects.create(
        enquiry=enquiry,
        kind=Activity.Kind.ASSIGNMENT,
        summary=f"Assigned to {target_name}",
        actor=actor,
    )


def assign_new(enquiry: Enquiry, *, now=None) -> None:
    if now is None:
        now = timezone.now()
    user = pick_assignee(now=now)
    if user is not None:
        assign(enquiry, user, actor=None, now=now)
