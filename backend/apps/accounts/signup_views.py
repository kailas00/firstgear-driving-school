from django.contrib.auth import login
from django_ratelimit.decorators import ratelimit
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.crm.phone import InvalidPhone, normalize_phone
from apps.notifications.senders import SendError

from .models import InstructorProfile
from .serializers import UserMeSerializer
from .signup import (
    complete_signup,
    confirm_password_reset,
    start_password_reset,
    start_signup,
)
from .views import RATE_LIMIT_MSG, _ip_rate_key, _phone_rate_key

SIGNUP_START_OK_MSG = "If this number can be registered, we've sent a verification code."
RESET_START_OK_MSG = "If this number is registered, we've sent a reset code."
OTP_UNAVAILABLE_MSG = "WhatsApp is unavailable right now. Please try again later."


class SignupStartSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=32)
    email = serializers.EmailField(required=False, allow_blank=True, default="")


class SignupVerifySerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=32)
    code = serializers.CharField(max_length=6)
    password = serializers.CharField(min_length=8, write_only=True)


class PasswordResetStartSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=32)


class PasswordResetConfirmSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=32)
    code = serializers.CharField(max_length=6)
    new_password = serializers.CharField(min_length=8, write_only=True)


@ratelimit(key=_ip_rate_key, rate="5/m", method="POST", block=False)
@ratelimit(key=_phone_rate_key, rate="3/15m", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def signup_start_view(request):
    if getattr(request, "limited", False):
        return Response({"detail": RATE_LIMIT_MSG}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    serializer = SignupStartSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        phone = normalize_phone(serializer.validated_data["phone"])
    except InvalidPhone as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    try:
        start_signup(
            full_name=serializer.validated_data["full_name"],
            phone=phone,
            email=serializer.validated_data["email"],
        )
    except SendError:
        return Response({"detail": OTP_UNAVAILABLE_MSG}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    return Response({"detail": SIGNUP_START_OK_MSG}, status=status.HTTP_200_OK)


signup_start_view.csrf_exempt = False


@ratelimit(key=_ip_rate_key, rate="10/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def signup_verify_view(request):
    if getattr(request, "limited", False):
        return Response({"detail": RATE_LIMIT_MSG}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    serializer = SignupVerifySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        phone = normalize_phone(serializer.validated_data["phone"])
    except InvalidPhone as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Any client-supplied `role` field is strictly ignored.
        user = complete_signup(
            phone=phone,
            code=serializer.validated_data["code"],
            password=serializer.validated_data["password"],
        )
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    login(request, user, backend="apps.privacy.backends.LockoutAwareModelBackend")
    return Response(UserMeSerializer(user).data, status=status.HTTP_201_CREATED)


signup_verify_view.csrf_exempt = False


@ratelimit(key=_ip_rate_key, rate="5/m", method="POST", block=False)
@ratelimit(key=_phone_rate_key, rate="3/15m", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_start_view(request):
    if getattr(request, "limited", False):
        return Response({"detail": RATE_LIMIT_MSG}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    serializer = PasswordResetStartSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({"detail": RESET_START_OK_MSG}, status=status.HTTP_200_OK)

    try:
        phone = normalize_phone(serializer.validated_data["phone"])
    except InvalidPhone:
        return Response({"detail": RESET_START_OK_MSG}, status=status.HTTP_200_OK)

    try:
        start_password_reset(phone=phone)
    except SendError:
        return Response({"detail": OTP_UNAVAILABLE_MSG}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    return Response({"detail": RESET_START_OK_MSG}, status=status.HTTP_200_OK)


password_reset_start_view.csrf_exempt = False


@ratelimit(key=_ip_rate_key, rate="10/h", method="POST", block=False)
@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_confirm_view(request):
    if getattr(request, "limited", False):
        return Response({"detail": RATE_LIMIT_MSG}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    serializer = PasswordResetConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        phone = normalize_phone(serializer.validated_data["phone"])
    except InvalidPhone as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    try:
        confirm_password_reset(
            phone=phone,
            code=serializer.validated_data["code"],
            new_password=serializer.validated_data["new_password"],
            keep_session_key=request.session.session_key,
        )
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    return Response({"detail": "Password updated. You can now sign in."})


password_reset_confirm_view.csrf_exempt = False


class PublicInstructorListView(APIView):
    """Public instructor cards: never expose phone, email, or last name."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        profiles = (
            InstructorProfile.objects.select_related("user")
            .filter(is_active=True, user__is_active=True, show_on_website=True)
            .order_by("user__first_name", "id")
        )
        return Response(
            [
                {
                    "id": str(p.id),
                    "first_name": p.user.first_name or p.user.username,
                    "public_bio": p.public_bio,
                    "teaches_car": p.teaches_car,
                    "teaches_scooter": p.teaches_scooter,
                    "gender": p.user.gender,
                }
                for p in profiles
            ]
        )
