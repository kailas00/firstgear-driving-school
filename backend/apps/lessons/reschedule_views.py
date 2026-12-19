from datetime import datetime

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User

from .models import Lesson
from .reschedule import MoveError, move_lesson, needs_new_time, suggest_times

STAFF = (User.Role.OWNER, User.Role.STAFF)


def _row(lesson, *, with_phone: bool) -> dict:
    user = lesson.learner.user if lesson.learner else None
    return {
        "id": str(lesson.id),
        "learner_name": (user.get_full_name() or user.username) if user else "",
        "learner_phone": user.phone if (user and with_phone) else None,
        "start": lesson.start.isoformat(),
        "end": lesson.end.isoformat(),
        "vehicle_name": lesson.vehicle.name,
        "suggestions": suggest_times(lesson),
    }


class NeedsNewTimeView(APIView):
    """Staff: every lesson the system couldn't place. Learner: their own."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = request.user.role
        if role in STAFF:
            qs = needs_new_time()
        elif role == User.Role.LEARNER:
            qs = needs_new_time(Lesson.objects.filter(learner__user=request.user))
        else:
            return Response([])
        return Response([_row(l, with_phone=role in STAFF) for l in qs[:50]])


class MoveLessonView(APIView):
    """Move a lesson to one of the free times. The learner (their own) or staff."""

    permission_classes = [IsAuthenticated]

    def post(self, request, lesson_id):
        lesson = get_object_or_404(Lesson.objects.select_related("learner__user", "vehicle"), pk=lesson_id)
        role = request.user.role
        own = lesson.learner is not None and lesson.learner.user_id == request.user.id
        if not (role in STAFF or (role == User.Role.LEARNER and own)):
            return Response({"detail": "You can't move this lesson."}, status=status.HTTP_403_FORBIDDEN)
        # Learners only move lessons that lost their car; anything else follows the normal
        # cancel rules (late-cancel fee), so it can't be dodged by "moving" instead.
        if role not in STAFF and not needs_new_time(Lesson.objects.filter(pk=lesson.pk)).exists():
            return Response(
                {"detail": "This lesson still has its car. To change it, cancel and book again."},
                status=status.HTTP_409_CONFLICT,
            )
        try:
            new_start = datetime.fromisoformat(str(request.data.get("start", "")))
        except ValueError:
            return Response({"detail": "Pick a time."}, status=status.HTTP_400_BAD_REQUEST)
        if new_start.tzinfo is None or new_start.minute or new_start.second:
            return Response({"detail": "Pick a time on the hour."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            moved = move_lesson(lesson, new_start)
        except MoveError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response({"id": str(moved.id), "start": moved.start.isoformat(), "end": moved.end.isoformat()})
