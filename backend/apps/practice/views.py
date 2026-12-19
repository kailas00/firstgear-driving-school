from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.permissions import HasRole, IsLearner
from apps.learners.access import parent_can
from apps.learners.models import Learner
from apps.lessons.models import Lesson

from .models import PracticeSession
from .services import (
    TIME_LIMIT,
    PracticeError,
    grade_session,
    readiness_for_learner,
    start_session,
)


class StartPracticeTestView(APIView):
    permission_classes = [IsLearner]

    def post(self, request):
        learner = get_object_or_404(Learner, user=request.user)
        try:
            session, questions = start_session(learner)
        except PracticeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "session_id": str(session.id),
                "started_at": session.started_at.isoformat(),
                "time_limit_seconds": int(TIME_LIMIT.total_seconds()),
                "questions": [
                    {
                        "id": str(q.id),
                        "text": q.text,
                        "options": q.options,
                        "category": q.category,
                    }
                    for q in questions
                ],
            },
            status=status.HTTP_201_CREATED,
        )


class SubmitPracticeTestView(APIView):
    permission_classes = [IsLearner]

    def post(self, request, session_id):
        session = get_object_or_404(
            PracticeSession.objects.select_related("learner__user"),
            pk=session_id,
        )
        if session.learner.user_id != request.user.id:
            return Response(
                {"detail": "You can only submit your own practice test."},
                status=status.HTTP_403_FORBIDDEN,
            )
        answers = request.data.get("answers")
        if not isinstance(answers, list):
            return Response(
                {"detail": "answers must be a list."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            result = grade_session(session, answers)
        except PracticeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)


class LearnerReadinessView(APIView):
    permission_classes = [
        HasRole(
            User.Role.OWNER,
            User.Role.STAFF,
            User.Role.LEARNER,
            User.Role.PARENT,
            User.Role.INSTRUCTOR,
        )
    ]

    def get(self, request, learner_id):
        learner = get_object_or_404(Learner, pk=learner_id)
        user = request.user
        if user.role == User.Role.LEARNER and learner.user_id != user.id:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        if user.role == User.Role.PARENT:
            if not parent_can(user, learner, "progress"):
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        if user.role == User.Role.INSTRUCTOR:
            if not Lesson.objects.filter(instructor=user, learner=learner).exists():
                return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        return Response(readiness_for_learner(learner))


class MyReadinessView(APIView):
    permission_classes = [IsLearner]

    def get(self, request):
        learner = get_object_or_404(Learner, user=request.user)
        return Response(readiness_for_learner(learner))
