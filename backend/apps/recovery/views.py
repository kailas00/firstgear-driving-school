import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.permissions import HasRole, IsStaffOrOwner
from apps.fleet.models import ServiceRecord, Vehicle

from .engine import approve_plan, create_unavailability
from .maintenance import RECEIPT_MAX_BYTES, compute_countdown, detect_receipt_type
from .models import (
    MaintenanceAppointment,
    MaintenanceTask,
    RecoveryOption,
    RecoveryPlan,
    Unavailability,
)


def _serialize_plan(plan: RecoveryPlan, *, with_options: bool = False) -> dict:
    data = {
        "id": str(plan.id),
        "trigger_id": str(plan.trigger_id),
        "reason": plan.trigger.reason,
        "status": plan.status,
        "approved_at": plan.approved_at.isoformat() if plan.approved_at else None,
        "created_at": plan.created_at.isoformat(),
    }
    if with_options:
        grouped: dict[str, list[dict]] = {}
        for opt in plan.options.select_related("lesson__learner__user", "new_vehicle", "new_instructor"):
            lid = str(opt.lesson_id)
            grouped.setdefault(lid, []).append(
                {
                    "id": str(opt.id),
                    "rank": opt.rank,
                    "new_start": opt.new_start.isoformat(),
                    "new_end": opt.new_end.isoformat(),
                    "new_vehicle": opt.new_vehicle.name,
                    "new_instructor": opt.new_instructor.get_full_name() or opt.new_instructor.username,
                    "score": opt.score,
                    "reasons": opt.reasons,
                    "stale": opt.stale,
                    "chosen": opt.chosen,
                }
            )
        data["lessons"] = [
            {"lesson_id": lid, "options": opts} for lid, opts in grouped.items()
        ]
    return data


class MaintenanceListView(APIView):
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER, User.Role.MECHANIC)]

    def get(self, request):
        today = timezone.localdate()
        rows = []
        for task in MaintenanceTask.objects.select_related("vehicle").all():
            cd = compute_countdown(
                task.next_due_date,
                next_due_km=task.next_due_km,
                current_km=task.vehicle.odometer_km,
                today=today,
            )
            rows.append(
                {
                    "id": str(task.id),
                    "vehicle_id": str(task.vehicle_id),
                    "vehicle_name": task.vehicle.name,
                    "name": task.name,
                    "interval_days": task.interval_days,
                    "interval_km": task.interval_km,
                    "last_done_on": task.last_done_on.isoformat() if task.last_done_on else None,
                    "next_due_date": task.next_due_date.isoformat() if task.next_due_date else None,
                    "next_due_km": task.next_due_km,
                    "countdown": cd,
                }
            )
        return Response(rows)


class MaintenanceCompleteView(APIView):
    parser_classes = [MultiPartParser, JSONParser]
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER)]

    def post(self, request, task_id):
        task = get_object_or_404(MaintenanceTask.objects.select_related("vehicle"), pk=task_id)
        done_date_str = str(request.data.get("date") or timezone.localdate().isoformat())
        try:
            done_on = timezone.datetime.fromisoformat(done_date_str).date()
        except ValueError:
            return Response({"detail": "Invalid date."}, status=status.HTTP_400_BAD_REQUEST)
        odometer = int(request.data.get("odometer") or task.vehicle.odometer_km)
        cost_paise = int(request.data.get("cost_paise") or 0)
        remarks = str(request.data.get("remarks") or "").strip() or f"{task.name} completed"

        upload = request.FILES.get("receipt")
        if upload is not None:
            raw = upload.read()
            if len(raw) > RECEIPT_MAX_BYTES:
                return Response(
                    {"detail": "Receipt exceeds 5 MB limit."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            detected = detect_receipt_type(raw)
            if detected is None:
                return Response(
                    {"detail": "Only valid PDF, JPEG, or PNG receipts are allowed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            _, ext = detected
            receipt_dir = Path(settings.MEDIA_ROOT) / "receipts"
            receipt_dir.mkdir(parents=True, exist_ok=True)
            (receipt_dir / f"{uuid.uuid4()}{ext}").write_bytes(raw)

        with transaction.atomic():
            ServiceRecord.objects.create(
                vehicle=task.vehicle,
                serviced_on=done_on,
                odometer_km=odometer,
                description=remarks,
                cost_paise=max(cost_paise, 0),
                next_due_on=(
                    done_on + timedelta(days=task.interval_days) if task.interval_days else None
                ),
                next_due_km=(odometer + task.interval_km if task.interval_km else None),
            )
            task.last_done_on = done_on
            task.last_done_km = odometer
            task.next_due_date = (
                done_on + timedelta(days=task.interval_days) if task.interval_days else None
            )
            task.next_due_km = odometer + task.interval_km if task.interval_km else None
            task.save()
            for appt in task.appointments.filter(cancelled=False).select_related("unavailability"):
                if appt.unavailability and appt.unavailability.active:
                    appt.unavailability.active = False
                    appt.unavailability.save(update_fields=["active", "updated_at"])
        return Response({"detail": "Maintenance marked done.", "next_due_date": task.next_due_date})


class MaintenanceAppointmentCreateView(APIView):
    permission_classes = [IsStaffOrOwner]

    def post(self, request):
        task = get_object_or_404(MaintenanceTask.objects.select_related("vehicle"), pk=request.data.get("task_id"))
        start = timezone.datetime.fromisoformat(str(request.data.get("start")))
        end = timezone.datetime.fromisoformat(str(request.data.get("end")))
        if end <= start:
            return Response({"detail": "end must be after start."}, status=status.HTTP_400_BAD_REQUEST)
        unavail, plan = create_unavailability(
            resource_type=Unavailability.ResourceType.VEHICLE,
            vehicle=task.vehicle,
            start=start,
            end=end,
            reason=Unavailability.Reason.MAINTENANCE,
            source_ref=f"maintenance:{task.id}",
            created_by=request.user,
        )
        appt = MaintenanceAppointment.objects.create(
            task=task,
            vehicle=task.vehicle,
            start=start,
            end=end,
            notes=str(request.data.get("notes") or ""),
            unavailability=unavail,
        )
        return Response(
            {
                "id": str(appt.id),
                "unavailability_id": str(unavail.id),
                "plan_id": str(plan.id) if plan else None,
            },
            status=status.HTTP_201_CREATED,
        )


class InstructorUnavailabilitySerializer(serializers.Serializer):
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    reason = serializers.ChoiceField(
        choices=[Unavailability.Reason.SICK, Unavailability.Reason.LEAVE]
    )


class InstructorUnavailabilityView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR)]

    def post(self, request):
        serializer = InstructorUnavailabilitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        if d["end"] <= d["start"]:
            return Response({"detail": "end must be after start."}, status=status.HTTP_400_BAD_REQUEST)
        immediate = d["reason"] == Unavailability.Reason.SICK
        unavail, plan = create_unavailability(
            resource_type=Unavailability.ResourceType.INSTRUCTOR,
            instructor=request.user,
            start=d["start"],
            end=d["end"],
            reason=d["reason"],
            active=immediate,
            created_by=request.user,
        )
        return Response(
            {
                "id": str(unavail.id),
                "active": unavail.active,
                "plan_id": str(plan.id) if plan else None,
            },
            status=status.HTTP_201_CREATED,
        )


class RecoveryPlanListView(APIView):
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER, User.Role.MECHANIC)]

    def get(self, request):
        plans = RecoveryPlan.objects.select_related("trigger").all()
        return Response([_serialize_plan(p) for p in plans])


class RecoveryPlanDetailView(APIView):
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER, User.Role.MECHANIC)]

    def get(self, request, plan_id):
        plan = get_object_or_404(RecoveryPlan.objects.select_related("trigger"), pk=plan_id)
        return Response(_serialize_plan(plan, with_options=True))


class RecoveryPlanApproveView(APIView):
    permission_classes = [IsStaffOrOwner]

    def post(self, request, plan_id):
        plan = get_object_or_404(RecoveryPlan.objects.select_related("trigger"), pk=plan_id)
        choices = request.data.get("choices")
        if not isinstance(choices, dict):
            return Response({"detail": "choices dict is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            ok, stale_ids = approve_plan(plan, choices, request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if not ok:
            return Response(
                {"detail": "Some selected slots are no longer available.", "stale_lessons": stale_ids},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(_serialize_plan(plan))


class RecoveryPlanReportView(APIView):
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER, User.Role.MECHANIC)]

    def get(self, request, plan_id):
        plan = get_object_or_404(RecoveryPlan.objects.select_related("trigger"), pk=plan_id)
        choices = plan.choices_json or {}
        affected = len(choices) if choices else plan.options.values("lesson_id").distinct().count()
        cancelled = sum(1 for v in choices.values() if v == "cancel")
        rescheduled = sum(1 for v in choices.values() if v != "cancel")
        downtime_hours = round(
            max((plan.trigger.end - plan.trigger.start).total_seconds(), 0) / 3600.0, 2
        )
        return Response(
            {
                "plan_id": str(plan.id),
                "affected": affected,
                "rescheduled": rescheduled,
                "cancelled": cancelled,
                "credits_restored": cancelled,
                "vehicle_downtime_hours": downtime_hours,
                "recovery_rate": round(rescheduled / affected, 2) if affected else 0.0,
            }
        )
