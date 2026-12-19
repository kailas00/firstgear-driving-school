# TODO(core): WhatsApp OTP login, staff 2FA, rate limiting, login lockout

from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.core.permissions import IsStaffOrOwner

from .models import InstructorProfile
from .serializers import InstructorProfileSerializer, LoginSerializer, UserMeSerializer

INVALID_CREDENTIALS_MSG = "Invalid username or password"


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


class InstructorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = InstructorProfile.objects.select_related("user").order_by(
        "user__first_name",
        "user__last_name",
        "user__username",
    )
    serializer_class = InstructorProfileSerializer
    permission_classes = [IsStaffOrOwner]
