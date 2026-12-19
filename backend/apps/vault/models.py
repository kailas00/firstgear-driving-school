from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class VaultKey(BaseModel):
    version = models.PositiveIntegerField(unique=True)
    alg = models.CharField(max_length=64, default="X25519+ML-KEM-768/AES-256-GCM")
    x25519_public_key = models.BinaryField()
    x25519_secret_encrypted = models.BinaryField()
    x25519_secret_nonce = models.BinaryField()
    mlkem_public_key = models.BinaryField()
    mlkem_secret_encrypted = models.BinaryField()
    mlkem_secret_nonce = models.BinaryField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-version"]

    def __str__(self):
        return f"VaultKey v{self.version} ({self.alg})"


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
    ephemeral_x25519_pk = models.BinaryField(null=True, blank=True)
    mlkem_ciphertext = models.BinaryField(null=True, blank=True)
    wrap_nonce = models.BinaryField(null=True, blank=True)
    alg = models.CharField(max_length=64, blank=True, default="")
    key_version = models.PositiveIntegerField(null=True, blank=True)
    aadhaar_last4 = models.CharField(max_length=4, blank=True)
    erased_at = models.DateTimeField(null=True, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_documents",
    )

    class Meta:
        ordering = ["-created_at"]

    @property
    def masked_aadhaar(self) -> str:
        if self.aadhaar_last4:
            return f"XXXX XXXX {self.aadhaar_last4}"
        return ""

    def __str__(self):
        return f"{self.learner} - {self.doc_type} ({self.original_filename})"
