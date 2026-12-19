import json
from datetime import datetime

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django_ratelimit.decorators import ratelimit
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.core.net import client_ip
from apps.core.permissions import IsStaffOrOwner
from apps.crm.phone import InvalidPhone, normalize_phone
from apps.notifications.senders import SendError

from .models import InstructorProfile, OtpChallenge, User
from .otp import OTP_TTL, issue_code, phone_hint, verify_code
from .serializers import (
    InstructorProfileSerializer,
    LoginSerializer,
    Otp2FaVerifySerializer,
    OtpRequestSerializer,
    OtpVerifySerializer,
    UserMeSerializer,
)

INVALID_CREDENTIALS_MSG = "Invalid username or password"
OTP_REQUEST_OK_MSG = "If this number is registered, we've sent a code."
OTP_VERIFY_FAIL_MSG = "Invalid or expired code."
OTP_SENDER_DOWN_MSG = (
    "WhatsApp is unavailable right now. Please sign in with your password."
)
STAFF_NO_PHONE_MSG = "Ask the owner to add your phone number."
RATE_LIMIT_MSG = "Too many requests. Please try again later."

STAFF_2FA_ROLES = (User.Role.STAFF, User.Role.OWNER)

CODE_LOGIN_ROLES = (
    User.Role.LEARNER,
    User.Role.PARENT,
    User.Role.INSTRUCTOR,
    User.Role.MECHANIC,
)


def _ip_rate_key(group, request) -> str:
    return client_ip(request) or "unknown"


def _phone_rate_key(group, request) -> str:
    raw = ""
    if hasattr(request, "data") and isinstance(request.data, dict):
        raw = str(request.data.get("phone") or "")
    elif request.body:
        try:
            body = json.loads(request.body.decode("utf-8"))
            if isinstance(body, dict):
                raw = str(body.get("phone") or "")
        except (ValueError, UnicodeDecodeError):
            raw = ""
    if not raw:
        raw = request.POST.get("phone", "")
    try:
        return normalize_phone(raw)
    except InvalidPhone:
        return raw.strip() or "invalid"


@ensure_csrf_cookie
@api_view(["GET"])
@permission_classes([AllowAny])
def csrf_view(request):
    return Response({"detail": "ok"})


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"detail": INVALID_CREDENTIALS_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    username = serializer.validated_data["username"]
    password = serializer.validated_data["password"]
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response(
            {"detail": INVALID_CREDENTIALS_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if settings.STAFF_WHATSAPP_2FA and user.role in STAFF_2FA_ROLES:
        if not user.phone:
            return Response(
                {"detail": STAFF_NO_PHONE_MSG},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            issue_code(user, OtpChallenge.Purpose.STAFF_2FA)
        except SendError:
            return Response(
                {"detail": OTP_SENDER_DOWN_MSG},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        request.session["pending_2fa"] = {
            "user_id": str(user.id),
            "at": timezone.now().isoformat(),
        }
        return Response(
            {
                "otp_required": True,
                "phone_hint": phone_hint(user.phone),
            }
        )

    login(request, user)
    return Response(UserMeSerializer(user).data)


# DRF's @api_view marks the view csrf_exempt; clear it so CsrfViewMiddleware
# enforces CSRF on login requests from unauthenticated clients.
login_view.csrf_exempt = False


@ratelimit(key=_ip_rate_key, rate="10/h", method="POST", block=False)
@ratelimit(key=_phone_rate_key, rate="3/15m", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def otp_request_view(request):
    if getattr(request, "limited", False):
        return Response(
            {"detail": RATE_LIMIT_MSG},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    serializer = OtpRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({"detail": OTP_REQUEST_OK_MSG}, status=status.HTTP_200_OK)

    try:
        phone = normalize_phone(serializer.validated_data["phone"])
    except InvalidPhone:
        return Response({"detail": OTP_REQUEST_OK_MSG}, status=status.HTTP_200_OK)

    user = User.objects.filter(phone=phone, is_active=True).first()
    if user is not None and user.role in CODE_LOGIN_ROLES:
        try:
            issue_code(user, OtpChallenge.Purpose.LOGIN)
        except SendError:
            return Response(
                {"detail": OTP_SENDER_DOWN_MSG},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

    return Response({"detail": OTP_REQUEST_OK_MSG}, status=status.HTTP_200_OK)


otp_request_view.csrf_exempt = False


@ratelimit(key=_ip_rate_key, rate="10/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def otp_verify_view(request):
    if getattr(request, "limited", False):
        return Response(
            {"detail": RATE_LIMIT_MSG},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    serializer = OtpVerifySerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"detail": OTP_VERIFY_FAIL_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        phone = normalize_phone(serializer.validated_data["phone"])
    except InvalidPhone:
        return Response(
            {"detail": OTP_VERIFY_FAIL_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = User.objects.filter(phone=phone, is_active=True).first()
    if (
        user is None
        or user.role not in CODE_LOGIN_ROLES
        or not verify_code(user, OtpChallenge.Purpose.LOGIN, serializer.validated_data["code"])
    ):
        return Response(
            {"detail": OTP_VERIFY_FAIL_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
    return Response(UserMeSerializer(user).data)


otp_verify_view.csrf_exempt = False


@ratelimit(key=_ip_rate_key, rate="10/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def otp_verify_2fa_view(request):
    if getattr(request, "limited", False):
        return Response(
            {"detail": RATE_LIMIT_MSG},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    pending = request.session.get("pending_2fa")
    if not isinstance(pending, dict):
        return Response(
            {"detail": OTP_VERIFY_FAIL_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    raw_user_id = pending.get("user_id")
    raw_at = pending.get("at")
    try:
        started_at = datetime.fromisoformat(str(raw_at))
    except (TypeError, ValueError):
        request.session.pop("pending_2fa", None)
        return Response(
            {"detail": OTP_VERIFY_FAIL_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if timezone.is_naive(started_at):
        started_at = timezone.make_aware(started_at, timezone.get_current_timezone())

    if timezone.now() - started_at > OTP_TTL:
        request.session.pop("pending_2fa", None)
        return Response(
            {"detail": OTP_VERIFY_FAIL_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = Otp2FaVerifySerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"detail": OTP_VERIFY_FAIL_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = User.objects.filter(
        pk=raw_user_id,
        is_active=True,
        role__in=STAFF_2FA_ROLES,
    ).first()
    if user is None or not verify_code(
        user,
        OtpChallenge.Purpose.STAFF_2FA,
        serializer.validated_data["code"],
    ):
        return Response(
            {"detail": OTP_VERIFY_FAIL_MSG},
            status=status.HTTP_400_BAD_REQUEST,
        )

    request.session.pop("pending_2fa", None)
    login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
    return Response(UserMeSerializer(user).data)


otp_verify_2fa_view.csrf_exempt = False


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_view(request):
    return Response(UserMeSerializer(request.user).data)


class InstructorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = InstructorProfile.objects.select_related("user").order_by(
        "user__first_name",
        "user__last_name",
        "user__username",
    )
    serializer_class = InstructorProfileSerializer
    permission_classes = [IsStaffOrOwner]


# ---------------------------------------------------------------- demo mode
# Lets an evaluator open the app as any role in one click. Off unless
# DEMO_MODE=True, so a production deployment never exposes it.
DEMO_USERNAMES = {
    "OWNER": "owner",
    "STAFF": "staff1",
    "INSTRUCTOR": "instructor1",
    "MECHANIC": "mechanic1",
    "LEARNER": "learner1",
    "PARENT": "parent1",
}


@api_view(["GET"])
@permission_classes([AllowAny])
def demo_status_view(request):
    return Response({"enabled": bool(settings.DEMO_MODE)})


@ratelimit(key=_ip_rate_key, rate="120/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def demo_login_view(request):
    if not settings.DEMO_MODE:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
    if getattr(request, "limited", False):
        return Response({"detail": RATE_LIMIT_MSG}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    role = str(request.data.get("role") or "").upper()
    username = DEMO_USERNAMES.get(role)
    if username is None:
        return Response({"detail": "Unknown role."}, status=status.HTTP_400_BAD_REQUEST)
    user = User.objects.filter(username=username, role=role, is_active=True).first()
    if user is None:
        return Response(
            {"detail": "Demo data is not loaded. Run seed_full_demo."},
            status=status.HTTP_404_NOT_FOUND,
        )
    login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
    return Response(UserMeSerializer(user).data)
