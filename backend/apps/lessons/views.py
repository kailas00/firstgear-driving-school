from datetime import date

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from apps.accounts.models import User
from apps.core.permissions import HasRole
from apps.fleet.models import Vehicle
from apps.learners.access import parent_can
from apps.learners.models import Learner, ParentLink

from .credits import InsufficientCredits
from .booking import (
    BookingError,
    SlotTaken,
    book_lesson,
    cancel_lesson,
    learner_progress,
    mark_no_show,
    start_lesson,
    submit_report,
)
from .models import Lesson
from .serializers import BookLessonSerializer, LessonSerializer, ReportInputSerializer
from .slots import find_slots

LESSON_ROLES = (
    User.Role.OWNER,
    User.Role.STAFF,
    User.Role.INSTRUCTOR,
    User.Role.LEARNER,
    User.Role.PARENT,
)


class LessonViewSet(GenericViewSet):
    queryset = Lesson.objects.select_related(
        "learner__user",
        "learner__pickup_stop",
        "enquiry__contact",
        "instructor",
        "vehicle",
        "enrollment",
        "report",
    ).all()
    permission_classes = [HasRole(*LESSON_ROLES)]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role in (User.Role.OWNER, User.Role.STAFF):
            pass
        elif user.role == User.Role.INSTRUCTOR:
            qs = qs.filter(instructor=user)
        elif user.role == User.Role.LEARNER:
            qs = qs.filter(learner__user=user)
        elif user.role == User.Role.PARENT:
            linked = ParentLink.objects.filter(
                parent=user,
                revoked_at__isnull=True,
                can_view_progress=True,
            ).values_list("learner_id", flat=True)
            qs = qs.filter(learner_id__in=linked)
        else:
            return qs.none()

        params = self.request.query_params
        if params.get("from"):
            qs = qs.filter(start__date__gte=params["from"])
        if params.get("to"):
            qs = qs.filter(start__date__lte=params["to"])
        if params.get("instructor"):
            qs = qs.filter(instructor_id=params["instructor"])
        if params.get("vehicle"):
            qs = qs.filter(vehicle_id=params["vehicle"])
        return qs.order_by("start")

    def list(self, request):
        ctx = {"request": request, "today": timezone.localdate()}
        return Response(LessonSerializer(self.get_queryset(), many=True, context=ctx).data)

    @action(detail=False, methods=["get"], url_path="slots")
    def slots(self, request):
        raw_date = request.query_params.get("date")
        raw_vtype = (request.query_params.get("vehicle_type") or "").upper()
        try:
            on_date = date.fromisoformat(raw_date) if raw_date else timezone.localdate()
        except ValueError:
            return Response(
                {"detail": "date must be YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        learner = None
        if request.user.role == User.Role.LEARNER:
            learner = Learner.objects.filter(user=request.user).first()
        elif request.query_params.get("learner_id") and request.user.role in (
            User.Role.OWNER,
            User.Role.STAFF,
        ):
            learner = get_object_or_404(Learner, pk=request.query_params["learner_id"])

        vehicle_type = raw_vtype
        if not vehicle_type and learner is not None:
            enr = (
                learner.enrollments.select_related("course")
                .filter(status="ACTIVE")
                .order_by("-start_date")
                .first()
            )
            if enr is not None:
                vehicle_type = enr.course.vehicle_type
        if vehicle_type not in (Vehicle.VehicleType.CAR, Vehicle.VehicleType.SCOOTER):
            vehicle_type = Vehicle.VehicleType.CAR
        try:
            hours = int(request.query_params.get("hours") or 1)
        except ValueError:
            hours = 1
        return Response(find_slots(on_date, vehicle_type, learner=learner, hours=hours))

    def create(self, request):
        if request.user.role not in (User.Role.OWNER, User.Role.STAFF, User.Role.LEARNER):
            return Response(
                {"detail": "You do not have permission to book lessons."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = BookLessonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if request.user.role == User.Role.LEARNER:
            if data["kind"] not in (Lesson.Kind.REGULAR, Lesson.Kind.EXTRA):
                return Response(
                    {"detail": "Only the school can book this kind of lesson."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            learner = get_object_or_404(Learner, user=request.user)
        else:
            if not data["learner_id"]:
                return Response(
                    {"detail": "learner_id is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            learner = get_object_or_404(Learner, pk=data["learner_id"])

        instructor = (
            get_object_or_404(User, pk=data["instructor_id"], role=User.Role.INSTRUCTOR)
            if data["instructor_id"]
            else None
        )
        vehicle = (
            get_object_or_404(Vehicle, pk=data["vehicle_id"])
            if data["vehicle_id"]
            else None
        )
        local_start = timezone.localtime(data["start"])
        if local_start.minute or local_start.second:
            return Response(
                {"detail": "Pick a start time on the hour, like 9:00."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            lesson = book_lesson(
                learner,
                data["start"],
                data["vehicle_type"],
                actor=request.user,
                instructor=instructor,
                vehicle=vehicle,
                kind=data["kind"],
                pickup_required=data["pickup_required"],
                pickup_address=data["pickup_address"],
                hours=data["hours"],
            )
        except SlotTaken as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except (BookingError, InsufficientCredits) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        ctx = {"request": request, "today": timezone.localdate()}
        return Response(LessonSerializer(lesson, context=ctx).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request, pk=None):
        if request.user.role not in (User.Role.OWNER, User.Role.STAFF, User.Role.LEARNER):
            return Response(
                {"detail": "You do not have permission to cancel lessons."},
                status=status.HTTP_403_FORBIDDEN,
            )
        lesson = get_object_or_404(self.get_queryset(), pk=pk)
        try:
            cancel_lesson(lesson, actor=request.user)
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        ctx = {"request": request, "today": timezone.localdate()}
        return Response(LessonSerializer(lesson, context=ctx).data)

    @action(detail=True, methods=["post"], url_path="start")
    def start(self, request, pk=None):
        lesson = get_object_or_404(Lesson, pk=pk)
        try:
            start_lesson(lesson, actor=request.user)
        except PermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        ctx = {"request": request, "today": timezone.localdate()}
        return Response(LessonSerializer(lesson, context=ctx).data)

    @action(detail=True, methods=["post"], url_path="no-show")
    def no_show(self, request, pk=None):
        lesson = get_object_or_404(Lesson, pk=pk)
        try:
            mark_no_show(lesson, actor=request.user)
        except PermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        ctx = {"request": request, "today": timezone.localdate()}
        return Response(LessonSerializer(lesson, context=ctx).data)

    @action(detail=True, methods=["post"], url_path="report")
    def report(self, request, pk=None):
        lesson = get_object_or_404(Lesson, pk=pk)
        serializer = ReportInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            rep = submit_report(
                lesson,
                written_by=request.user,
                notes=serializer.validated_data["notes"],
                ratings=serializer.validated_data["ratings"],
            )
        except PermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {"id": str(rep.id), "lesson_id": str(lesson.id), "status": lesson.status},
            status=status.HTTP_201_CREATED,
        )


class LearnerProgressView(APIView):
    permission_classes = [
        HasRole(User.Role.OWNER, User.Role.STAFF, User.Role.LEARNER, User.Role.PARENT)
    ]

    def get(self, request, learner_id):
        learner = get_object_or_404(Learner.objects.select_related("user"), pk=learner_id)
        if request.user.role == User.Role.LEARNER and learner.user_id != request.user.id:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        if request.user.role == User.Role.PARENT and not parent_can(
            request.user, learner, "progress"
        ):
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        return Response(learner_progress(learner))


class MyProgressView(APIView):
    permission_classes = [HasRole(User.Role.LEARNER)]

    def get(self, request):
        learner = get_object_or_404(Learner.objects.select_related("user"), user=request.user)
        return Response(learner_progress(learner))
