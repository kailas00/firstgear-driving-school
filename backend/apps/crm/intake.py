from datetime import date, datetime, time

from django.db import transaction
from django.utils import timezone

from apps.courses.models import Course

from .assignment import assign_new
from .models import Activity, Contact, Enquiry, FollowUp
from .phone import normalize_phone


def _add_years(dob: date, years: int) -> date:
    try:
        return date(dob.year + years, dob.month, dob.day)
    except ValueError:
        # Handle Feb 29 on non-leap years: legally eligible the next day (Mar 1).
        return date(dob.year + years, 3, 1)


def _apply_under_age_followup(enquiry: Enquiry, *, actor=None) -> None:
    if enquiry.for_whom != Enquiry.ForWhom.CHILD or not enquiry.learner_date_of_birth:
        return

    vehicle_type = (
        enquiry.course_interest.vehicle_type
        if enquiry.course_interest is not None
        else Course.VehicleType.CAR
    )
    min_age = 16 if vehicle_type == Course.VehicleType.SCOOTER else 18
    eligible_on = _add_years(enquiry.learner_date_of_birth, min_age)
    today = timezone.localdate()

    if today < eligible_on:
        if Enquiry.Tag.AGE_PENDING not in enquiry.tags:
            enquiry.tags = [*enquiry.tags, Enquiry.Tag.AGE_PENDING]
            enquiry.save(update_fields=["tags", "updated_at"])

        tz = timezone.get_current_timezone()
        due_at = timezone.make_aware(datetime.combine(eligible_on, time(10, 0)), tz)
        FollowUp.objects.create(
            enquiry=enquiry,
            due_at=due_at,
            assigned_to=enquiry.assigned_to,
            note=f"Eligible for {vehicle_type.lower()} licence (turns {min_age}).",
            created_by=actor,
        )


def intake(
    *,
    phone: str,
    name: str,
    source: str,
    actor=None,
    activity_kind: str = Activity.Kind.NOTE,
    summary: str = "",
    external_id: str | None = None,
    **fields,
) -> tuple[Enquiry, bool]:
    """Find or create a Contact by normalized phone and reuse any open Enquiry."""
    normalized = normalize_phone(phone)
    clean_name = (name or "").strip()

    with transaction.atomic():
        contact, contact_created = Contact.objects.select_for_update().get_or_create(
            phone=normalized,
            defaults={"name": clean_name or normalized},
        )
        if not contact_created and clean_name and (
            not contact.name or contact.name == normalized
        ):
            contact.name = clean_name
            contact.save(update_fields=["name", "updated_at"])

        open_enquiry = (
            Enquiry.objects.select_related("contact", "course_interest", "assigned_to")
            .filter(contact=contact, status__in=Enquiry.OPEN_STATUSES)
            .order_by("-created_at")
            .first()
        )
        if open_enquiry is not None:
            Activity.objects.create(
                enquiry=open_enquiry,
                kind=activity_kind,
                summary=summary or f"Repeat enquiry via {source}",
                actor=actor,
                external_id=external_id,
            )
            return open_enquiry, False

        enquiry = Enquiry.objects.create(
            contact=contact,
            source=source,
            **fields,
        )
        Activity.objects.create(
            enquiry=enquiry,
            kind=activity_kind,
            summary=summary or f"New enquiry via {source}",
            actor=actor,
            external_id=external_id,
        )
        assign_new(enquiry)
        _apply_under_age_followup(enquiry, actor=actor)
        return enquiry, True
