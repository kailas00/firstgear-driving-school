"""Lesson and simulator credit ledger.

Credit Arithmetic Table (quantity is stored positive for all kinds except ADJUST,
where ADJUST may be positive or negative):

| Kind     | Effect on `available` | Effect on `reserved` | Effect on `completed` |
|----------|-----------------------|----------------------|-----------------------|
| GRANT    | +quantity             | 0                    | 0                     |
| PURCHASE | +quantity             | 0                    | 0                     |
| RESERVE  | -quantity             | +quantity            | 0                     |
| RELEASE  | +quantity             | -quantity            | 0                     |
| CONSUME  | 0                     | -quantity            | +1 (per lesson entry) |
| FORFEIT  | 0                     | -quantity            | 0                     |
| RESTORE  | +quantity             | -quantity            | 0                     |
| ADJUST   | +quantity (signed)    | 0                    | 0                     |

Free trials (`Lesson.kind == TRIAL`) never create credit entries.
"""
from django.db import transaction

from apps.core.audit import log_audit
from apps.learners.models import Enrollment

from .models import CreditEntry, Lesson

TERMINAL_CREDIT_KINDS = (
    CreditEntry.Kind.CONSUME,
    CreditEntry.Kind.FORFEIT,
    CreditEntry.Kind.RELEASE,
    CreditEntry.Kind.RESTORE,
)


class InsufficientCredits(ValueError):
    """Raised when attempting to reserve or consume a credit with 0 available."""


def compute_balance(entries: list[tuple[str, int]]) -> dict[str, int]:
    """Pure balance computation over (kind, quantity) pairs."""
    available = 0
    reserved = 0
    completed = 0
    granted_total = 0

    for kind, qty in entries:
        if kind in (CreditEntry.Kind.GRANT, CreditEntry.Kind.PURCHASE):
            available += qty
            granted_total += qty
        elif kind == CreditEntry.Kind.RESERVE:
            available -= qty
            reserved += qty
        elif kind == CreditEntry.Kind.RELEASE:
            available += qty
            reserved -= qty
        elif kind == CreditEntry.Kind.CONSUME:
            reserved -= qty
            completed += qty
        elif kind == CreditEntry.Kind.FORFEIT:
            reserved -= qty
        elif kind == CreditEntry.Kind.RESTORE:
            available += qty
            reserved -= qty
        elif kind == CreditEntry.Kind.ADJUST:
            available += qty
            if qty > 0:
                granted_total += qty

    return {
        "available": max(available, 0),
        "reserved": max(reserved, 0),
        "completed": max(completed, 0),
        "total": max(granted_total, 0),
    }


def balance(enrollment: Enrollment, credit_type: str = CreditEntry.CreditType.LESSON) -> dict[str, int]:
    rows = list(
        CreditEntry.objects.filter(enrollment=enrollment, credit_type=credit_type).values_list(
            "kind", "quantity"
        )
    )
    return compute_balance(rows)


def grant_for_enrollment(enrollment: Enrollment, *, actor=None) -> list[CreditEntry]:
    created: list[CreditEntry] = []
    with transaction.atomic():
        locked = Enrollment.objects.select_for_update().get(pk=enrollment.pk)
        if not CreditEntry.objects.filter(
            enrollment=locked,
            credit_type=CreditEntry.CreditType.LESSON,
            kind=CreditEntry.Kind.GRANT,
        ).exists():
            if locked.lessons_total > 0:
                created.append(
                    CreditEntry.objects.create(
                        enrollment=locked,
                        credit_type=CreditEntry.CreditType.LESSON,
                        kind=CreditEntry.Kind.GRANT,
                        quantity=locked.lessons_total,
                        reason="Enrollment course grant",
                        created_by=actor,
                    )
                )
        sim_count = getattr(locked.course, "simulator_sessions", 0) or 0
        if sim_count > 0 and not CreditEntry.objects.filter(
            enrollment=locked,
            credit_type=CreditEntry.CreditType.SIMULATOR,
            kind=CreditEntry.Kind.GRANT,
        ).exists():
            created.append(
                CreditEntry.objects.create(
                    enrollment=locked,
                    credit_type=CreditEntry.CreditType.SIMULATOR,
                    kind=CreditEntry.Kind.GRANT,
                    quantity=sim_count,
                    reason="Course simulator grant",
                    created_by=actor,
                )
            )
    return created


def reserve(lesson: Lesson, *, actor=None) -> CreditEntry | None:
    if lesson.kind == Lesson.Kind.TRIAL or lesson.enrollment_id is None:
        return None
    with transaction.atomic():
        locked = Enrollment.objects.select_for_update().get(pk=lesson.enrollment_id)
        existing = CreditEntry.objects.filter(
            lesson=lesson, kind=CreditEntry.Kind.RESERVE
        ).first()
        if existing is not None:
            return existing
        from .slots import lesson_hours

        qty = lesson_hours(lesson.start, lesson.end)
        bal = balance(locked, CreditEntry.CreditType.LESSON)
        if bal["available"] < qty:
            raise InsufficientCredits(
                f"Only {bal['available']} course hours left." if bal["available"] else "No course hours left."
            )
        return CreditEntry.objects.create(
            enrollment=locked,
            credit_type=CreditEntry.CreditType.LESSON,
            kind=CreditEntry.Kind.RESERVE,
            quantity=qty,
            lesson=lesson,
            reason="Lesson booked",
            created_by=actor,
        )


def _close_reservation(lesson: Lesson, kind: str, reason: str, *, actor=None, audit_action: str = "") -> CreditEntry | None:
    if lesson.kind == Lesson.Kind.TRIAL or lesson.enrollment_id is None:
        return None
    with transaction.atomic():
        locked = Enrollment.objects.select_for_update().get(pk=lesson.enrollment_id)
        existing = CreditEntry.objects.filter(
            lesson=lesson, kind__in=TERMINAL_CREDIT_KINDS
        ).first()
        if existing is not None:
            return existing
        reservation = CreditEntry.objects.filter(lesson=lesson, kind=CreditEntry.Kind.RESERVE).first()
        if reservation is None:
            return None
        entry = CreditEntry.objects.create(
            enrollment=locked,
            credit_type=CreditEntry.CreditType.LESSON,
            kind=kind,
            quantity=reservation.quantity,
            lesson=lesson,
            reason=reason,
            created_by=actor,
        )
        if audit_action:
            log_audit(
                actor,
                audit_action,
                "CreditEntry",
                str(entry.id),
                metadata={"lesson_id": str(lesson.id), "reason": reason},
            )
        return entry


def release(lesson: Lesson, reason: str = "Cancelled before cutoff", *, actor=None) -> CreditEntry | None:
    return _close_reservation(lesson, CreditEntry.Kind.RELEASE, reason, actor=actor)


def consume(lesson: Lesson, *, actor=None) -> CreditEntry | None:
    return _close_reservation(lesson, CreditEntry.Kind.CONSUME, "Lesson completed", actor=actor)


def forfeit(lesson: Lesson, reason: str = "Late cancel or no-show", *, actor=None) -> CreditEntry | None:
    return _close_reservation(
        lesson, CreditEntry.Kind.FORFEIT, reason, actor=actor, audit_action="CREDIT_FORFEIT"
    )


def restore_for_school_cancel(lesson: Lesson, reason: str = "School cancellation", *, actor=None) -> CreditEntry | None:
    return _close_reservation(
        lesson, CreditEntry.Kind.RESTORE, reason, actor=actor, audit_action="CREDIT_RESTORE"
    )


def adjust(
    enrollment: Enrollment,
    credit_type: str,
    delta: int,
    reason: str,
    actor,
) -> CreditEntry:
    if delta == 0:
        raise ValueError("Adjustment delta must be non-zero.")
    if len((reason or "").strip()) < 5:
        raise ValueError("Reason must be at least 5 characters.")
    if credit_type not in CreditEntry.CreditType.values:
        raise ValueError("Invalid credit_type.")

    with transaction.atomic():
        locked = Enrollment.objects.select_for_update().get(pk=enrollment.pk)
        entry = CreditEntry.objects.create(
            enrollment=locked,
            credit_type=credit_type,
            kind=CreditEntry.Kind.ADJUST,
            quantity=int(delta),
            reason=reason.strip(),
            created_by=actor,
        )
        log_audit(
            actor,
            "CREDIT_ADJUST",
            "CreditEntry",
            str(entry.id),
            metadata={
                "enrollment_id": str(locked.id),
                "credit_type": credit_type,
                "delta": int(delta),
                "reason": reason.strip(),
            },
        )
        return entry


def consume_simulator(enrollment: Enrollment, *, actor=None) -> CreditEntry:
    with transaction.atomic():
        locked = Enrollment.objects.select_for_update().get(pk=enrollment.pk)
        bal = balance(locked, CreditEntry.CreditType.SIMULATOR)
        if bal["available"] <= 0:
            raise InsufficientCredits("No simulator credits available.")
        return CreditEntry.objects.create(
            enrollment=locked,
            credit_type=CreditEntry.CreditType.SIMULATOR,
            kind=CreditEntry.Kind.CONSUME,
            quantity=1,
            reason="Simulator session completed",
            created_by=actor,
        )
