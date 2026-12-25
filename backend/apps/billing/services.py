from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import urlencode

from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from fpdf import FPDF

from apps.accounts.models import InstructorProfile
from apps.core.audit import log_audit
from apps.core.models import AuditLog
from apps.lessons.models import Lesson

from .models import InstalmentDue, Invoice, InvoiceCounter, InvoiceLine, Payment


def financial_year_for(on_date: date) -> str:
    start_year = on_date.year if on_date.month >= 4 else on_date.year - 1
    end_suffix = (start_year + 1) % 100
    return f"{start_year}-{end_suffix:02d}"


def next_invoice_number(on_date: date | None = None) -> str:
    if on_date is None:
        on_date = timezone.localdate()
    fy = financial_year_for(on_date)
    with transaction.atomic():
        counter, _ = InvoiceCounter.objects.select_for_update().get_or_create(
            financial_year=fy,
            defaults={"last_number": 0},
        )
        counter.last_number += 1
        counter.save(update_fields=["last_number", "updated_at"])
        return f"FG/{fy}/{counter.last_number:04d}"


def compute_gst_paise(amount_paise: int, gst_rate_bp: int) -> int:
    if gst_rate_bp == 0 or amount_paise == 0:
        return 0
    val = (Decimal(amount_paise) * Decimal(gst_rate_bp)) / Decimal(10000)
    return int(val.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def invoice_paid_paise(invoice: Invoice) -> int:
    total = invoice.payments.aggregate(total=Sum("amount_paise"))["total"]
    return int(total or 0)


def balance_paise(invoice: Invoice) -> int:
    return max(0, invoice.total_paise - invoice_paid_paise(invoice))


def due_now_paise(invoice: Invoice) -> int:
    """What to pay next: the first open instalment, or the whole balance."""
    balance = balance_paise(invoice)
    if invoice.enrollment_id is None:
        return balance
    paid, needed = invoice_paid_paise(invoice), 0
    for inst in ordered_instalments(invoice.enrollment):
        needed += inst.amount_paise
        if paid < needed:
            return min(balance, needed - paid)
    return balance


def ordered_instalments(enrollment) -> list[InstalmentDue]:
    first = InstalmentDue.DueStage.ON_JOINING
    return sorted(enrollment.instalments.all(), key=lambda i: (i.due_stage != first, i.created_at))


def recompute_invoice_totals(invoice: Invoice) -> Invoice:
    subtotal = 0
    gst = 0
    govt = 0

    for line in invoice.lines.all():
        line_total = line.unit_price_paise * line.quantity
        if line.kind == InvoiceLine.Kind.GOVT_FEE:
            govt += line_total
        else:
            subtotal += line_total
            gst += compute_gst_paise(line_total, line.gst_rate_bp)

    invoice.subtotal_paise = subtotal
    invoice.gst_paise = gst
    invoice.govt_fee_paise = govt
    invoice.total_paise = subtotal + gst + govt

    if invoice.status != Invoice.Status.VOID:
        paid = invoice_paid_paise(invoice)
        if invoice.total_paise > 0 and paid >= invoice.total_paise:
            invoice.status = Invoice.Status.PAID
        elif paid > 0:
            invoice.status = Invoice.Status.PARTIALLY_PAID
        elif invoice.issued_at is not None:
            invoice.status = Invoice.Status.ISSUED

    invoice.save(
        update_fields=[
            "subtotal_paise",
            "gst_paise",
            "govt_fee_paise",
            "total_paise",
            "status",
            "updated_at",
        ]
    )
    return invoice


def create_enrollment_invoice(
    enrollment,
    rto_fee_paise: int = 0,
    actor=None,
    *,
    split_instalments: bool = False,
    test_date: date | None = None,
) -> Invoice:
    today = timezone.localdate()
    with transaction.atomic():
        inv = Invoice.objects.create(
            number=next_invoice_number(today),
            learner=enrollment.learner,
            enrollment=enrollment,
            status=Invoice.Status.ISSUED,
            issued_at=timezone.now(),
        )
        InvoiceLine.objects.create(
            invoice=inv,
            description=f"{enrollment.course.name} Course Fee",
            kind=InvoiceLine.Kind.SCHOOL_FEE,
            quantity=1,
            unit_price_paise=enrollment.price_paise,
            gst_rate_bp=enrollment.course.gst_rate_bp,
        )
        if rto_fee_paise > 0:
            InvoiceLine.objects.create(
                invoice=inv,
                description="RTO Government Fee (Untaxed)",
                kind=InvoiceLine.Kind.GOVT_FEE,
                quantity=1,
                unit_price_paise=rto_fee_paise,
                gst_rate_bp=0,
            )
        recompute_invoice_totals(inv)

        if split_instalments and not enrollment.instalments.exists():
            first_half = inv.total_paise // 2
            second_half = inv.total_paise - first_half
            InstalmentDue.objects.create(
                enrollment=enrollment,
                label="Instalment 1 (50% on joining)",
                amount_paise=first_half,
                due_stage=InstalmentDue.DueStage.ON_JOINING,
                due_date=today,
                is_paid=False,
            )
            InstalmentDue.objects.create(
                enrollment=enrollment,
                label="Instalment 2 (50% before test)",
                amount_paise=second_half,
                due_stage=InstalmentDue.DueStage.BEFORE_TEST,
                due_date=test_date or (today + timedelta(days=30)),
                is_paid=False,
            )
        return inv


def bill_extra_hours(lesson, *, actor=None) -> Invoice:
    """Extra hours are outside the course, so they get their own bill."""
    from apps.lessons.slots import lesson_hours

    hours = lesson_hours(lesson.start, lesson.end)
    course = lesson.enrollment.course if lesson.enrollment_id else None
    with transaction.atomic():
        inv = Invoice.objects.create(
            number=next_invoice_number(),
            learner=lesson.learner,
            lesson=lesson,
            status=Invoice.Status.ISSUED,
            issued_at=timezone.now(),
        )
        InvoiceLine.objects.create(
            invoice=inv,
            description=f"Extra driving hours on {timezone.localtime(lesson.start):%d %b %Y}",
            kind=InvoiceLine.Kind.SCHOOL_FEE,
            quantity=hours,
            unit_price_paise=lesson.extra_fee_paise // hours,
            gst_rate_bp=course.gst_rate_bp if course else 1800,
        )
        return recompute_invoice_totals(inv)


@transaction.atomic
def void_extra_hours_bill(lesson, *, actor=None) -> None:
    """A lesson cancelled in good time costs nothing. Money already paid needs a person."""
    for inv in Invoice.objects.select_for_update().filter(lesson=lesson).exclude(status=Invoice.Status.VOID):
        if invoice_paid_paise(inv) > 0:
            log_audit(
                actor, "PAYMENT_NEEDS_REFUND", "Invoice", str(inv.id), metadata={"lesson_id": str(lesson.id)}
            )
            continue
        inv.status = Invoice.Status.VOID
        inv.save(update_fields=["status", "updated_at"])


def fees_cleared(learner) -> bool:
    """Public billing hook checked by licensing before booking a driving test."""
    if InstalmentDue.objects.filter(enrollment__learner=learner, is_paid=False).exists():
        return False
    if Invoice.objects.filter(learner=learner).exclude(
        status__in=[Invoice.Status.PAID, Invoice.Status.VOID]
    ).exists():
        return False
    return True


def _sync_instalments(invoice: Invoice) -> None:
    if invoice.enrollment_id is None:
        return
    paid = invoice_paid_paise(invoice)
    cumulative = 0
    for inst in ordered_instalments(invoice.enrollment):
        cumulative += inst.amount_paise
        should_be_paid = paid >= cumulative
        if inst.is_paid != should_be_paid:
            inst.is_paid = should_be_paid
            inst.save(update_fields=["is_paid", "updated_at"])


def record_payment(
    invoice: Invoice,
    amount_paise: int,
    method: str,
    *,
    actor=None,
    reference: str = "",
    gateway_payment_id: str | None = None,
    ip_address: str | None = None,
) -> Payment:
    if amount_paise <= 0:
        raise ValueError("Payment amount must be positive.")
    with transaction.atomic():
        locked = Invoice.objects.select_for_update().get(pk=invoice.pk)
        payment = Payment.objects.create(
            invoice=locked,
            amount_paise=amount_paise,
            method=method,
            reference=reference,
            gateway_payment_id=gateway_payment_id,
            received_by=actor,
        )
        recompute_invoice_totals(locked)
        _sync_instalments(locked)
        from apps.learners.purchase import activate_if_paid

        activate_if_paid(locked, actor=actor)
        AuditLog.objects.create(
            actor=actor,
            action="PAYMENT_RECORDED",
            target_type="Invoice",
            target_id=str(locked.id),
            ip_address=ip_address,
            metadata={"payment_id": str(payment.id), "amount_paise": amount_paise, "method": method},
        )
        return payment


def reverse_payment(
    payment: Payment,
    *,
    actor,
    reason: str = "",
    ip_address: str | None = None,
) -> Payment:
    if payment.amount_paise <= 0:
        raise ValueError("Cannot reverse a reversal entry.")
    with transaction.atomic():
        locked = Invoice.objects.select_for_update().get(pk=payment.invoice_id)
        if payment.reversals.exists():
            raise ValueError("This payment has already been reversed.")
        rev = Payment.objects.create(
            invoice=locked,
            amount_paise=-abs(payment.amount_paise),
            method=payment.method,
            reference=f"REV: {reason or payment.reference or payment.id}"[:100],
            reversal_of=payment,
            received_by=actor,
        )
        recompute_invoice_totals(locked)
        _sync_instalments(locked)
        AuditLog.objects.create(
            actor=actor,
            action="PAYMENT_REVERSED",
            target_type="Payment",
            target_id=str(payment.id),
            ip_address=ip_address,
            metadata={"reversal_id": str(rev.id), "amount_paise": rev.amount_paise, "reason": reason},
        )
        return rev


def generate_upi_uri(invoice: Invoice) -> tuple[str, int]:
    balance = balance_paise(invoice)
    rupees = f"{Decimal(balance) / Decimal(100):.2f}"
    query = urlencode(
        {
            "pa": settings.SCHOOL_UPI_ID,
            "pn": settings.SCHOOL_NAME,
            "am": rupees,
            "tn": invoice.number or str(invoice.id)[:8],
        }
    )
    return f"upi://pay?{query}", balance


def _rupees(paise: int) -> str:
    return f"Rs. {Decimal(paise) / Decimal(100):.2f}"


def generate_invoice_pdf(invoice: Invoice) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, settings.SCHOOL_NAME, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    if settings.SCHOOL_GSTIN:
        pdf.cell(0, 6, f"GSTIN: {settings.SCHOOL_GSTIN}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"Invoice: {invoice.number or invoice.id}", new_x="LMARGIN", new_y="NEXT")
    learner_name = invoice.learner.user.get_full_name() or invoice.learner.user.username
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Learner: {learner_name} | Status: {invoice.status}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(100, 7, "Description", border=1)
    pdf.cell(20, 7, "Qty", border=1, align="C")
    pdf.cell(35, 7, "GST", border=1, align="R")
    pdf.cell(35, 7, "Amount", border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 10)
    for line in invoice.lines.all():
        line_total = line.unit_price_paise * line.quantity
        gst_pct = f"{line.gst_rate_bp / 100:.0f}%"
        pdf.cell(100, 7, line.description[:50], border=1)
        pdf.cell(20, 7, str(line.quantity), border=1, align="C")
        pdf.cell(35, 7, gst_pct if line.kind != InvoiceLine.Kind.GOVT_FEE else "0% (RTO)", border=1, align="R")
        pdf.cell(35, 7, _rupees(line_total), border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.cell(155, 6, "School fee subtotal:", align="R")
    pdf.cell(35, 6, _rupees(invoice.subtotal_paise), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(155, 6, "GST:", align="R")
    pdf.cell(35, 6, _rupees(invoice.gst_paise), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(155, 6, "RTO Govt fee (untaxed):", align="R")
    pdf.cell(35, 6, _rupees(invoice.govt_fee_paise), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(155, 8, "Total:", align="R")
    pdf.cell(35, 8, _rupees(invoice.total_paise), align="R", new_x="LMARGIN", new_y="NEXT")

    paid = invoice_paid_paise(invoice)
    balance = max(0, invoice.total_paise - paid)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(155, 6, "Paid:", align="R")
    pdf.cell(35, 6, _rupees(paid), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(155, 6, "Balance due:", align="R")
    pdf.cell(35, 6, _rupees(balance), align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "Payments", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for p in invoice.payments.order_by("received_at"):
        pdf.cell(
            0,
            6,
            f"{p.received_at:%Y-%m-%d %H:%M} | {p.method} | {_rupees(p.amount_paise)} | {p.reference}",
            new_x="LMARGIN",
            new_y="NEXT",
        )

    return bytes(pdf.output())


def instructor_payroll(month_str: str) -> list[dict]:
    year_str, month_num_str = month_str.split("-", 1)
    year, month = int(year_str), int(month_num_str)
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    tz = timezone.get_current_timezone()
    start_dt = timezone.make_aware(datetime.combine(start_date, time.min), tz)
    end_dt = timezone.make_aware(datetime.combine(end_date, time.min), tz)

    lessons = (
        Lesson.objects.filter(
            status=Lesson.Status.COMPLETED,
            start__gte=start_dt,
            start__lt=end_dt,
        )
        .select_related("instructor")
    )

    profiles = {
        p.user_id: p
        for p in InstructorProfile.objects.select_related("user").all()
    }
    totals: dict = {}
    for lesson in lessons:
        hours = Decimal(str((lesson.end - lesson.start).total_seconds())) / Decimal("3600")
        entry = totals.setdefault(
            lesson.instructor_id,
            {"lessons": 0, "hours": Decimal("0"), "user": lesson.instructor},
        )
        entry["lessons"] += 1
        entry["hours"] += hours

    rows = []
    for uid, info in totals.items():
        profile = profiles.get(uid)
        rate = profile.hourly_rate_paise if profile else 0
        payout = int((info["hours"] * Decimal(rate)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        rows.append(
            {
                "instructor_id": str(uid),
                "name": info["user"].get_full_name() or info["user"].username,
                "completed_lessons": info["lessons"],
                "hours": float(round(info["hours"], 2)),
                "hourly_rate_paise": rate,
                "payout_paise": payout,
            }
        )
    rows.sort(key=lambda r: r["name"])
    return rows
