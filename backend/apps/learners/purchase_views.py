from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.permissions import HasRole
from apps.courses.models import Course

from . import purchase
from .models import Enrollment, Learner


def _me(request):
    return get_object_or_404(Learner, user=request.user)


class MyPurchaseView(APIView):
    permission_classes = [HasRole(User.Role.LEARNER)]

    def get(self, request):
        learner = _me(request)
        return Response(
            {
                "options": purchase.purchase_options(),
                "pending": purchase.pending_summary(learner),
                "has_active_course": Enrollment.objects.filter(
                    learner=learner, status=Enrollment.Status.ACTIVE
                ).exists(),
            }
        )

    def post(self, request):
        learner = _me(request)
        course_id = request.data.get("course_id")
        try:
            course = Course.objects.filter(pk=course_id, is_active=True).first() if course_id else None
        except Exception:  # malformed uuid
            course = None
        hours = request.data.get("hours")
        if isinstance(hours, str) and hours.isdigit():
            hours = int(hours)
        try:
            purchase.start_purchase(learner, course, request.data.get("plan"), hours, request.user)
        except purchase.PurchaseError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response({"pending": purchase.pending_summary(learner)}, status=status.HTTP_201_CREATED)


class MyPurchaseCancelView(APIView):
    permission_classes = [HasRole(User.Role.LEARNER)]

    def post(self, request):
        try:
            purchase.cancel_purchase(_me(request), request.user)
        except purchase.PurchaseError as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        return Response({"detail": "Your course request was cancelled."})
