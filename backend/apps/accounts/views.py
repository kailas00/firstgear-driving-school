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
    # People who signed up with their mobile number never chose a username,
    # so a mobile number works here too.
    if not User.objects.filter(username=username).exists():
        try:
            phone = normalize_phone(username)
        except InvalidPhone:
            phone = None
        if phone:
            match = User.objects.filter(phone=phone, is_active=True).first()
            if match is not None:
                username = match.username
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
    "LEARNER": "learner1",
    "PARENT": "parent1",
}


@api_view(["GET"])
@permission_classes([AllowAny])
def demo_status_view(request):
    return Response(
        {
            "enabled": bool(settings.DEMO_MODE),
            "roles": list(DEMO_USERNAMES.keys()) if settings.DEMO_MODE else [],
            "usernames": DEMO_USERNAMES if settings.DEMO_MODE else {},
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def google_status_view(request):
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "") or ""
    return Response({"enabled": bool(client_id), "client_id": client_id})


@ratelimit(key=_ip_rate_key, rate="30/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def google_login_view(request):
    """Verify a Google ID token when GOOGLE_CLIENT_ID is configured."""
    if getattr(request, "limited", False):
        return Response({"detail": RATE_LIMIT_MSG}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "") or ""
    if not client_id:
        return Response(
            {"detail": "Google sign-in is not turned on yet. Use your username and password."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    credential = str(request.data.get("credential") or "").strip()
    if not credential:
        return Response(
            {"detail": "Google sign-in token is missing."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    import requests

    try:
        resp = requests.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": credential},
            timeout=5,
        )
    except requests.RequestException:
        return Response(
            {"detail": "Could not reach Google right now. Use your username and password."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if resp.status_code != 200:
        return Response(
            {"detail": "Invalid Google sign-in token."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    info = resp.json()
    if info.get("aud") != client_id or str(info.get("email_verified")).lower() != "true":
        return Response(
            {"detail": "Google account email could not be verified."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    email = str(info.get("email") or "").strip().lower()
    if not email:
        return Response({"detail": "No email on Google account."}, status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user is not None and user.role not in (User.Role.LEARNER, User.Role.PARENT):
        return Response(
            {"detail": "Staff and instructor accounts must sign in with username and password."},
            status=status.HTTP_403_FORBIDDEN,
        )
    if user is None:
        from apps.accounts.signup import _generate_username
        from apps.learners.models import Learner

        full_name = str(info.get("name") or email.split("@", 1)[0]).strip()
        first_name = str(info.get("given_name") or full_name.split(" ", 1)[0])[:150]
        last_name = str(info.get("family_name") or "")[:150]
        user = User.objects.create(
            username=_generate_username(full_name, "0000"),
            email=email,
            first_name=first_name,
            last_name=last_name,
            role=User.Role.LEARNER,
        )
        user.set_unusable_password()
        user.save(update_fields=["password"])
        Learner.objects.create(user=user, profile_complete=False)

    login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
    return Response(UserMeSerializer(user).data)


google_login_view.csrf_exempt = False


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


demo_login_view.csrf_exempt = False


@ratelimit(key=_ip_rate_key, rate="30/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    """Create a learner account with username and password (no phone/OTP required)."""
    if getattr(request, "limited", False):
        return Response({"detail": RATE_LIMIT_MSG}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    import re

    full_name = str(request.data.get("full_name") or "").strip()
    username = str(request.data.get("username") or "").strip()
    email = str(request.data.get("email") or "").strip().lower()
    password = str(request.data.get("password") or "")

    if not full_name:
        return Response({"detail": "Full name is required."}, status=status.HTTP_400_BAD_REQUEST)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,30}", username):
        return Response(
            {"detail": "Username must be 3 to 30 characters (letters, numbers, _, ., -)."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if len(password) < 8:
        return Response(
            {"detail": "Password must be at least 8 characters."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if User.objects.filter(username__iexact=username).exists():
        return Response({"detail": "That username is already taken."}, status=status.HTTP_400_BAD_REQUEST)
    if email and User.objects.filter(email__iexact=email).exists():
        return Response({"detail": "An account with that email already exists."}, status=status.HTTP_400_BAD_REQUEST)

    from apps.learners.models import Learner

    parts = full_name.split(" ", 1)
    first_name = parts[0][:150]
    last_name = parts[1][:150] if len(parts) > 1 else ""
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        role=User.Role.LEARNER,
        phone=None,
    )
    Learner.objects.create(user=user, profile_complete=False)
    login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
    return Response(UserMeSerializer(user).data, status=status.HTTP_201_CREATED)


register_view.csrf_exempt = False
