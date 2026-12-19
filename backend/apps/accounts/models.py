import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.core.models import BaseModel


class User(AbstractUser):
    class Role(models.TextChoices):
        LEARNER = "LEARNER", "Learner"
        PARENT = "PARENT", "Parent"
        INSTRUCTOR = "INSTRUCTOR", "Instructor"
        STAFF = "STAFF", "Staff"
        MECHANIC = "MECHANIC", "Mechanic"
        OWNER = "OWNER", "Owner"

    class Gender(models.TextChoices):
        MALE = "MALE", "Male"
        FEMALE = "FEMALE", "Female"
        OTHER = "OTHER", "Other"
        UNSPECIFIED = "UNSPECIFIED", "Unspecified"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.LEARNER)
    phone = models.CharField(
        max_length=15,
        unique=True,
        null=True,
        blank=True,
        help_text="E.164, e.g. +919876543210",
    )
    gender = models.CharField(
        max_length=20,
        choices=Gender.choices,
        default=Gender.UNSPECIFIED,
    )

    REQUIRED_FIELDS = ["email"]

    def __str__(self):
        return f"{self.username} ({self.role})"


class InstructorProfile(BaseModel):
    class Shift(models.TextChoices):
        MORNING = "MORNING", "Morning"
        EVENING = "EVENING", "Evening"
        BOTH = "BOTH", "Both"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="instructor_profile",
        limit_choices_to={"role": User.Role.INSTRUCTOR},
    )
    shift = models.CharField(max_length=20, choices=Shift.choices, default=Shift.BOTH)
    teaches_car = models.BooleanField(default=True)
    teaches_scooter = models.BooleanField(default=False)
    hourly_rate_paise = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"InstructorProfile({self.user.username})"
