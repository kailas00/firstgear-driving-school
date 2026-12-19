"""Financial reports and payroll models.

Double-counting prevention rule:
- Fuel costs come from fleet `FuelLog` records.
- Service costs come from fleet `ServiceRecord` records.
- `Expense` records cover rent, insurance, repairs, salaries, utilities, and other
  costs — only log fuel/maintenance in `Expense` when there is NO corresponding
  fleet `FuelLog`/`ServiceRecord`.
"""
from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Expense(BaseModel):
    class Category(models.TextChoices):
        FUEL = "FUEL", "Fuel"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        INSURANCE = "INSURANCE", "Insurance"
        REPAIR = "REPAIR", "Repair"
        SALARY = "SALARY", "Salary"
        RENT = "RENT", "Rent"
        UTILITIES = "UTILITIES", "Utilities"
        OTHER = "OTHER", "Other"

    category = models.CharField(max_length=20, choices=Category.choices)
    vehicle = models.ForeignKey(
        "fleet.Vehicle",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    amount_paise = models.PositiveIntegerField()
    date = models.DateField()
    description = models.TextField(blank=True)
    receipt_path = models.CharField(max_length=255, blank=True)
    is_deleted = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_expenses",
    )

    class Meta:
        ordering = ["-date", "-created_at"]


class PayrollRun(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved"
        PAID = "PAID", "Paid"

    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_payroll_runs",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-period_start", "-created_at"]


class PayrollLine(BaseModel):
    run = models.ForeignKey(
        PayrollRun,
        on_delete=models.CASCADE,
        related_name="lines",
    )
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payroll_lines",
        limit_choices_to={"role": "INSTRUCTOR"},
    )
    completed_lessons = models.PositiveIntegerField(default=0)
    trial_lessons = models.PositiveIntegerField(default=0)
    minutes = models.PositiveIntegerField(default=0)
    rate_paise_snapshot = models.PositiveIntegerField(default=0)
    additional_paise = models.IntegerField(default=0)
    amount_paise = models.IntegerField(default=0)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["instructor__first_name", "instructor__username"]
        constraints = [
            models.UniqueConstraint(
                fields=["run", "instructor"],
                name="uniq_payroll_run_instructor",
            ),
        ]
