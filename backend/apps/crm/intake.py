from django.db import transaction

from .models import Activity, Contact, Enquiry
from .phone import normalize_phone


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
        return enquiry, True
