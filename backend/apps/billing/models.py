from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class InvoiceCounter(BaseModel):
    financial_year = models.CharField(max_length=10, unique=True)
    last_number = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"FY {self.financial_year}: {self.last_number}"


class Invoice(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ISSUED = "ISSUED", "Issued"
        PARTIALLY_PAID = "PARTIALLY_PAID", "Partially Paid"
        PAID = "PAID", "Paid"
        VOID = "VOID", "Void"

    number = models.CharField(max_length=32, unique=True, null=True, blank=True)
    learner = models.ForeignKey(
        "learners.Learner",
        on_delete=models.PROTECT,
        related_name="invoices",
    )
    enrollment = models.ForeignKey(
        "learners.Enrollment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invoices",
    )
    lesson = models.ForeignKey(
        "lessons.Lesson",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="extra_bills",
        help_text="Set when this bill is for extra hours outside a course.",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    issued_at = models.DateTimeField(null=True, blank=True)
    subtotal_paise = models.PositiveIntegerField(default=0)
    gst_paise = models.PositiveIntegerField(default=0)
    govt_fee_paise = models.PositiveIntegerField(default=0)
    total_paise = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        label = self.number or f"DRAFT-{str(self.id)[:8]}"
        return f"{label} - {self.learner} ({self.status})"


class InvoiceLine(BaseModel):
    class Kind(models.TextChoices):
        SCHOOL_FEE = "SCHOOL_FEE", "School Fee"
        GOVT_FEE = "GOVT_FEE", "Govt Fee"

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    description = models.CharField(max_length=255)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    quantity = models.PositiveSmallIntegerField(default=1)
    unit_price_paise = models.PositiveIntegerField()
    gst_rate_bp = models.PositiveIntegerField(default=1800)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.description} (x{self.quantity})"


class Payment(BaseModel):
    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        UPI = "UPI", "UPI"
        CARD = "CARD", "Card"
        GATEWAY = "GATEWAY", "Gateway"
        RAZORPAY = "RAZORPAY", "Razorpay"

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name="payments",
    )
    amount_paise = models.IntegerField()
    method = models.CharField(max_length=20, choices=Method.choices)
    reference = models.CharField(max_length=100, blank=True)
    gateway_payment_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )
    reversal_of = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversals",
    )
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="received_payments",
    )
    received_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"{self.amount_paise} paise via {self.method} ({self.invoice})"


class InstalmentDue(BaseModel):
    class DueStage(models.TextChoices):
        ON_JOINING = "ON_JOINING", "On Joining"
        BEFORE_TEST = "BEFORE_TEST", "Before Test"

    enrollment = models.ForeignKey(
        "learners.Enrollment",
        on_delete=models.CASCADE,
        related_name="instalments",
    )
    label = models.CharField(max_length=100)
    amount_paise = models.PositiveIntegerField()
    due_stage = models.CharField(max_length=20, choices=DueStage.choices)
    due_date = models.DateField(null=True, blank=True)
    is_paid = models.BooleanField(default=False)

    class Meta:
        # Not by due_stage: alphabetically "BEFORE_TEST" sorts ahead of "ON_JOINING".
        ordering = ["created_at"]

    def __str__(self):
        state = "Paid" if self.is_paid else "Due"
        return f"{self.label} ({state})"


class GatewayPayment(BaseModel):
    """Every payment id we have dealt with, also those that need a refund, so none is ever handled twice."""

    class Outcome(models.TextChoices):
        RECORDED = "recorded", "Recorded"
        NEEDS_REFUND = "needs_refund", "Needs refund"

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="gateway_payments")
    payment_id = models.CharField(max_length=100, unique=True)
    amount_paise = models.PositiveIntegerField()
    outcome = models.CharField(max_length=16, choices=Outcome.choices)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.payment_id}: {self.outcome}"


class GatewayOrder(BaseModel):
    """An order made at Razorpay, tied to the bill it pays for."""

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="gateway_orders")
    order_id = models.CharField(max_length=64, unique=True)
    amount_paise = models.PositiveIntegerField()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order_id} for {self.invoice}"
