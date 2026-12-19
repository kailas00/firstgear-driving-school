from datetime import date

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.learners.models import Learner

from .models import WaitlistEntry
from .slots import DAY_END, DAY_START, MAX_HOURS, MIN_HOURS
from .waitlist import MAX_WAITING_PER_LEARNER

STAFF = (User.Role.OWNER, User.Role.STAFF)


def _row(e: WaitlistEntry, *, with_name: bool) -> dict:
    ahead = WaitlistEntry.objects.filter(
        on_date=e.on_date, status=WaitlistEntry.Status.WAITING, created_at__lt=e.created_at
    ).count()
    return {
        "id": str(e.id),
        "on_date": e.on_date.isoformat(),
        "hours": e.hours,
        "from_hour": e.from_hour,
        "to_hour": e.to_hour,
        "status": e.status,
        "place": ahead + 1,
        "learner_name": (e.learner.user.get_full_name() or e.learner.user.username) if with_name else None,
    }


class WaitlistView(APIView):
    """Learners join a waitlist for a full day; the first free time is booked for them by itself."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = WaitlistEntry.objects.select_related("learner__user").filter(
            status=WaitlistEntry.Status.WAITING, on_date__gte=timezone.localdate()
        )
        if request.user.role in STAFF:
            return Response([_row(e, with_name=True) for e in qs[:100]])
        if request.user.role == User.Role.LEARNER:
            return Response([_row(e, with_name=False) for e in qs.filter(learner__user=request.user)])
        return Response([])

    def post(self, request):
        if request.user.role != User.Role.LEARNER:
            return Response({"detail": "Only learners join the waitlist."}, status=status.HTTP_403_FORBIDDEN)
        learner = get_object_or_404(Learner, user=request.user)
        try:
            on_date = date.fromisoformat(str(request.data.get("on_date")))
            hours = int(request.data.get("hours", MIN_HOURS))
            from_hour = int(request.data.get("from_hour", DAY_START.hour))
            to_hour = int(request.data.get("to_hour", DAY_END.hour))
        except (TypeError, ValueError):
            return Response({"detail": "Pick a day and times."}, status=status.HTTP_400_BAD_REQUEST)
        if on_date < timezone.localdate():
            return Response({"detail": "Pick today or a later day."}, status=status.HTTP_400_BAD_REQUEST)
        if not MIN_HOURS <= hours <= MAX_HOURS or not (
            DAY_START.hour <= from_hour and from_hour + hours <= to_hour <= DAY_END.hour
        ):
            return Response({"detail": "Those times don't fit the day."}, status=status.HTTP_400_BAD_REQUEST)
        mine = WaitlistEntry.objects.filter(learner=learner, status=WaitlistEntry.Status.WAITING)
        if mine.filter(on_date=on_date).exists():
            return Response({"detail": "You're already waiting for that day."}, status=status.HTTP_409_CONFLICT)
        if mine.count() >= MAX_WAITING_PER_LEARNER:
            return Response(
                {"detail": f"You can wait for up to {MAX_WAITING_PER_LEARNER} days at once."},
                status=status.HTTP_409_CONFLICT,
            )
        vehicle_type = (
            learner.enrollments.filter(status="ACTIVE").values_list("course__vehicle_type", flat=True).first()
        )
        if vehicle_type is None:
            return Response(
                {"detail": "Join a course first, then you can wait for a time."},
                status=status.HTTP_409_CONFLICT,
            )
        entry = WaitlistEntry.objects.create(
            learner=learner, on_date=on_date, hours=hours, from_hour=from_hour, to_hour=to_hour,
            vehicle_type=vehicle_type or "CAR",
        )
        return Response(_row(entry, with_name=False), status=status.HTTP_201_CREATED)


class WaitlistLeaveView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, entry_id):
        entry = get_object_or_404(WaitlistEntry, pk=entry_id, status=WaitlistEntry.Status.WAITING)
        if request.user.role not in STAFF and entry.learner.user_id != request.user.id:
            return Response(status=status.HTTP_404_NOT_FOUND)
        entry.status = WaitlistEntry.Status.CANCELLED
        entry.save(update_fields=["status", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)
