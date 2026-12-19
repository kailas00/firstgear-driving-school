from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.permissions import HasRole, IsStaffOrOwner
from apps.learners.access import parent_can
from apps.learners.models import Enrollment, Learner

from .attendance import complete_lesson_with_credits, lesson_pin, start_lesson_with_pin
from .credits import InsufficientCredits, adjust, balance, consume_simulator
from .models import CreditEntry, Lesson


def _serialize_entry(e: CreditEntry) -> dict:
    return {
        "id": str(e.id),
        "credit_type": e.credit_type,
        "kind": e.kind,
        "quantity": e.quantity,
        "lesson_id": str(e.lesson_id) if e.lesson_id else None,
        "reason": e.reason,
        "created_at": e.created_at.isoformat(),
    }


def _summary_for_enrollment(enrollment: Enrollment, *, include_entries: bool = False) -> dict:
    data = {
        "enrollment_id": str(enrollment.id),
        "lesson": balance(enrollment, CreditEntry.CreditType.LESSON),
        "simulator": balance(enrollment, CreditEntry.CreditType.SIMULATOR),
    }
    if include_entries:
        entries = CreditEntry.objects.filter(enrollment=enrollment).order_by("-created_at")[:20]
        data["entries"] = [_serialize_entry(e) for e in entries]
    return data


class MyCreditsView(APIView):
    permission_classes = [HasRole(User.Role.LEARNER, User.Role.PARENT)]

    def get(self, request):
        user = request.user
        if user.role == User.Role.LEARNER:
            learner = get_object_or_404(Learner, user=user)
        else:
            learner_id = request.query_params.get("learner_id")
            if not learner_id:
                return Response(
                    {"detail": "learner_id is required for parent view."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            learner = get_object_or_404(Learner, pk=learner_id)
            if not parent_can(user, learner, "progress"):
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)

        enrollment = (
            Enrollment.objects.filter(learner=learner, status=Enrollment.Status.ACTIVE)
            .order_by("-start_date")
            .first()
        )
        if enrollment is None:
            return Response(
                {
                    "enrollment_id": None,
                    "lesson": {"available": 0, "reserved": 0, "completed": 0, "total": 0},
                    "simulator": {"available": 0, "reserved": 0, "completed": 0, "total": 0},
                }
            )
        return Response(_summary_for_enrollment(enrollment, include_entries=False))


class EnrollmentCreditsView(APIView):
    permission_classes = [IsStaffOrOwner]

    def get(self, request, enrollment_id):
        enrollment = get_object_or_404(Enrollment, pk=enrollment_id)
        return Response(_summary_for_enrollment(enrollment, include_entries=True))


class EnrollmentCreditsAdjustView(APIView):
    permission_classes = [IsStaffOrOwner]

    def post(self, request, enrollment_id):
        enrollment = get_object_or_404(Enrollment, pk=enrollment_id)
        credit_type = str(request.data.get("credit_type") or CreditEntry.CreditType.LESSON).upper()
        reason = str(request.data.get("reason") or "")
        try:
            delta = int(request.data.get("delta"))
        except (TypeError, ValueError):
            return Response({"detail": "delta must be an integer."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            entry = adjust(enrollment, credit_type, delta, reason, request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(_serialize_entry(entry), status=status.HTTP_201_CREATED)


class LessonPinView(APIView):
    permission_classes = [HasRole(User.Role.LEARNER, User.Role.PARENT)]

    def get(self, request, lesson_id):
        lesson = get_object_or_404(Lesson.objects.select_related("learner"), pk=lesson_id)
        user = request.user
        if user.role == User.Role.LEARNER:
            if lesson.learner is None or lesson.learner.user_id != user.id:
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        elif lesson.learner is None or not parent_can(user, lesson.learner, "progress"):
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        return Response({"lesson_id": str(lesson.id), "pin": lesson_pin(lesson)})


class LessonStartPinView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR)]

    def post(self, request, lesson_id):
        lesson = get_object_or_404(Lesson, pk=lesson_id)
        pin = str(request.data.get("pin") or "")
        try:
            lesson = start_lesson_with_pin(lesson, actor=request.user, pin=pin)
        except PermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "id": str(lesson.id),
                "status": lesson.status,
                "started_at": lesson.started_at.isoformat() if lesson.started_at else None,
            }
        )


class LessonCompleteView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR)]

    def post(self, request, lesson_id):
        lesson = get_object_or_404(
            Lesson.objects.select_related("learner__user", "enrollment"),
            pk=lesson_id,
        )
        try:
            lesson = complete_lesson_with_credits(lesson, actor=request.user)
        except PermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "id": str(lesson.id),
                "status": lesson.status,
                "actual_end": lesson.actual_end.isoformat() if lesson.actual_end else None,
                "delivered_minutes": lesson.delivered_minutes,
                "needs_makeup": lesson.needs_makeup,
            }
        )


class SimulatorLogView(APIView):
    permission_classes = [IsStaffOrOwner]

    def post(self, request):
        enrollment_id = request.data.get("enrollment_id")
        if not enrollment_id:
            return Response(
                {"detail": "enrollment_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        enrollment = get_object_or_404(Enrollment, pk=enrollment_id)
        try:
            entry = consume_simulator(enrollment, actor=request.user)
        except InsufficientCredits as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(_serialize_entry(entry), status=status.HTTP_201_CREATED)
