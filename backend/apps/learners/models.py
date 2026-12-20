from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Learner(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learner_profile",
        limit_choices_to={"role": "LEARNER"},
    )
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    class PickupMode(models.TextChoices):
        HOME = "HOME", "Home"
        STOP = "STOP", "Stop"

    pickup_mode = models.CharField(
        max_length=10,
        choices=PickupMode.choices,
        default=PickupMode.HOME,
    )
    pickup_stop = models.ForeignKey(
        "tracking.PickupStop",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="learners",
    )
    pickup_address = models.TextField(blank=True)
    pickup_lat = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    pickup_lng = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    prefers_female_instructor = models.BooleanField(default=False)
    preferred_instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="preferred_by_learners",
        limit_choices_to={"role": "INSTRUCTOR"},
    )
    profile_complete = models.BooleanField(default=True)

    class Meta:
        ordering = ["user__username"]

    def __str__(self):
        return f"Learner({self.user.username})"


class ParentLink(BaseModel):
    parent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="parent_links",
        limit_choices_to={"role": "PARENT"},
    )
    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name="parent_links",
    )
    relationship = models.CharField(max_length=50, blank=True)
    can_view_progress = models.BooleanField(default=True)
    can_view_payments = models.BooleanField(default=False)
    can_receive_whatsapp = models.BooleanField(default=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["parent__username", "learner__user__username"]
        constraints = [
            models.UniqueConstraint(
                fields=["parent", "learner"],
                name="uniq_parent_learner",
            ),
        ]

    def __str__(self):
        return f"{self.parent.username} -> {self.learner.user.username}"


class Enrollment(BaseModel):
    # TODO(core): lesson countdown
    class Status(models.TextChoices):
        PENDING_PAYMENT = "PENDING_PAYMENT", "Waiting for first payment"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    learner = models.ForeignKey(
        Learner,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    lessons_total = models.PositiveSmallIntegerField()
    lessons_used = models.PositiveSmallIntegerField(default=0)
    start_date = models.DateField()
    price_paise = models.PositiveIntegerField()
    signed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-start_date", "-created_at"]

    def __str__(self):
        return f"{self.learner.user.username} - {self.course.code} ({self.status})"
