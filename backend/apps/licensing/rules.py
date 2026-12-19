import calendar
from datetime import date, timedelta

from django.utils import timezone


class LicenceRuleError(ValueError):
    """Raised when a licence test booking violates waiting, expiry, or fee rules."""


def add_months_clamped(d: date, months: int) -> date:
    total = (d.month - 1) + months
    year = d.year + (total // 12)
    month = (total % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(d.day, last_day))


def test_eligible_from(record) -> date | None:
    if record.ll_issued_on is None:
        return None
    return record.ll_issued_on + timedelta(days=30)


def ll_expires_on(record) -> date | None:
    if record.ll_expires_on is not None:
        return record.ll_expires_on
    if record.ll_issued_on is None:
        return None
    return add_months_clamped(record.ll_issued_on, 6)


def deadline_status(record, today: date | None = None) -> str:
    if today is None:
        today = timezone.localdate()
    eligible = test_eligible_from(record)
    expires = ll_expires_on(record)
    if eligible is None or expires is None:
        return "WAITING"
    if today > expires:
        return "EXPIRED"
    if today < eligible:
        return "WAITING"
    if (expires - today).days <= 30:
        return "EXPIRING_SOON"
    return "ELIGIBLE"


def validate_test_booking(record, test_date: date) -> None:
    eligible = test_eligible_from(record)
    expires = ll_expires_on(record)
    if eligible is None or expires is None:
        raise LicenceRuleError("Learner's licence issue date is required before booking a test.")
    if test_date < eligible:
        raise LicenceRuleError(
            f"Driving test cannot be booked before {eligible.isoformat()} (30-day LL wait)."
        )
    if test_date > expires:
        raise LicenceRuleError(
            f"Learner's licence expired on {expires.isoformat()}."
        )
    try:
        from apps.billing.services import fees_cleared
    except ImportError:
        fees_cleared = None

    if fees_cleared is not None and not fees_cleared(record.learner):
        raise LicenceRuleError("Clear pending fees before booking the test")
