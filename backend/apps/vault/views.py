import os
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from apps.accounts.models import User
from apps.core.models import AuditLog
from apps.core.net import client_ip
from apps.core.permissions import HasRole, IsOwner
from apps.learners.access import parent_can
from apps.learners.models import Learner, ParentLink

from .crypto import (
    DATA_KEY_BYTES,
    MAX_FILE_BYTES,
    EncryptedBlob,
    VaultCryptoError,
    WrappedKey,
    decrypt_file,
    decrypt_secret,
    detect_allowed_file_type,
    encrypt_file,
    load_master_key,
    unwrap_key,
    wrap_key,
)
from .models import Document, VaultKey
from .serializers import DocumentMetadataSerializer

ALLOWED_ROLES = (User.Role.OWNER, User.Role.STAFF, User.Role.LEARNER, User.Role.PARENT)
# Only learners send their own documents. Staff and the owner open and check them;
# they never upload on a learner's behalf, so "checked by" always means someone else looked.
UPLOAD_ROLES = (User.Role.LEARNER,)


def _vault_dir() -> Path:
    path = Path(settings.MEDIA_ROOT) / "vault"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _can_access_learner(user, learner: Learner) -> bool:
    if user.role in (User.Role.OWNER, User.Role.STAFF):
        return True
    if user.role == User.Role.LEARNER:
        return learner.user_id == user.id
    if user.role == User.Role.PARENT:
        return parent_can(user, learner, "progress")
    return False


def _audit(request, action_name: str, target_type: str, target_id: str, metadata: dict | None = None):
    AuditLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        action=action_name,
        target_type=target_type,
        target_id=target_id,
        ip_address=client_ip(request) or None,
        metadata=metadata or {},
    )


def _safe_media_path(rel_path: str) -> Path | None:
    if not rel_path:
        return None
    base = Path(settings.MEDIA_ROOT).resolve()
    target = (base / rel_path).resolve()
    try:
        if os.path.commonpath([str(base), str(target)]) != str(base):
            return None
    except ValueError:
        return None
    return target


def _erase_document(doc: Document) -> bool:
    if doc.erased_at is not None:
        return False
    if doc.storage_path:
        file_path = _safe_media_path(doc.storage_path)
        if file_path is not None and file_path.exists():
            try:
                file_path.unlink()
            except OSError:
                pass
    doc.storage_path = ""
    doc.nonce = None
    doc.wrapped_key = None
    doc.wrap_nonce = None
    doc.ephemeral_x25519_pk = None
    doc.mlkem_ciphertext = None
    doc.erased_at = timezone.now()
    doc.save(
        update_fields=[
            "storage_path",
            "nonce",
            "wrapped_key",
            "wrap_nonce",
            "ephemeral_x25519_pk",
            "mlkem_ciphertext",
            "erased_at",
            "updated_at",
        ]
    )
    return True


class DocumentViewSet(GenericViewSet):
    queryset = Document.objects.select_related("learner__user", "uploaded_by").all()
    serializer_class = DocumentMetadataSerializer
    permission_classes = [HasRole(*ALLOWED_ROLES)]

    def get_permissions(self):
        if self.action == "destroy":
            return [IsOwner()]
        if self.action == "create":
            return [HasRole(*UPLOAD_ROLES)()]
        return super().get_permissions()

    def get_parsers(self):
        if getattr(self, "action", None) == "create":
            return [MultiPartParser()]
        return super().get_parsers()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role in (User.Role.OWNER, User.Role.STAFF):
            learner_id = self.request.query_params.get("learner_id")
            if learner_id:
                return qs.filter(learner_id=learner_id)
            return qs
        if user.role == User.Role.LEARNER:
            return qs.filter(learner__user=user)
        if user.role == User.Role.PARENT:
            linked_ids = ParentLink.objects.filter(
                parent=user,
                revoked_at__isnull=True,
                can_view_progress=True,
            ).values_list("learner_id", flat=True)
            return qs.filter(learner_id__in=linked_ids)
        return qs.none()

    def list(self, request):
        docs = self.get_queryset()
        opened_ids = set(
            AuditLog.objects.filter(
                actor=request.user, action="VAULT_DOWNLOAD", target_type="Document"
            ).values_list("target_id", flat=True)
        )
        return Response(
            DocumentMetadataSerializer(docs, many=True, context={"opened_ids": opened_ids}).data
        )

    def retrieve(self, request, pk=None):
        doc = get_object_or_404(
            Document.objects.select_related("learner__user"),
            pk=pk,
        )
        if not _can_access_learner(request.user, doc.learner):
            return Response(
                {"detail": "You do not have permission to view this document."},
                status=status.HTTP_403_FORBIDDEN,
            )
        _audit(request, "VAULT_VIEW", "Document", str(doc.id))
        return Response(DocumentMetadataSerializer(doc).data)

    def create(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            return Response(
                {"detail": "A file is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if upload.size > MAX_FILE_BYTES:
            return Response(
                {"detail": "File size exceeds the 5 MB limit."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_bytes = upload.read()
        if len(raw_bytes) > MAX_FILE_BYTES:
            return Response(
                {"detail": "File size exceeds the 5 MB limit."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        detected = detect_allowed_file_type(raw_bytes)
        if detected is None:
            return Response(
                {"detail": "Only valid PDF, JPEG, or PNG files are allowed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        content_type, _ = detected

        doc_type = str(request.data.get("doc_type") or "").upper()
        if doc_type not in Document.DocType.values:
            return Response(
                {"detail": "Invalid doc_type."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        learner = get_object_or_404(Learner, user=request.user)
        requested_learner_id = request.data.get("learner_id")
        if requested_learner_id and str(requested_learner_id) != str(learner.id):
            return Response(
                {"detail": "You can only upload documents for yourself."},
                status=status.HTTP_403_FORBIDDEN,
            )

        aadhaar_last4 = ""
        raw_aadhaar = str(request.data.get("aadhaar_number") or "").replace(" ", "").strip()
        if doc_type == Document.DocType.AADHAAR and raw_aadhaar:
            if not re.fullmatch(r"\d{12}", raw_aadhaar):
                return Response(
                    {"detail": "Aadhaar number must be exactly 12 digits."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            aadhaar_last4 = raw_aadhaar[-4:]

        vault_key = VaultKey.objects.filter(is_active=True).first()
        if vault_key is None:
            return Response(
                {"detail": "Vault is not initialized. Run vault_init."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        safe_filename = os.path.basename(upload.name or "document")[:255]
        doc_id = uuid.uuid4()
        data_key = os.urandom(DATA_KEY_BYTES)
        encrypted_blob = encrypt_file(raw_bytes, doc_id, data_key)
        wrapped = wrap_key(
            data_key,
            bytes(vault_key.x25519_public_key),
            bytes(vault_key.mlkem_public_key),
        )

        rel_path = f"vault/{doc_id}.bin"
        abs_path = _vault_dir() / f"{doc_id}.bin"
        abs_path.write_bytes(encrypted_blob.ciphertext)

        try:
            doc = Document.objects.create(
                id=doc_id,
                learner=learner,
                doc_type=doc_type,
                original_filename=safe_filename,
                content_type=content_type,
                size_bytes=len(raw_bytes),
                storage_path=rel_path,
                nonce=encrypted_blob.nonce,
                wrapped_key=wrapped.wrapped_key,
                ephemeral_x25519_pk=wrapped.ephemeral_x25519_pk,
                mlkem_ciphertext=wrapped.mlkem_ciphertext,
                wrap_nonce=wrapped.wrap_nonce,
                alg=wrapped.alg,
                key_version=vault_key.version,
                aadhaar_last4=aadhaar_last4,
                uploaded_by=request.user,
            )
        except Exception:
            if abs_path.exists():
                abs_path.unlink()
            raise

        _audit(
            request,
            "VAULT_UPLOAD",
            "Document",
            str(doc.id),
            {"doc_type": doc_type, "learner_id": str(learner.id)},
        )
        return Response(
            DocumentMetadataSerializer(doc).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        doc = get_object_or_404(
            Document.objects.select_related("learner__user"),
            pk=pk,
        )
        if not _can_access_learner(request.user, doc.learner):
            return Response(
                {"detail": "You do not have permission to download this document."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if doc.erased_at is not None:
            return Response(
                {"detail": "This document has been cryptographically erased."},
                status=status.HTTP_410_GONE,
            )

        vault_key = get_object_or_404(VaultKey, version=doc.key_version)
        file_path = _safe_media_path(doc.storage_path)
        if file_path is None or not file_path.exists():
            return Response(
                {"detail": "This document is no longer available."},
                status=status.HTTP_410_GONE,
            )

        try:
            master_key = load_master_key()
            x_sk = decrypt_secret(
                EncryptedBlob(
                    ciphertext=bytes(vault_key.x25519_secret_encrypted),
                    nonce=bytes(vault_key.x25519_secret_nonce),
                ),
                master_key,
            )
            mlkem_sk = decrypt_secret(
                EncryptedBlob(
                    ciphertext=bytes(vault_key.mlkem_secret_encrypted),
                    nonce=bytes(vault_key.mlkem_secret_nonce),
                ),
                master_key,
            )
            data_key = unwrap_key(
                WrappedKey(
                    wrapped_key=bytes(doc.wrapped_key),
                    wrap_nonce=bytes(doc.wrap_nonce),
                    ephemeral_x25519_pk=bytes(doc.ephemeral_x25519_pk),
                    mlkem_ciphertext=bytes(doc.mlkem_ciphertext),
                    alg=doc.alg,
                ),
                x_sk,
                mlkem_sk,
            )
            ciphertext = file_path.read_bytes()
            plaintext = decrypt_file(
                EncryptedBlob(ciphertext=ciphertext, nonce=bytes(doc.nonce)),
                doc.id,
                data_key,
            )
        except VaultCryptoError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        _audit(request, "VAULT_DOWNLOAD", "Document", str(doc.id))
        safe_name = os.path.basename(doc.original_filename).replace('"', "")
        # ?inline=1 opens it in the browser to look at; the type comes from the file's
        # own bytes (PDF/JPEG/PNG only) and nosniff stops the browser guessing.
        disposition = "inline" if request.query_params.get("inline") == "1" else "attachment"
        response = HttpResponse(plaintext, content_type=doc.content_type)
        response["Content-Disposition"] = f'{disposition}; filename="{safe_name}"'
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "no-store"
        return response

    def destroy(self, request, pk=None):
        doc = get_object_or_404(Document, pk=pk)
        with transaction.atomic():
            erased = _erase_document(doc)
        if erased:
            _audit(request, "VAULT_ERASE", "Document", str(doc.id))
        return Response(DocumentMetadataSerializer(doc).data)


class EraseLearnerDocumentsView(APIView):
    permission_classes = [IsOwner]

    def post(self, request, learner_id):
        learner = get_object_or_404(Learner, pk=learner_id)
        count = 0
        with transaction.atomic():
            for doc in Document.objects.filter(learner=learner, erased_at__isnull=True):
                if _erase_document(doc):
                    count += 1
        _audit(
            request,
            "VAULT_ERASE_LEARNER",
            "Learner",
            str(learner.id),
            {"erased_count": count},
        )
        return Response({"learner_id": str(learner.id), "erased_count": count})
