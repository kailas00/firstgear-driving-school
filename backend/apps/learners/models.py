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

    class Meta:
        ordering = ["user__username"]

    def __str__(self):
        return f"Learner({self.user.username})"


class Enquiry(BaseModel):
    # TODO(core): trial to enrollment conversion
    class Source(models.TextChoices):
        CALL = "CALL", "Call"
        WALK_IN = "WALK_IN", "Walk-in"
        WHATSAPP = "WHATSAPP", "WhatsApp"
        WEBSITE = "WEBSITE", "Website"

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        TRIAL_BOOKED = "TRIAL_BOOKED", "Trial Booked"
        ENROLLED = "ENROLLED", "Enrolled"
        LOST = "LOST", "Lost"

    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15)
    source = models.CharField(max_length=20, choices=Source.choices)
    course_interest = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="enquiries",
    )
    has_learner_licence = models.BooleanField(default=False)
    preferred_time = models.CharField(max_length=100, blank=True)
    pickup_address = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_enquiries",
    )
    notes = models.TextField(blank=True)
    learner = models.ForeignKey(
        Learner,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="enquiries",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.name} ({self.phone}) - {self.status}"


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
