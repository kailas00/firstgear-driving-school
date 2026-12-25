from django.conf import settings
from django.db import models
from django.db.models import F, Q

from apps.core.models import BaseModel


class Unavailability(BaseModel):
    class ResourceType(models.TextChoices):
        VEHICLE = "VEHICLE", "Vehicle"
        INSTRUCTOR = "INSTRUCTOR", "Instructor"

    class Reason(models.TextChoices):
        BREAKDOWN = "BREAKDOWN", "Breakdown"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        LEAVE = "LEAVE", "Leave"
        SICK = "SICK", "Sick"
        SAFETY_CHECK = "SAFETY_CHECK", "Safety Check"
        OTHER = "OTHER", "Other"

    resource_type = models.CharField(max_length=16, choices=ResourceType.choices)
    vehicle = models.ForeignKey(
        "fleet.Vehicle",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="unavailabilities",
    )
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="unavailabilities",
        limit_choices_to={"role": "INSTRUCTOR"},
    )
    start = models.DateTimeField()
    end = models.DateTimeField()
    reason = models.CharField(max_length=20, choices=Reason.choices)
    source_ref = models.CharField(max_length=120, blank=True)
    active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_unavailabilities",
    )
    # An instructor's leave request is inactive and undecided until the office answers.
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        ordering = ["-start"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end__gt=F("start")),
                name="unavail_end_after_start",
            ),
            models.CheckConstraint(
                condition=(
                    (Q(vehicle__isnull=False) & Q(instructor__isnull=True))
                    | (Q(vehicle__isnull=True) & Q(instructor__isnull=False))
                ),
                name="unavail_vehicle_xor_instructor",
            ),
        ]

    def __str__(self):
        target = self.vehicle or self.instructor
        return f"Unavailability({target}, {self.reason})"


class MaintenanceTask(BaseModel):
    vehicle = models.ForeignKey(
        "fleet.Vehicle",
        on_delete=models.CASCADE,
        related_name="maintenance_tasks",
    )
    name = models.CharField(max_length=120)
    interval_days = models.PositiveIntegerField(null=True, blank=True)
    interval_km = models.PositiveIntegerField(null=True, blank=True)
    last_done_on = models.DateField(null=True, blank=True)
    last_done_km = models.PositiveIntegerField(null=True, blank=True)
    next_due_date = models.DateField(null=True, blank=True)
    next_due_km = models.PositiveIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["vehicle__name", "next_due_date", "name"]

    def __str__(self):
        return f"{self.vehicle.name} - {self.name}"


class MaintenanceAppointment(BaseModel):
    task = models.ForeignKey(
        MaintenanceTask,
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    vehicle = models.ForeignKey(
        "fleet.Vehicle",
        on_delete=models.CASCADE,
        related_name="maintenance_appointments",
    )
    start = models.DateTimeField()
    end = models.DateTimeField()
    notes = models.TextField(blank=True)
    unavailability = models.OneToOneField(
        Unavailability,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="maintenance_appointment",
    )
    cancelled = models.BooleanField(default=False)

    class Meta:
        ordering = ["-start"]


class MaintenanceReminderSent(BaseModel):
    task = models.ForeignKey(
        MaintenanceTask,
        on_delete=models.CASCADE,
        related_name="reminders_sent",
    )
    milestone = models.CharField(max_length=24)
    on_date = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["task", "milestone", "on_date"],
                name="uniq_maint_reminder_milestone_day",
            ),
        ]


class RecoveryPlan(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved"
        CANCELLED = "CANCELLED", "Cancelled"

    trigger = models.ForeignKey(
        Unavailability,
        on_delete=models.CASCADE,
        related_name="recovery_plans",
    )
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
        related_name="approved_recovery_plans",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    choices_json = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]


class RecoveryOption(BaseModel):
    plan = models.ForeignKey(
        RecoveryPlan,
        on_delete=models.CASCADE,
        related_name="options",
    )
    lesson = models.ForeignKey(
        "lessons.Lesson",
        on_delete=models.CASCADE,
        related_name="recovery_options",
    )
    rank = models.PositiveSmallIntegerField(default=1)
    new_start = models.DateTimeField()
    new_end = models.DateTimeField()
    new_vehicle = models.ForeignKey(
        "fleet.Vehicle",
        on_delete=models.PROTECT,
        related_name="proposed_recovery_options",
    )
    new_instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="proposed_recovery_options",
    )
    score = models.IntegerField(default=0)
    reasons = models.JSONField(default=list)
    stale = models.BooleanField(default=False)
    chosen = models.BooleanField(default=False)

    class Meta:
        ordering = ["lesson_id", "rank", "-score"]
