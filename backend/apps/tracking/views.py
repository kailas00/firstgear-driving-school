from datetime import timedelta
from decimal import Decimal

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.permissions import HasRole
from apps.learners.models import ParentLink
from apps.lessons.models import Lesson

from .models import LocationPing
from .services import estimate_eta_minutes

TRACKING_WINDOW_BEFORE = timedelta(minutes=30)
PING_MIN_INTERVAL = timedelta(seconds=10)


class PingInputSerializer(serializers.Serializer):
    lat = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
    )
    lng = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
    )
    accuracy_m = serializers.FloatField(required=False, allow_null=True, default=None)


class LessonPingView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR)]

    def post(self, request, lesson_id):
        lesson = get_object_or_404(Lesson, pk=lesson_id)
        if lesson.instructor_id != request.user.id:
            return Response(
                {"detail": "Only the lesson's instructor can share location."},
                status=status.HTTP_403_FORBIDDEN,
            )

        now = timezone.now()
        if now < lesson.start - TRACKING_WINDOW_BEFORE or now > lesson.end:
            return Response(
                {"detail": "Location sharing is only allowed from 30 minutes before start until lesson end."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        last_ping = (
            LocationPing.objects.filter(lesson=lesson)
            .order_by("-recorded_at")
            .first()
        )
        if last_ping is not None and (now - last_ping.recorded_at) < PING_MIN_INTERVAL:
            return Response(
                {"detail": "Too many pings. Wait 10 seconds before sending another."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        serializer = PingInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ping = LocationPing.objects.create(
            lesson=lesson,
            instructor=request.user,
            lat=serializer.validated_data["lat"],
            lng=serializer.validated_data["lng"],
            accuracy_m=serializer.validated_data["accuracy_m"],
            recorded_at=now,
        )
        return Response(
            {
                "id": str(ping.id),
                "lat": float(ping.lat),
                "lng": float(ping.lng),
                "recorded_at": ping.recorded_at.isoformat(),
            },
            status=status.HTTP_201_CREATED,
        )


class LessonLatestPingView(APIView):
    permission_classes = [
        HasRole(User.Role.LEARNER, User.Role.PARENT, User.Role.STAFF, User.Role.OWNER)
    ]

    def get(self, request, lesson_id):
        lesson = get_object_or_404(
            Lesson.objects.select_related("learner__user"),
            pk=lesson_id,
        )
        user = request.user
        if user.role == User.Role.LEARNER:
            if lesson.learner is None or lesson.learner.user_id != user.id:
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        elif user.role == User.Role.PARENT:
            if lesson.learner is None or not ParentLink.objects.filter(
                parent=user, learner=lesson.learner
            ).exists():
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)

        now = timezone.now()
        if now < lesson.start - TRACKING_WINDOW_BEFORE or now > lesson.end:
            return Response(
                {"detail": "Live location is not available outside the lesson window."},
                status=status.HTTP_404_NOT_FOUND,
            )

        ping = (
            LocationPing.objects.filter(lesson=lesson)
            .order_by("-recorded_at")
            .first()
        )
        if ping is None:
            return Response(
                {"detail": "No location ping yet."},
                status=status.HTTP_404_NOT_FOUND,
            )

        pickup_lat = (
            float(lesson.learner.pickup_lat)
            if lesson.learner is not None and lesson.learner.pickup_lat is not None
            else None
        )
        pickup_lng = (
            float(lesson.learner.pickup_lng)
            if lesson.learner is not None and lesson.learner.pickup_lng is not None
            else None
        )
        eta = None
        if pickup_lat is not None and pickup_lng is not None:
            eta = estimate_eta_minutes(
                float(ping.lat),
                float(ping.lng),
                pickup_lat,
                pickup_lng,
            )

        return Response(
            {
                "lesson_id": str(lesson.id),
                "lat": float(ping.lat),
                "lng": float(ping.lng),
                "accuracy_m": ping.accuracy_m,
                "recorded_at": ping.recorded_at.isoformat(),
                "pickup_lat": pickup_lat,
                "pickup_lng": pickup_lng,
                "eta_minutes": eta,
            }
        )
