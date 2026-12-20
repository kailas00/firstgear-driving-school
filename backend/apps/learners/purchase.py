"""Learner self-service course purchase: pick a course and a plan, pay, then the course starts."""

from django.db import transaction
from django.utils import timezone

from apps.billing.models import InstalmentDue, Invoice
from apps.billing.services import (
    compute_gst_paise,
    create_enrollment_invoice,
    invoice_paid_paise,
)
from apps.core.audit import log_audit
from apps.courses.models import Course

from .models import Enrollment

PLANS = ("FULL", "TWO_PART")
MAX_HOURS = 40


class PurchaseError(ValueError):
    """Carries a plain-English message and the HTTP status the view should use."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def close_enquiry(learner, course, actor):
    """Mark the learner's open enquiry as won, so it leaves the Inbox."""
    from apps.crm.models import Enquiry
    from apps.crm.pipeline import TransitionError, change_status

    phone = learner.user.phone
    if not phone:
        return
    for enq in Enquiry.objects.filter(contact__phone=phone, converted_learner__isnull=True).exclude(
        status__in=[Enquiry.Status.ENROLLED, Enquiry.Status.LOST]
    ):
        try:
            enq.converted_learner = learner
            enq.save(update_fields=["converted_learner", "updated_at"])
            change_status(enq, Enquiry.Status.ENROLLED, actor=actor)
        except TransitionError:
            # Not allowed from this stage (e.g. brand new): leave it for staff to close.
            enq.converted_learner = None
            enq.save(update_fields=["converted_learner", "updated_at"])


def purchase_options() -> list[dict]:
    rows = []
    for c in Course.objects.filter(is_active=True).order_by("price_paise"):
        hourly = c.pricing == Course.Pricing.PER_LESSON
        rows.append(
            {
                "course_id": str(c.id),
                "code": c.code,
                "name": c.name,
                "vehicle_type": c.vehicle_type,
                "pricing": c.pricing,
                "hours": None if hourly else c.lesson_count,
                "price_paise": None if hourly else c.price_paise,
                "per_hour_paise": c.price_paise if hourly else None,
                "gst_rate_bp": c.gst_rate_bp,
                "total_with_gst_paise": None
                if hourly
                else c.price_paise + compute_gst_paise(c.price_paise, c.gst_rate_bp),
                "plans": ["FULL"] if hourly else list(PLANS),
            }
        )
    return rows


def _pending_enrollment(learner):
    return (
        Enrollment.objects.filter(learner=learner, status=Enrollment.Status.PENDING_PAYMENT)
        .select_related("course")
        .order_by("-created_at")
        .first()
    )


def _first_invoice(enrollment):
    return enrollment.invoices.exclude(status=Invoice.Status.VOID).order_by("created_at").first()


def start_purchase(learner, course, plan, hours, actor) -> Enrollment:
    if plan not in PLANS:
        raise PurchaseError("Please choose how you want to pay: all at once, or in two parts.")
    if course is None or not course.is_active:
        raise PurchaseError("That course was not found.")
    hourly = course.pricing == Course.Pricing.PER_LESSON
    if hourly:
        if isinstance(hours, bool) or not isinstance(hours, int) or not 1 <= hours <= MAX_HOURS:
            raise PurchaseError(f"Please choose between 1 and {MAX_HOURS} hours.")
        total_hours, price = hours, course.price_paise * hours
        if plan == "TWO_PART":
            raise PurchaseError("Pay-by-the-hour courses are paid all at once.")
    else:
        total_hours, price = course.lesson_count or 0, course.price_paise
        if total_hours < 1:
            raise PurchaseError("This course is not ready to buy yet. Please ask the school desk.")

    with transaction.atomic():
        from .models import Learner

        Learner.objects.select_for_update().get(pk=learner.pk)
        existing = _pending_enrollment(learner)
        if existing is not None:
            return existing
        if Enrollment.objects.filter(learner=learner, status=Enrollment.Status.ACTIVE).exists():
            raise PurchaseError("You are already on a course. Finish it before starting another.", 409)
        enrollment = Enrollment.objects.create(
            learner=learner,
            course=course,
            status=Enrollment.Status.PENDING_PAYMENT,
            lessons_total=total_hours,
            start_date=timezone.localdate(),
            price_paise=price,
        )
        create_enrollment_invoice(
            enrollment, rto_fee_paise=0, actor=actor, split_instalments=(plan == "TWO_PART")
        )
        log_audit(
            actor,
            "SELF_PURCHASE_STARTED",
            "Enrollment",
            str(enrollment.id),
            metadata={"course": course.code, "plan": plan, "hours": total_hours},
        )
        return enrollment


def _required_paise(invoice) -> int:
    first = invoice.enrollment.instalments.filter(due_stage=InstalmentDue.DueStage.ON_JOINING).first()
    return first.amount_paise if first is not None else invoice.total_paise


def pending_summary(learner):
    enrollment = _pending_enrollment(learner)
    if enrollment is None:
        return None
    invoice = _first_invoice(enrollment)
    if invoice is None:
        return None
    paid = invoice_paid_paise(invoice)
    instalments = list(enrollment.instalments.order_by("due_stage", "created_at"))
    required = _required_paise(invoice)
    return {
        "enrollment_id": str(enrollment.id),
        "course_name": enrollment.course.name,
        "plan": "TWO_PART" if instalments else "FULL",
        "invoice_id": str(invoice.id),
        "invoice_number": invoice.number,
        "total_paise": invoice.total_paise,
        "paid_paise": paid,
        "due_now_paise": max(0, required - paid),
        "instalments": [
            {
                "label": i.label,
                "amount_paise": i.amount_paise,
                "due_stage": i.due_stage,
                "due_date": i.due_date.isoformat() if i.due_date else None,
                "is_paid": i.is_paid,
            }
            for i in instalments
        ],
    }


def activate_if_paid(invoice, actor=None) -> bool:
    """Start the course once the first required payment is in. Safe to call repeatedly."""
    if invoice.enrollment_id is None:
        return False
    with transaction.atomic():
        enrollment = (
            Enrollment.objects.select_for_update()
            .select_related("course", "learner__user")
            .get(pk=invoice.enrollment_id)
        )
        if enrollment.status != Enrollment.Status.PENDING_PAYMENT:
            return False
        invoice = Invoice.objects.select_related("enrollment").get(pk=invoice.pk)
        if invoice.status == Invoice.Status.VOID:
            return False
        if invoice_paid_paise(invoice) < _required_paise(invoice):
            return False
        enrollment.status = Enrollment.Status.ACTIVE
        enrollment.save(update_fields=["status", "updated_at"])

        from apps.lessons.booking import sync_enrollment_used

        sync_enrollment_used(enrollment)
        learner = enrollment.learner
        close_enquiry(learner, enrollment.course, actor)
        log_audit(
            actor,
            "SELF_PURCHASE_ACTIVATED",
            "Enrollment",
            str(enrollment.id),
            metadata={"course": enrollment.course.code},
        )
        from apps.notifications.senders import notify_user

        notify_user(
            learner.user,
            f"FirstGear: Payment received. Your {enrollment.course.name} course is now active. "
            "You can book your lessons.",
            subject="Your course is active",
        )
        return True


def cancel_purchase(learner, actor) -> None:
    with transaction.atomic():
        from .models import Learner

        Learner.objects.select_for_update().get(pk=learner.pk)
        enrollment = _pending_enrollment(learner)
        if enrollment is None:
            raise PurchaseError("There is no course waiting for payment.", 409)
        invoices = list(enrollment.invoices.select_for_update())
        if any(invoice_paid_paise(i) != 0 or i.payments.exists() for i in invoices):
            raise PurchaseError("Some money was already paid. Please ask the school desk.", 409)
        for inv in invoices:
            inv.status = Invoice.Status.VOID
            inv.save(update_fields=["status", "updated_at"])
        enrollment.instalments.all().delete()
        enrollment.status = Enrollment.Status.CANCELLED
        enrollment.save(update_fields=["status", "updated_at"])
        log_audit(
            actor,
            "SELF_PURCHASE_CANCELLED",
            "Enrollment",
            str(enrollment.id),
            metadata={"course": enrollment.course.code},
        )
