import hmac
import uuid
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.audit import log_audit
from apps.core.permissions import HasRole, ReadRolesWriteRoles
from apps.lessons.models import Lesson
from apps.lessons.timetable import lock_timetable

from .models import Breakdown, FuelLog, MechanicContact, TrafficFine, Vehicle, VehicleDocument
from .serializers import BreakdownSerializer, FuelLogSerializer, TrafficFineSerializer, VehicleSerializer
from .services import detect_breakdown_media, fleet_alerts, trace_fine_driver


def parse_date_or_none(value):
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.prefetch_related("documents")
    serializer_class = VehicleSerializer
    permission_classes = [
        ReadRolesWriteRoles(
            read_roles=[
                User.Role.STAFF,
                User.Role.OWNER,
                User.Role.MECHANIC,
                User.Role.INSTRUCTOR,
            ],
            write_roles=[User.Role.STAFF, User.Role.OWNER],
        )
    ]

    @action(detail=True, methods=["post"])
    def papers(self, request, pk=None):
        """Set when a paper runs out. A renewed paper replaces the old one."""
        vehicle = self.get_object()
        doc_type = request.data.get("doc_type")
        valid_until = parse_date_or_none(request.data.get("valid_until"))
        if doc_type not in VehicleDocument.DocType.values or valid_until is None:
            return Response({"detail": "Choose the paper and its last day."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            old = vehicle.documents.filter(doc_type=doc_type).order_by("-valid_until").first()
            number = str(request.data.get("number") or (old.number if old else ""))[:64]
            vehicle.documents.filter(doc_type=doc_type).delete()
            VehicleDocument.objects.create(
                vehicle=vehicle, doc_type=doc_type, number=number, valid_until=valid_until
            )
        return Response({"detail": "Saved."})


class BreakdownViewSet(viewsets.GenericViewSet):
    queryset = Breakdown.objects.select_related("vehicle", "reported_by").all()
    serializer_class = BreakdownSerializer
    parser_classes = [MultiPartParser, JSONParser]
    permission_classes = [
        HasRole(User.Role.INSTRUCTOR, User.Role.MECHANIC, User.Role.STAFF, User.Role.OWNER)
    ]

    def get_permissions(self):
        if self.action == "resolve":
            return [HasRole(User.Role.MECHANIC, User.Role.STAFF, User.Role.OWNER)()]
        return super().get_permissions()

    def list(self, request):
        return Response(BreakdownSerializer(self.get_queryset(), many=True).data)

    def create(self, request):
        vehicle_id = request.data.get("vehicle") or request.data.get("vehicle_id")
        description = str(request.data.get("description") or "").strip()
        if not vehicle_id or not description:
            return Response(
                {"detail": "vehicle and description are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        vehicle = get_object_or_404(Vehicle, pk=vehicle_id)
        if request.user.role == User.Role.INSTRUCTOR:
            # A report takes the car off the road and moves other people's lessons,
            # so instructors can only report a car they're teaching in now or soon.
            from datetime import timedelta

            near = timezone.now()
            if not Lesson.objects.filter(
                vehicle=vehicle,
                instructor=request.user,
                status=Lesson.Status.SCHEDULED,
                end__gte=near - timedelta(hours=12),
                start__lte=near + timedelta(hours=48),
            ).exists():
                return Response(
                    {"detail": "You can only report a car you're teaching in today or tomorrow. Ask staff to report this one."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        photo_path = ""
        media_type = ""
        upload = request.FILES.get("file") or request.FILES.get("photo")
        if upload is not None:
            raw = upload.read()
            detected = detect_breakdown_media(raw)
            if detected is None:
                return Response(
                    {"detail": "Only valid JPEG, PNG, or MP4 files are allowed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            media_type, ext, max_bytes = detected
            if len(raw) > max_bytes:
                limit_mb = max_bytes // (1024 * 1024)
                return Response(
                    {"detail": f"File exceeds the {limit_mb} MB limit."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            media_dir = Path(settings.MEDIA_ROOT) / "breakdowns"
            media_dir.mkdir(parents=True, exist_ok=True)
            file_name = f"{uuid.uuid4()}{ext}"
            (media_dir / file_name).write_bytes(raw)
            photo_path = f"breakdowns/{file_name}"

        now = timezone.now()
        with transaction.atomic():
            lock_timetable()
            breakdown = Breakdown.objects.create(
                vehicle=vehicle,
                reported_by=request.user,
                description=description,
                photo_path=photo_path,
                media_type=media_type,
                status=Breakdown.Status.OPEN,
            )
            vehicle.status = Vehicle.Status.BROKEN_DOWN
            vehicle.save(update_fields=["status", "updated_at"])
            from datetime import timedelta

            from apps.recovery.engine import FAR_FUTURE_DAYS, create_unavailability
            from apps.recovery.models import Unavailability

            _, plan = create_unavailability(
                resource_type=Unavailability.ResourceType.VEHICLE,
                vehicle=vehicle,
                start=now,
                end=now + timedelta(days=FAR_FUTURE_DAYS),
                reason=Unavailability.Reason.BREAKDOWN,
                source_ref=f"breakdown:{breakdown.id}",
                created_by=request.user,
            )

            # Smart rescheduling: stop the lesson running now, move the rest by itself.
            from apps.recovery.smart import auto_apply, stop_current_lesson

            stopped = stop_current_lesson(vehicle, request.user, now)
            outcome = auto_apply(plan, request.user)
            affected_payload = [
                {
                    "lesson_id": str(lesson.id),
                    "start": lesson.start.isoformat(),
                    "learner_name": (
                        lesson.learner.user.get_full_name() or lesson.learner.user.username
                        if lesson.learner is not None
                        else ""
                    ),
                    "result": result,
                }
                for result, group in (
                    ("stopped", stopped),
                    ("moved", outcome["moved"]),
                    ("needs_new_time", outcome["needs_new_time"]),
                )
                for lesson in group
            ]

        data = BreakdownSerializer(breakdown).data
        data["affected_lessons"] = affected_payload
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="resolve")
    def resolve(self, request, pk=None):
        breakdown = get_object_or_404(Breakdown.objects.select_related("vehicle"), pk=pk)
        with transaction.atomic():
            breakdown.status = Breakdown.Status.RESOLVED
            breakdown.resolved_at = timezone.now()
            breakdown.save(update_fields=["status", "resolved_at", "updated_at"])
            still_broken = breakdown.vehicle.breakdowns.exclude(status=Breakdown.Status.RESOLVED).exists()
            if not still_broken:
                breakdown.vehicle.status = Vehicle.Status.AVAILABLE
                breakdown.vehicle.save(update_fields=["status", "updated_at"])
            # Put the car back in the booking pool: end its "off the road" block.
            from apps.recovery.models import Unavailability

            Unavailability.objects.filter(source_ref=f"breakdown:{breakdown.id}", active=True).update(
                active=False, end=timezone.now()
            )
        return Response(BreakdownSerializer(breakdown).data)


class TrafficFineViewSet(viewsets.GenericViewSet):
    queryset = TrafficFine.objects.select_related("vehicle", "driver", "learner__user").all()
    serializer_class = TrafficFineSerializer
    permission_classes = [
        ReadRolesWriteRoles(
            read_roles=[User.Role.STAFF, User.Role.OWNER, User.Role.MECHANIC],
            write_roles=[User.Role.STAFF, User.Role.OWNER],
        )
    ]

    def list(self, request):
        return Response(TrafficFineSerializer(self.get_queryset(), many=True).data)

    def create(self, request):
        serializer = TrafficFineSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vehicle = serializer.validated_data["vehicle"]
        occurred_at = serializer.validated_data["occurred_at"]
        driver, learner, _ = trace_fine_driver(vehicle, occurred_at)
        fine = serializer.save(driver=driver, learner=learner)
        return Response(TrafficFineSerializer(fine).data, status=status.HTTP_201_CREATED)


class FleetAlertsView(APIView):
    permission_classes = [HasRole(User.Role.STAFF, User.Role.OWNER, User.Role.MECHANIC)]

    def get(self, request):
        return Response(fleet_alerts())


@method_decorator(csrf_exempt, name="dispatch")
class FleetAlertsCronView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        expected = settings.CRON_SECRET or ""
        provided = request.headers.get("X-Cron-Secret", "")
        if not expected or not hmac.compare_digest(provided, expected):
            return Response(
                {"detail": "Invalid cron secret."},
                status=status.HTTP_403_FORBIDDEN,
            )
        today = timezone.localdate()
        cache_key = f"cron_fleet_alert:{today.isoformat()}"
        if cache.get(cache_key):
            return Response({"alerts_count": 0, "skipped": True})
        alerts = fleet_alerts(today)
        try:
            from apps.recovery.maintenance import maintenance_alerts

            maintenance_alerts(today)
        except Exception:
            pass
        cache.set(cache_key, True, timeout=86400)
        return Response({"alerts_count": len(alerts), "alerts": alerts})


class MechanicContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = MechanicContact
        fields = ["id", "name", "phone", "specialty", "workshop", "is_active"]


class MechanicContactViewSet(viewsets.ModelViewSet):
    """Mechanic phonebook: staff/owner manage contacts; instructors can read and call during breakdowns."""

    queryset = MechanicContact.objects.filter(is_active=True)
    serializer_class = MechanicContactSerializer
    permission_classes = [
        ReadRolesWriteRoles(
            read_roles=[User.Role.OWNER, User.Role.STAFF, User.Role.INSTRUCTOR],
            write_roles=[User.Role.OWNER, User.Role.STAFF],
        )
    ]

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])


class FuelLogViewSet(viewsets.GenericViewSet):
    """Record real fuel fills. Owner/staff see all; instructors only their own entries."""

    queryset = FuelLog.objects.select_related("vehicle", "filled_by")
    serializer_class = FuelLogSerializer
    permission_classes = [HasRole(User.Role.OWNER, User.Role.STAFF, User.Role.INSTRUCTOR)]

    def get_permissions(self):
        if self.action == "destroy":
            return [HasRole(User.Role.OWNER)()]
        return super().get_permissions()

    def list(self, request):
        qs = self.get_queryset()
        if request.user.role == User.Role.INSTRUCTOR:
            qs = qs.filter(filled_by=request.user)
        vehicle = request.query_params.get("vehicle")
        if vehicle:
            try:
                qs = qs.filter(vehicle_id=uuid.UUID(vehicle))
            except ValueError:
                return Response({"detail": "Invalid vehicle."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(FuelLogSerializer(qs[:50], many=True).data)

    def create(self, request):
        serializer = FuelLogSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vehicle = serializer.validated_data["vehicle"]
        if request.user.role == User.Role.INSTRUCTOR:
            from datetime import timedelta

            now = timezone.now()
            if not Lesson.objects.filter(
                vehicle=vehicle,
                instructor=request.user,
                start__gte=now - timedelta(days=7),
                start__lte=now + timedelta(days=2),
            ).exists():
                return Response(
                    {"detail": "You can only add fuel for a car you taught in the last 7 days or teach soon. Ask staff to add this one."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        log = serializer.save(filled_by=request.user)
        log_audit(
            request.user,
            "FUEL_LOG_CREATED",
            "FuelLog",
            str(log.id),
            request=request,
            metadata={"vehicle": str(vehicle.id), "litres": str(log.litres), "cost_paise": log.cost_paise},
        )
        return Response(FuelLogSerializer(log).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, pk=None):
        log = get_object_or_404(FuelLog, pk=pk)
        log_audit(
            request.user,
            "FUEL_LOG_DELETED",
            "FuelLog",
            str(log.id),
            request=request,
            metadata={"vehicle": str(log.vehicle_id), "litres": str(log.litres), "cost_paise": log.cost_paise},
        )
        log.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
