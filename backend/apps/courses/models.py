from django.db import models

from apps.core.models import BaseModel


class Course(BaseModel):
    class Code(models.TextChoices):
        TWO_WHEELER = "TWO_WHEELER", "Two-Wheeler"
        CAR_LEARNER = "CAR_LEARNER", "Car Learner"
        CAR_LICENCE = "CAR_LICENCE", "Car + Licence"
        REFRESHER = "REFRESHER", "Refresher"

    class VehicleType(models.TextChoices):
        CAR = "CAR", "Car"
        SCOOTER = "SCOOTER", "Scooter"

    class Pricing(models.TextChoices):
        PER_COURSE = "PER_COURSE", "Per Course"
        PER_LESSON = "PER_LESSON", "Per Lesson"

    code = models.CharField(max_length=32, choices=Code.choices, unique=True)
    name = models.CharField(max_length=100)
    vehicle_type = models.CharField(max_length=20, choices=VehicleType.choices)
    price_paise = models.PositiveIntegerField()
    pricing = models.CharField(max_length=20, choices=Pricing.choices)
    lesson_count = models.PositiveSmallIntegerField(null=True, blank=True)
    lesson_minutes = models.PositiveSmallIntegerField()
    simulator_sessions = models.PositiveSmallIntegerField(default=0)
    includes_theory = models.BooleanField(default=False)
    includes_home_pickup = models.BooleanField(default=False)
    includes_licence_help = models.BooleanField(default=False)
    extra_lesson_price_paise = models.PositiveIntegerField()
    gst_rate_bp = models.PositiveIntegerField(default=1800)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.name} ({self.code})"
