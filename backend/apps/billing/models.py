from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class Invoice(BaseModel):
    # TODO(core): numbering and totals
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
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    issued_at = models.DateTimeField(null=True, blank=True)
    subtotal_paise = models.PositiveIntegerField(default=0)
    gst_paise = models.PositiveIntegerField(default=0)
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

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name="payments",
    )
    amount_paise = models.PositiveIntegerField()
    method = models.CharField(max_length=20, choices=Method.choices)
    reference = models.CharField(max_length=100, blank=True)
    gateway_payment_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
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
    is_paid = models.BooleanField(default=False)

    class Meta:
        ordering = ["due_stage", "created_at"]

    def __str__(self):
        state = "Paid" if self.is_paid else "Due"
        return f"{self.label} ({state})"
