from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.views.decorators.csrf import ensure_csrf_cookie
from django_ratelimit.decorators import ratelimit
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.core.net import client_ip
from apps.core.permissions import IsStaffOrOwner
from apps.crm.phone import InvalidPhone, normalize_phone

from . import emailing
from .models import InstructorProfile, User
from .serializers import (
    InstructorProfileSerializer,
    LoginSerializer,
    UserMeSerializer,
)

INVALID_CREDENTIALS_MSG = "Invalid username or password"
RATE_LIMIT_MSG = "Too many requests. Please try again later."
RESET_START_OK_MSG = "If that email is registered and confirmed, we've sent a reset link."
BAD_LINK_MSG = "This link is invalid or has expired. Ask for a new one."


def _ip_rate_key(group, request) -> str:
    return client_ip(request) or "unknown"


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

    login(request, user)
    return Response(UserMeSerializer(user).data)


# DRF's @api_view marks the view csrf_exempt; clear it so CsrfViewMiddleware
# enforces CSRF on login requests from unauthenticated clients.
login_view.csrf_exempt = False


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_view(request):
    return Response(UserMeSerializer(request.user).data)


class InstructorViewSet(
    viewsets.mixins.ListModelMixin,
    viewsets.mixins.RetrieveModelMixin,
    viewsets.mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = InstructorProfile.objects.select_related("user", "assigned_vehicle").order_by(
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
        user.email_verified = True
        user.save(update_fields=["password", "email_verified"])
        Learner.objects.create(user=user, profile_complete=False)
    else:
        # Google vouches for this address; keep the stored one in step.
        changed = []
        if not user.email_verified and user.has_usable_password():
            # Someone may have signed up with this address before its owner did, and
            # knows that password. Cut it off: the owner now signs in through Google
            # (or resets the password by email), and old sessions stop working.
            user.set_unusable_password()
            changed.append("password")
        if user.email != email:
            user.email = email
            changed.append("email")
        if not user.email_verified:
            user.email_verified = True
            changed.append("email_verified")
        if changed:
            user.save(update_fields=changed)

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
    if email:
        try:
            validate_email(email)
        except DjangoValidationError:
            return Response({"detail": "Enter a valid email address."}, status=status.HTTP_400_BAD_REQUEST)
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
    if email:
        emailing.send_verification_email(user)
    login(request, user, backend=settings.AUTHENTICATION_BACKENDS[0])
    return Response(UserMeSerializer(user).data, status=status.HTTP_201_CREATED)


register_view.csrf_exempt = False


# ------------------------------------------------------- email preferences
def _bad(msg, code=status.HTTP_400_BAD_REQUEST):
    return Response({"detail": msg}, status=code)


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def preferences_view(request):
    """Change your own reminder email and whether reminders are sent to it."""
    user = request.user
    data = request.data
    changed_email = False
    update_fields = []

    if "email" in data:
        raw = data.get("email")
        if raw is not None and not isinstance(raw, str):
            return _bad("Enter a valid email address.")
        email = (raw or "").strip().lower()
        if email:
            try:
                validate_email(email)
            except DjangoValidationError:
                return _bad("Enter a valid email address.")
            if len(email) > 254:
                return _bad("That email address is too long.")
            if User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
                return _bad("That email is already used by another account.")
        if email != (user.email or "").lower():
            changed_email = True
            user.email = email
            user.email_verified = False
            update_fields += ["email", "email_verified"]

    if "email_reminders" in data:
        value = data.get("email_reminders")
        if not isinstance(value, bool):
            return _bad("Email reminders must be true or false.")
        user.email_reminders = value
        update_fields.append("email_reminders")

    if update_fields:
        user.save(update_fields=update_fields)
    if changed_email and user.email and emailing.resend_allowed(user):
        emailing.send_verification_email(user)
    return Response(UserMeSerializer(user).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def email_resend_view(request):
    user = request.user
    if not user.email:
        return _bad("Add an email address first.")
    if user.email_verified:
        return _bad("Your email is already confirmed.")
    if not emailing.resend_allowed(user):
        return _bad(
            "You have asked for too many emails. Please try again in an hour.",
            status.HTTP_429_TOO_MANY_REQUESTS,
        )
    emailing.send_verification_email(user)
    return Response({"detail": "We sent a confirmation link to your email."})


@ratelimit(key=_ip_rate_key, rate="30/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def email_verify_view(request):
    """Opened from the link in the mailbox, so no login is needed."""
    if getattr(request, "limited", False):
        return _bad(RATE_LIMIT_MSG, status.HTTP_429_TOO_MANY_REQUESTS)
    token = request.data.get("token")
    if not isinstance(token, str) or not token:
        return _bad(BAD_LINK_MSG)
    try:
        payload = emailing.read_verify_token(token)
    except signing.BadSignature:
        return _bad(BAD_LINK_MSG)
    user = User.objects.filter(pk=payload.get("uid"), is_active=True).first() if payload.get("uid") else None
    if user is None or not user.email or user.email != payload.get("email"):
        return _bad("This link is for an email address that is no longer on your account.")
    if not user.email_verified:
        user.email_verified = True
        user.save(update_fields=["email_verified"])
    return Response({"detail": "Your email is confirmed."})


email_verify_view.csrf_exempt = False


# ------------------------------------------------------- password reset (email)
@ratelimit(key=_ip_rate_key, rate="10/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_start_view(request):
    if getattr(request, "limited", False):
        return _bad(RATE_LIMIT_MSG, status.HTTP_429_TOO_MANY_REQUESTS)
    email = request.data.get("email")
    email = email.strip().lower() if isinstance(email, str) else ""
    if email:
        user = User.objects.filter(email__iexact=email, email_verified=True, is_active=True).first()
        if user is not None and user.has_usable_password():
            emailing.send_reset_email(user)
    return Response({"detail": RESET_START_OK_MSG})


password_reset_start_view.csrf_exempt = False


@ratelimit(key=_ip_rate_key, rate="10/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_confirm_view(request):
    if getattr(request, "limited", False):
        return _bad(RATE_LIMIT_MSG, status.HTTP_429_TOO_MANY_REQUESTS)
    token = request.data.get("token")
    new_password = request.data.get("new_password")
    if not isinstance(token, str) or not isinstance(new_password, str):
        return _bad(BAD_LINK_MSG)
    try:
        payload = emailing.read_reset_token(token)
    except signing.BadSignature:
        return _bad(BAD_LINK_MSG)
    user = User.objects.filter(pk=payload.get("uid"), is_active=True).first() if payload.get("uid") else None
    if user is None or user.password[-12:] != payload.get("pw"):
        return _bad(BAD_LINK_MSG)
    try:
        validate_password(new_password, user=user)
    except DjangoValidationError as exc:
        return _bad(" ".join(exc.messages))
    from .signup import _clear_lockout_counters, invalidate_other_sessions

    user.set_password(new_password)
    user.save(update_fields=["password"])
    _clear_lockout_counters(user)
    invalidate_other_sessions(user, keep_session_key=request.session.session_key)
    return Response({"detail": "Password updated. You can now sign in."})


password_reset_confirm_view.csrf_exempt = False
