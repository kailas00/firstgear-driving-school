from django.db import transaction
from django.utils import timezone

from .models import Activity, Enquiry

PIPELINE_ORDER = (
    Enquiry.Status.NEW,
    Enquiry.Status.CONTACTED,
    Enquiry.Status.TRIAL_REQUESTED,
    Enquiry.Status.TRIAL_BOOKED,
    Enquiry.Status.TRIAL_DONE,
    Enquiry.Status.ENROLLED,
)

OUTBOUND_ACTIVITY_KINDS = (
    Activity.Kind.CALL_OUT,
    Activity.Kind.WHATSAPP_OUT,
    Activity.Kind.VISIT,
)


class TransitionError(ValueError):
    """Raised when an enquiry status transition violates pipeline rules."""


def allowed_next_statuses(
    current: str,
    *,
    has_converted_learner: bool = False,
) -> list[str]:
    if current == Enquiry.Status.ENROLLED:
        return []
    if current == Enquiry.Status.LOST:
        return [Enquiry.Status.CONTACTED]

    idx = PIPELINE_ORDER.index(current)
    next_statuses = [
        s
        for s in PIPELINE_ORDER[idx + 1 :]
        if s != Enquiry.Status.ENROLLED or has_converted_learner
    ]
    next_statuses.append(Enquiry.Status.LOST)
    return next_statuses


def validate_transition(
    current: str,
    new_status: str,
    *,
    lost_reason: str = "",
    has_converted_learner: bool = False,
) -> None:
    if new_status not in Enquiry.Status.values:
        raise TransitionError(f"Unknown status: {new_status}")
    if current == new_status:
        raise TransitionError(f"Enquiry is already {new_status}.")
    if current == Enquiry.Status.ENROLLED:
        raise TransitionError("Enrolled enquiries cannot change status.")

    if current == Enquiry.Status.LOST:
        if new_status != Enquiry.Status.CONTACTED:
            raise TransitionError("Lost enquiries can only reopen to CONTACTED.")
        return

    if new_status == Enquiry.Status.LOST:
        if not lost_reason or lost_reason not in Enquiry.LostReason.values:
            raise TransitionError("A valid lost reason is required.")
        return

    if new_status == Enquiry.Status.ENROLLED and not has_converted_learner:
        raise TransitionError("Enquiry must be converted to a learner before enrolling.")

    if PIPELINE_ORDER.index(new_status) <= PIPELINE_ORDER.index(current):
        raise TransitionError(f"Cannot move backwards from {current} to {new_status}.")


def change_status(
    enquiry: Enquiry,
    new_status: str,
    *,
    actor=None,
    lost_reason: str = "",
    lost_note: str = "",
) -> None:
    validate_transition(
        enquiry.status,
        new_status,
        lost_reason=lost_reason,
        has_converted_learner=enquiry.converted_learner_id is not None,
    )
    old_status = enquiry.status
    enquiry.status = new_status

    if new_status == Enquiry.Status.LOST:
        enquiry.lost_reason = lost_reason
        enquiry.lost_note = lost_note
    elif old_status == Enquiry.Status.LOST:
        enquiry.lost_reason = ""
        enquiry.lost_note = ""

    update_fields = ["status", "lost_reason", "lost_note", "updated_at"]
    # Moving an enquiry past NEW means someone has talked to the person, so the
    # reply clock stops and it is no longer overdue.
    if (
        enquiry.first_contacted_at is None
        and actor is not None
        and new_status not in (Enquiry.Status.NEW, Enquiry.Status.LOST)
    ):
        enquiry.first_contacted_at = timezone.now()
        update_fields.append("first_contacted_at")
    enquiry.save(update_fields=update_fields)

    summary = f"Status changed from {old_status} to {new_status}"
    if new_status == Enquiry.Status.LOST and lost_reason:
        summary = f"{summary} ({lost_reason})"

    Activity.objects.create(
        enquiry=enquiry,
        kind=Activity.Kind.STATUS_CHANGE,
        summary=summary,
        actor=actor,
    )


def log_activity(
    enquiry: Enquiry,
    kind: str,
    summary: str,
    *,
    actor=None,
) -> Activity:
    with transaction.atomic():
        activity = Activity.objects.create(
            enquiry=enquiry,
            kind=kind,
            summary=summary,
            actor=actor,
        )
        if kind in OUTBOUND_ACTIVITY_KINDS:
            if enquiry.first_contacted_at is None:
                enquiry.first_contacted_at = timezone.now()
                enquiry.save(update_fields=["first_contacted_at", "updated_at"])
            if enquiry.status == Enquiry.Status.NEW:
                change_status(enquiry, Enquiry.Status.CONTACTED, actor=actor)
        return activity
