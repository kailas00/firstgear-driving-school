from django.db import models

from apps.core.models import BaseModel


class Contact(BaseModel):
    class Language(models.TextChoices):
        EN = "EN", "English"
        HI = "HI", "Hindi"
        MR = "MR", "Marathi"

    phone = models.CharField(
        max_length=16,
        unique=True,
        help_text="E.164, e.g. +919876543210",
    )
    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    consent_at = models.DateTimeField(null=True, blank=True)
    consent_version = models.CharField(max_length=32, blank=True)
    preferred_language = models.CharField(
        max_length=8,
        choices=Language.choices,
        default=Language.EN,
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.phone})"
