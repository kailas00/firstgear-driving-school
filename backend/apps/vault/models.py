# TODO(core): AES-256-GCM encryption + hybrid ML-KEM key wrapping. Files are never stored in plain form.

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Document(BaseModel):
    class DocType(models.TextChoices):
        AADHAAR = "AADHAAR", "Aadhaar"
        ADDRESS_PROOF = "ADDRESS_PROOF", "Address Proof"
        PHOTO = "PHOTO", "Photo"
        LEARNER_LICENCE = "LEARNER_LICENCE", "Learner Licence"
        OTHER = "OTHER", "Other"

    learner = models.ForeignKey(
        "learners.Learner",
        on_delete=models.CASCADE,
        related_name="documents",
    )
    doc_type = models.CharField(max_length=20, choices=DocType.choices)
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    size_bytes = models.PositiveIntegerField()
    storage_path = models.CharField(max_length=255, blank=True)
    nonce = models.BinaryField(null=True, blank=True)
    wrapped_key = models.BinaryField(null=True, blank=True)
    aadhaar_last4 = models.CharField(max_length=4, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_documents",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.learner} - {self.doc_type} ({self.original_filename})"
