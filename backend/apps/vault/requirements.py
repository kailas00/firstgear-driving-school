from datetime import date

from django.utils import timezone

from apps.accounts.models import User

from .models import Document, DocumentRequirement

ALLOWED_TRANSITIONS: dict[tuple[str, str], set[str]] = {
    (Document.Status.PENDING, Document.Status.SUBMITTED): {
        User.Role.LEARNER,
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.SUBMITTED, Document.Status.UNDER_REVIEW): {
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.SUBMITTED, Document.Status.VERIFIED): {
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.SUBMITTED, Document.Status.REJECTED): {
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.UNDER_REVIEW, Document.Status.VERIFIED): {
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.UNDER_REVIEW, Document.Status.REJECTED): {
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.UNDER_REVIEW, Document.Status.REPLACEMENT_REQUIRED): {
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.VERIFIED, Document.Status.REPLACEMENT_REQUIRED): {
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.REJECTED, Document.Status.SUBMITTED): {
        User.Role.LEARNER,
        User.Role.STAFF,
        User.Role.OWNER,
    },
    (Document.Status.REPLACEMENT_REQUIRED, Document.Status.SUBMITTED): {
        User.Role.LEARNER,
        User.Role.STAFF,
        User.Role.OWNER,
    },
}


def can_transition(old: str, new: str, actor_role: str) -> bool:
    """Return True if actor_role may transition a Document from old to new status."""
    if actor_role == User.Role.LEARNER and new == Document.Status.VERIFIED:
        return False
    allowed_roles = ALLOWED_TRANSITIONS.get((old, new), set())
    return actor_role in allowed_roles


def _is_under_18(dob: date | None, today: date | None = None) -> bool:
    if dob is None:
        return False
    if today is None:
        today = timezone.localdate()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return age < 18


def _learner_licence_flags(learner) -> tuple[bool, bool]:
    try:
        from apps.licensing.models import LicenceRecord

        has_ll = LicenceRecord.objects.filter(
            learner=learner,
            ll_issued_on__isnull=False,
        ).exists()
        has_dl = LicenceRecord.objects.filter(
            learner=learner,
            dl_issued_on__isnull=False,
        ).exists()
        return has_ll, has_dl
    except Exception:
        return False, False


def applicable_requirements(course, learner=None) -> list[DocumentRequirement]:
    reqs = list(
        DocumentRequirement.objects.filter(course=course).order_by("sort_order", "label")
    )
    if learner is None:
        return [r for r in reqs if r.applies_to == DocumentRequirement.AppliesTo.ALL]

    under_18 = _is_under_18(learner.date_of_birth)
    has_ll, has_dl = _learner_licence_flags(learner)
    result = []
    for req in reqs:
        if req.applies_to == DocumentRequirement.AppliesTo.ALL:
            result.append(req)
        elif req.applies_to == DocumentRequirement.AppliesTo.UNDER_18 and under_18:
            result.append(req)
        elif req.applies_to == DocumentRequirement.AppliesTo.HAS_LL and has_ll:
            result.append(req)
        elif req.applies_to == DocumentRequirement.AppliesTo.HAS_DRIVING_LICENCE and has_dl:
            result.append(req)
    return result


def checklist_for_enrollment(enrollment) -> dict:
    reqs = applicable_requirements(enrollment.course, enrollment.learner)
    latest_by_type: dict[str, Document] = {}
    for doc in Document.objects.filter(
        learner=enrollment.learner,
        erased_at__isnull=True,
    ).order_by("-created_at"):
        latest_by_type.setdefault(doc.doc_type, doc)

    items = []
    missing = []
    for req in reqs:
        doc = latest_by_type.get(req.doc_type)
        doc_status = doc.status if doc is not None else Document.Status.PENDING
        items.append(
            {
                "id": str(req.id),
                "doc_type": req.doc_type,
                "label": req.label,
                "required": req.required,
                "applies_to": req.applies_to,
                "status": doc_status,
                "review_note": doc.review_note if doc is not None else "",
                "document_id": str(doc.id) if doc is not None else None,
                "masked_aadhaar": doc.masked_aadhaar if doc is not None else "",
            }
        )
        if req.required and doc_status in (
            Document.Status.PENDING,
            Document.Status.REJECTED,
            Document.Status.REPLACEMENT_REQUIRED,
        ):
            missing.append(req.label)

    return {
        "enrollment_id": str(enrollment.id),
        "course_id": str(enrollment.course_id),
        "learner_id": str(enrollment.learner_id),
        "items": items,
        "missing": missing,
    }
