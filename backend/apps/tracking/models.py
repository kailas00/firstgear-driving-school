from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class LocationPing(BaseModel):
    lesson = models.ForeignKey(
        "lessons.Lesson",
        on_delete=models.CASCADE,
        related_name="location_pings",
    )
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="location_pings",
    )
    lat = models.DecimalField(max_digits=9, decimal_places=6)
    lng = models.DecimalField(max_digits=9, decimal_places=6)
    accuracy_m = models.FloatField(null=True, blank=True)
    simulated = models.BooleanField(default=False)
    recorded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-recorded_at"]
        indexes = [
            models.Index(fields=["lesson", "-recorded_at"]),
        ]

    def __str__(self):
        return f"Ping({self.lesson_id}, {self.lat}, {self.lng})"


class PickupRoute(BaseModel):
    class Shift(models.TextChoices):
        MORNING = "MORNING", "Morning"
        EVENING = "EVENING", "Evening"

    name = models.CharField(max_length=120)
    shift = models.CharField(max_length=16, choices=Shift.choices, default=Shift.MORNING)
    path = models.JSONField(default=list, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["shift", "name"]

    def __str__(self):
        return f"{self.name} ({self.shift})"


class PickupStop(BaseModel):
    route = models.ForeignKey(
        PickupRoute,
        on_delete=models.CASCADE,
        related_name="stops",
    )
    name = models.CharField(max_length=120)
    lat = models.DecimalField(max_digits=9, decimal_places=6)
    lng = models.DecimalField(max_digits=9, decimal_places=6)
    order = models.PositiveSmallIntegerField(default=0)
    minutes_from_start = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return f"{self.route.name} #{self.order}: {self.name}"
