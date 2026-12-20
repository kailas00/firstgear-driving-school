import re
import secrets

from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.audit import log_audit
from apps.core.permissions import HasRole
from apps.crm.phone import InvalidPhone, normalize_phone
from apps.notifications.senders import notify_contact, notify_user

from .models import Learner, ParentLink

MAX_ACTIVE_GUARDIANS = 4
NON_GUARDIAN_ROLES = (
    User.Role.STAFF,
    User.Role.INSTRUCTOR,
    User.Role.OWNER,
    User.Role.MECHANIC,
)


def _serialize_link(link: ParentLink) -> dict:
    return {
        "id": str(link.id),
        "parent_id": str(link.parent_id),
        "name": link.parent.get_full_name() or link.parent.username,
        "phone": link.parent.phone or "",
        "email": link.parent.email or "",
        "relationship": link.relationship,
        "can_view_progress": link.can_view_progress,
        "can_view_payments": link.can_view_payments,
        "can_receive_whatsapp": link.can_receive_whatsapp,
        "revoked_at": link.revoked_at.isoformat() if link.revoked_at else None,
    }


def _generate_parent_username(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", (name or "").strip().lower()).strip("_")
    base = f"parent_{slug[:14]}" if slug else "parent"
    candidate = f"{base}_{secrets.token_hex(2)}"
    while User.objects.filter(username=candidate).exists():
        candidate = f"{base}_{secrets.token_hex(3)}"
    return candidate


class GuardianCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    relationship = serializers.CharField(max_length=50)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        if not attrs.get("phone", "").strip() and not attrs.get("email", "").strip():
            raise serializers.ValidationError("Enter the guardian's email address or phone number.")
        attrs["email"] = attrs.get("email", "").strip().lower()
        return attrs


class MyGuardiansView(APIView):
    permission_classes = [HasRole(User.Role.LEARNER)]

    def get(self, request):
        learner = get_object_or_404(Learner, user=request.user)
        links = ParentLink.objects.select_related("parent").filter(learner=learner)
        return Response([_serialize_link(link) for link in links])

    def post(self, request):
        learner = get_object_or_404(Learner, user=request.user)
        serializer = GuardianCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = None
        raw_phone = serializer.validated_data["phone"].strip()
        if raw_phone:
            try:
                phone = normalize_phone(raw_phone)
            except InvalidPhone as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        invite_email = serializer.validated_data["email"]

        active_count = ParentLink.objects.filter(
            learner=learner, revoked_at__isnull=True
        ).count()
        if active_count >= MAX_ACTIVE_GUARDIANS:
            return Response(
                {"detail": f"Maximum {MAX_ACTIVE_GUARDIANS} active guardians allowed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        existing = User.objects.filter(phone=phone).first() if phone else None
        if existing is None and invite_email:
            existing = User.objects.filter(email__iexact=invite_email).first()
        if existing is not None and existing.role in NON_GUARDIAN_ROLES:
            return Response(
                {"detail": "This contact belongs to a school staff account and cannot be added as a guardian."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if existing is not None and existing.role != User.Role.PARENT:
            return Response(
                {"detail": "This contact is already registered to a learner account."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            if existing is None:
                parts = serializer.validated_data["name"].strip().split()
                first_name = parts[0] if parts else ""
                last_name = " ".join(parts[1:]) if len(parts) > 1 else ""
                parent_user = User.objects.create(
                    username=_generate_parent_username(serializer.validated_data["name"]),
                    first_name=first_name,
                    last_name=last_name,
                    email=invite_email,
                    phone=phone,
                    role=User.Role.PARENT,
                )
                parent_user.set_unusable_password()
                parent_user.save(update_fields=["password"])
            else:
                parent_user = existing

            link, _ = ParentLink.objects.update_or_create(
                parent=parent_user,
                learner=learner,
                defaults={
                    "relationship": serializer.validated_data["relationship"].strip(),
                    "revoked_at": None,
                },
            )
            learner_name = request.user.first_name or request.user.username
            if existing is not None:
                msg = (
                    f"FirstGear: {learner_name} added you as a view-only parent/guardian. "
                    f"Sign in at {settings.FRONTEND_URL} to view updates."
                )
                transaction.on_commit(
                    lambda: notify_user(parent_user, msg, subject="You were added as a guardian")
                )
            elif invite_email:
                msg = (
                    f"FirstGear: {learner_name} added you as a view-only parent/guardian. "
                    f"Sign up at {settings.FRONTEND_URL} with this email address to view updates."
                )
                transaction.on_commit(
                    lambda: notify_contact(invite_email, msg, subject="You were added as a guardian")
                )

        log_audit(
            request.user,
            "GUARDIAN_ADDED",
            "ParentLink",
            str(link.id),
            request=request,
            metadata={"learner_id": str(learner.id), "relationship": link.relationship},
        )
        return Response(_serialize_link(link), status=status.HTTP_201_CREATED)


class MyGuardianDetailView(APIView):
    permission_classes = [HasRole(User.Role.LEARNER)]

    def patch(self, request, link_id):
        learner = get_object_or_404(Learner, user=request.user)
        link = get_object_or_404(ParentLink.objects.select_related("parent"), pk=link_id, learner=learner)
        updated = []
        for field in ("can_view_progress", "can_view_payments", "can_receive_whatsapp"):
            if field in request.data:
                setattr(link, field, bool(request.data[field]))
                updated.append(field)
        if updated:
            link.save(update_fields=[*updated, "updated_at"])
            log_audit(
                request.user,
                "GUARDIAN_PERMISSIONS_UPDATED",
                "ParentLink",
                str(link.id),
                request=request,
                metadata={f: getattr(link, f) for f in updated},
            )
        return Response(_serialize_link(link))

    def delete(self, request, link_id):
        learner = get_object_or_404(Learner, user=request.user)
        link = get_object_or_404(ParentLink.objects.select_related("parent"), pk=link_id, learner=learner)
        if link.revoked_at is None:
            link.revoked_at = timezone.now()
            link.save(update_fields=["revoked_at", "updated_at"])
            learner_name = request.user.first_name or request.user.username
            notify_user(
                link.parent,
                f"FirstGear: Your view access for {learner_name} has been revoked.",
                subject="Guardian access removed",
            )
            log_audit(
                request.user,
                "GUARDIAN_REVOKED",
                "ParentLink",
                str(link.id),
                request=request,
            )
        return Response(_serialize_link(link))


class LearnerGuardiansReadView(APIView):
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]

    def get(self, request, learner_id):
        learner = get_object_or_404(Learner, pk=learner_id)
        links = ParentLink.objects.select_related("parent").filter(learner=learner)
        return Response([_serialize_link(link) for link in links])
