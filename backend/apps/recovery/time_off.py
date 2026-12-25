"""Instructor time off.

* Sick from today or tomorrow, up to 3 days in two weeks: takes effect at once, lessons move by themselves.
* Any other sick report waits for the office, like leave.
* Leave: the instructor asks, the office says yes or no. Lessons move only on yes.
* The office can also enter either one for an instructor who phoned in.
"""

from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.audit import log_audit
from apps.core.permissions import HasRole, IsStaffOrOwner
from apps.lessons.timetable import lock_timetable
from apps.notifications.senders import notify_users

from .engine import affected_lessons, generate_recovery_plan
from .models import Unavailability
from .smart import auto_apply

INSTRUCTOR = Unavailability.ResourceType.INSTRUCTOR


SICK_NOTICE_DAYS = 1  # from today or tomorrow
SICK_DAYS = 3  # this many self-reported days...
SICK_WINDOW = timedelta(days=14)  # ...in any two weeks


def _days(start, end) -> int:
    return (timezone.localtime(end).date() - timezone.localtime(start).date()).days + 1


def _needs_no_approval(instructor, data) -> bool:
    """Short sickness that starts now. Anything else could be a way around asking for leave."""
    start, end = data["start"], data["end"]
    today, first = timezone.localdate(), timezone.localtime(start).date()
    if data["reason"] != Unavailability.Reason.SICK:
        return False
    if not today <= first <= today + timedelta(days=SICK_NOTICE_DAYS):
        return False
    mine = Unavailability.objects.filter(resource_type=INSTRUCTOR, instructor=instructor)
    # The office already said no to these days, or ended time off on them.
    if (
        mine.filter(active=False, decided_at__isnull=False, start__lt=end, end__gt=start)
        .exclude(decided_by=instructor)
        .exists()
    ):
        return False
    # Several short reports in a row count together.
    recent = mine.filter(
        active=True, reason=Unavailability.Reason.SICK, created_by=instructor, decided_by=instructor,
        end__gt=start - SICK_WINDOW,
    )
    return _days(start, end) + sum(_days(u.start, u.end) for u in recent) <= SICK_DAYS


def _state(u: Unavailability) -> str:
    if u.active:
        return "APPROVED"
    return "DECLINED" if u.decided_at else "WAITING"


def _row(u: Unavailability) -> dict:
    return {
        "id": str(u.id),
        "instructor_name": u.instructor.get_full_name() or u.instructor.username,
        "start": u.start.isoformat(),
        "end": u.end.isoformat(),
        "reason": u.reason,
        "state": _state(u),
        # Only worth counting while somebody still has to decide.
        "lessons": len(affected_lessons(u)) if _state(u) == "WAITING" else 0,
    }


def _take_effect(u: Unavailability, actor) -> dict:
    """Block the time and move the lessons in it. Returns how many moved and how many still need a time."""
    lock_timetable()
    u.active = True
    u.decided_at = timezone.now()
    u.decided_by = actor
    u.save(update_fields=["active", "decided_at", "decided_by", "updated_at"])
    outcome = auto_apply(generate_recovery_plan(u), actor)
    log_audit(actor, "TIME_OFF_APPROVED", "Unavailability", str(u.id))
    return {"moved": len(outcome["moved"]), "needs_new_time": len(outcome["needs_new_time"])}


class TimeOffInput(serializers.Serializer):
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    reason = serializers.ChoiceField(choices=[Unavailability.Reason.SICK, Unavailability.Reason.LEAVE])
    instructor_id = serializers.UUIDField(required=False)

    def validate(self, data):
        if data["end"] <= data["start"]:
            raise serializers.ValidationError("The last day must be the same as or after the first.")
        if data["end"] <= timezone.now():
            raise serializers.ValidationError("Pick today or a later day.")
        return data


class TimeOffView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR, User.Role.STAFF, User.Role.OWNER)]

    def get(self, request):
        qs = Unavailability.objects.select_related("instructor").filter(
            resource_type=INSTRUCTOR, end__gte=timezone.now()
        )
        if request.user.role == User.Role.INSTRUCTOR:
            qs = qs.filter(instructor=request.user)
        rows = [_row(u) for u in qs.order_by("start")]
        rows.sort(key=lambda r: r["state"] != "WAITING")
        return Response(rows)

    @transaction.atomic
    def post(self, request):
        serializer = TimeOffInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        by_office = request.user.role != User.Role.INSTRUCTOR
        instructor = request.user
        if by_office:
            instructor = get_object_or_404(User, pk=data.get("instructor_id"), role=User.Role.INSTRUCTOR)
        lock_timetable()  # two quick taps must not make two requests
        clash = Unavailability.objects.filter(
            resource_type=INSTRUCTOR, instructor=instructor, start__lt=data["end"], end__gt=data["start"]
        )
        if any(_state(u) != "DECLINED" for u in clash):
            return Response(
                {"detail": "There is already time off on those days."}, status=status.HTTP_409_CONFLICT
            )
        u = Unavailability.objects.create(
            resource_type=INSTRUCTOR, instructor=instructor, start=data["start"], end=data["end"],
            reason=data["reason"], active=False, created_by=request.user,
        )
        outcome = {}
        if by_office or _needs_no_approval(instructor, data):
            outcome = _take_effect(u, request.user)
        return Response({**_row(u), **outcome}, status=status.HTTP_201_CREATED)


class TimeOffDetailView(APIView):
    """DELETE: an instructor takes back a request; the office can also end approved time off."""

    permission_classes = [HasRole(User.Role.INSTRUCTOR, User.Role.STAFF, User.Role.OWNER)]

    def delete(self, request, pk):
        qs = Unavailability.objects.filter(resource_type=INSTRUCTOR)
        if request.user.role == User.Role.INSTRUCTOR:
            qs = qs.filter(instructor=request.user, active=False, decided_at__isnull=True)
        u = get_object_or_404(qs, pk=pk)
        u.active = False
        u.decided_at = timezone.now()
        u.decided_by = request.user
        u.save(update_fields=["active", "decided_at", "decided_by", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class TimeOffDecideView(APIView):
    permission_classes = [IsStaffOrOwner]

    @transaction.atomic
    def post(self, request, pk):
        u = get_object_or_404(
            Unavailability.objects.select_for_update().filter(resource_type=INSTRUCTOR), pk=pk
        )
        if _state(u) != "WAITING":
            return Response({"detail": "This was already decided."}, status=status.HTTP_409_CONFLICT)
        approve = request.data.get("approve")
        if not isinstance(approve, bool):
            return Response({"detail": "Say yes or no."}, status=status.HTTP_400_BAD_REQUEST)
        outcome = {}
        if approve:
            outcome = _take_effect(u, request.user)
        else:
            u.decided_at = timezone.now()
            u.decided_by = request.user
            u.save(update_fields=["decided_at", "decided_by", "updated_at"])
        day = f"{timezone.localtime(u.start):%d %b}"
        answer = "approved. Your lessons have been moved" if approve else "not approved. Please talk to the office"
        transaction.on_commit(
            lambda: notify_users([u.instructor], f"FirstGear: Your leave from {day} is {answer}.", subject="Your leave")
        )
        return Response({**_row(u), **outcome})
