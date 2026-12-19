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
    recorded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-recorded_at"]
        indexes = [
            models.Index(fields=["lesson", "-recorded_at"]),
        ]

    def __str__(self):
        return f"Ping({self.lesson_id}, {self.lat}, {self.lng})"
