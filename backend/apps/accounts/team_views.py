from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.audit import log_audit
from apps.core.permissions import IsOwner
from apps.crm.phone import InvalidPhone, normalize_phone

from .models import InstructorProfile, User
from .serializers import member_id

MANAGED_ROLES = (User.Role.STAFF, User.Role.INSTRUCTOR)


def _serialize_member(u: User) -> dict:
    prof = getattr(u, "instructor_profile", None)
    return {
        "id": str(u.id),
        "member_id": member_id(u),
        "username": u.username,
        "first_name": u.first_name,
        "last_name": u.last_name,
        "full_name": u.get_full_name() or u.username,
        "role": u.role,
        "phone": u.phone or "",
        "email": u.email or "",
        "email_reminders": u.email_reminders,
        "email_verified": u.email_verified,
        "is_active": u.is_active,
        "shift": prof.shift if prof else None,
        "teaches_car": prof.teaches_car if prof else None,
        "teaches_scooter": prof.teaches_scooter if prof else None,
    }


class TeamCreateSerializer(serializers.Serializer):
    username = serializers.RegexField(r"^[a-zA-Z0-9_.-]{3,32}$")
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    role = serializers.ChoiceField(choices=[(r, r) for r in MANAGED_ROLES])
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    password = serializers.CharField(min_length=8, write_only=True)
    shift = serializers.ChoiceField(
        choices=InstructorProfile.Shift.choices,
        required=False,
        default=InstructorProfile.Shift.BOTH,
    )
    teaches_car = serializers.BooleanField(required=False, default=True)
    teaches_scooter = serializers.BooleanField(required=False, default=False)


class TeamListCreateView(APIView):
    """Owner/Admin endpoint to list and create Staff and Instructor IDs."""

    permission_classes = [IsOwner]

    def get(self, request):
        users = (
            User.objects.select_related("instructor_profile")
            .filter(role__in=(User.Role.OWNER, User.Role.STAFF, User.Role.INSTRUCTOR))
            .order_by("role", "first_name", "username")
        )
        return Response([_serialize_member(u) for u in users])

    def post(self, request):
        serializer = TeamCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        if User.objects.filter(username__iexact=d["username"]).exists():
            return Response(
                {"detail": "That username is already taken."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        phone = None
        if d["phone"].strip():
            try:
                phone = normalize_phone(d["phone"])
            except InvalidPhone as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            if User.objects.filter(phone=phone).exists():
                return Response(
                    {"detail": "That phone number is already in use."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        probe = User(
            username=d["username"],
            first_name=d["first_name"],
            last_name=d["last_name"],
            email=d["email"],
        )
        try:
            validate_password(d["password"], user=probe)
        except DjangoValidationError as exc:
            return Response({"detail": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            user = User.objects.create_user(
                username=d["username"].strip().lower(),
                first_name=d["first_name"].strip(),
                last_name=d["last_name"].strip(),
                email=d["email"].strip(),
                phone=phone,
                password=d["password"],
                role=d["role"],
                is_staff=(d["role"] == User.Role.STAFF),
            )
            if d["role"] == User.Role.INSTRUCTOR:
                InstructorProfile.objects.create(
                    user=user,
                    shift=d["shift"],
                    teaches_car=d["teaches_car"],
                    teaches_scooter=d["teaches_scooter"],
                    is_active=True,
                )

        log_audit(
            request.user,
            "TEAM_MEMBER_CREATED",
            "User",
            str(user.id),
            request=request,
            metadata={"username": user.username, "role": user.role},
        )
        return Response(_serialize_member(user), status=status.HTTP_201_CREATED)


class TeamMemberDetailView(APIView):
    """Owner/Admin endpoint to update, activate/deactivate, or reset a staff/instructor password."""

    permission_classes = [IsOwner]

    def patch(self, request, user_id):
        target = get_object_or_404(
            User.objects.select_related("instructor_profile"),
            pk=user_id,
            role__in=MANAGED_ROLES  # never owners: no owner can reset another owner's password,
        )
        if "is_active" in request.data:
            new_active = bool(request.data["is_active"])
            if target.id == request.user.id and not new_active:
                return Response(
                    {"detail": "You cannot deactivate your own account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            target.is_active = new_active

        if "first_name" in request.data:
            target.first_name = str(request.data["first_name"] or "").strip()[:150]
        if "last_name" in request.data:
            target.last_name = str(request.data["last_name"] or "").strip()[:150]
        if "phone" in request.data:
            raw_phone = str(request.data["phone"] or "").strip()
            if raw_phone:
                try:
                    norm = normalize_phone(raw_phone)
                except InvalidPhone as exc:
                    return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
                if User.objects.filter(phone=norm).exclude(pk=target.pk).exists():
                    return Response(
                        {"detail": "That phone number is already in use."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                target.phone = norm
            else:
                target.phone = None

        if "password" in request.data and str(request.data["password"] or "").strip():
            new_pw = str(request.data["password"])
            try:
                validate_password(new_pw, user=target)
            except DjangoValidationError as exc:
                return Response({"detail": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
            target.set_password(new_pw)

        target.save()
        log_audit(
            request.user,
            "TEAM_MEMBER_UPDATED",
            "User",
            str(target.id),
            request=request,
            metadata={"username": target.username, "is_active": target.is_active},
        )
        return Response(_serialize_member(target))
