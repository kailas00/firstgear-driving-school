from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class ReminderSent(BaseModel):
    class Kind(models.TextChoices):
        H24 = "H24", "24 Hours Before"
        H2 = "H2", "2 Hours Before"

    lesson = models.ForeignKey(
        "lessons.Lesson",
        on_delete=models.CASCADE,
        related_name="reminders_sent",
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    sent_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-sent_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["lesson", "kind"],
                name="uniq_lesson_reminder_kind",
            ),
        ]

    def __str__(self):
        return f"{self.kind} reminder for lesson {self.lesson_id}"
