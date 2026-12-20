from django.db import models

from apps.core.models import BaseModel


class NotificationLog(BaseModel):
    class Channel(models.TextChoices):
        EMAIL = "EMAIL", "Email"
        WHATSAPP = "WHATSAPP", "WhatsApp (old)"
        SMS = "SMS", "SMS (old)"
        CONSOLE = "CONSOLE", "Console"

    class Status(models.TextChoices):
        QUEUED = "QUEUED", "Queued"
        SENT = "SENT", "Sent"
        FAILED = "FAILED", "Failed"

    to = models.CharField(max_length=254)
    body = models.TextField()
    channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
        default=Channel.EMAIL,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED,
    )
    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.channel} to {self.to} [{self.status}]"


class Notice(BaseModel):
    """An in-app message. Every text the school sends also lands here, so nothing is
    missed when a person has no email on file."""

    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="notices")
    body = models.TextField()
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "read_at"])]
