import csv

from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.models import AuditLog
from apps.core.permissions import HasRole, IsOwner, IsStaffOrOwner, ReadRolesWriteRoles
from apps.fleet.models import Vehicle
from apps.lessons.models import Lesson

from .assignment import assign, is_on_duty, set_duty
from .conversion import ConversionError, convert
from .intake import intake
from .models import Activity, Contact, Enquiry, FollowUp, StaffDuty, TrialRequest, TrialWindow
from .pipeline import TransitionError, change_status, log_activity
from .reports import crm_summary, export_queryset
from .serializers import (
    ActivitySerializer,
    BookTrialSerializer,
    ContactDetailSerializer,
    ContactSerializer,
    EnquiryCreateSerializer,
    EnquiryDetailSerializer,
    EnquirySerializer,
    FollowUpSerializer,
    LogActivitySerializer,
    ReassignSerializer,
    StatusChangeSerializer,
    TrialConfirmSerializer,
    TrialDeclineSerializer,
    TrialRequestCreateSerializer,
    TrialRequestSerializer,
    TrialVerdictSerializer,
    TrialWindowSerializer,
)
from .trials import (
    InvalidAssignment,
    SlotTaken,
    OutsideHorizon,
    TrialFull,
    book_by_staff,
    confirm,
    decline,
    mark_done,
    request_trial,
)
from .workhours import is_overdue


class EnquiryViewSet(viewsets.ModelViewSet):
    queryset = Enquiry.objects.select_related(
        "contact",
        "course_interest",
        "assigned_to",
    ).all()
    serializer_class = EnquirySerializer
    permission_classes = [IsStaffOrOwner]

    def get_permissions(self):
        if self.action == "destroy":
            return [IsOwner()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "retrieve":
            return EnquiryDetailSerializer
        if self.action == "create":
            return EnquiryCreateSerializer
        return EnquirySerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["now"] = timezone.now()
        return context

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == "retrieve":
            qs = qs.prefetch_related(
                "activities__actor",
                "followups__assigned_to",
                "trial_requests__window",
                "trial_requests__confirmed_by",
            )
        if self.action != "list":
            return qs

        tab = self.request.query_params.get("tab", "all")
        if tab == "waiting":
            return qs.filter(status=Enquiry.Status.NEW)
        if tab == "mine":
            return qs.filter(assigned_to=self.request.user)
        if tab == "overdue":
            now = timezone.now()
            overdue_ids = [
                e.pk for e in qs.filter(status=Enquiry.Status.NEW) if is_overdue(e, now)
            ]
            return qs.filter(pk__in=overdue_ids)
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)

        name = data.pop("name")
        phone = data.pop("phone")
        source = data.pop("source")

        activity_kind = Activity.Kind.NOTE
        if source == Enquiry.Source.CALL:
            activity_kind = Activity.Kind.CALL_IN
        elif source == Enquiry.Source.MISSED_CALL:
            activity_kind = Activity.Kind.MISSED_CALL
        elif source == Enquiry.Source.WHATSAPP:
            activity_kind = Activity.Kind.WHATSAPP_IN
        elif source == Enquiry.Source.WALK_IN:
            activity_kind = Activity.Kind.VISIT

        enquiry, _ = intake(
            phone=phone,
            name=name,
            source=source,
            actor=request.user,
            activity_kind=activity_kind,
            summary=f"Logged via {source}",
            **data,
        )
        out = EnquirySerializer(enquiry, context=self.get_serializer_context())
        return Response(out.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="activities")
    def activities(self, request, pk=None):
        enquiry = self.get_object()
        serializer = LogActivitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity = log_activity(
            enquiry,
            serializer.validated_data["kind"],
            serializer.validated_data["summary"],
            actor=request.user,
        )
        return Response(ActivitySerializer(activity).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="claim")
    def claim(self, request, pk=None):
        enquiry = self.get_object()
        now = timezone.now()
        if enquiry.assigned_to_id is not None and not is_overdue(enquiry, now):
            return Response(
                {"detail": "This enquiry is already assigned and not overdue."},
                status=status.HTTP_409_CONFLICT,
            )
        assign(enquiry, request.user, actor=request.user, now=now)
        return Response(EnquirySerializer(enquiry, context={"now": now}).data)

    @action(
        detail=True,
        methods=["post"],
        url_path="reassign",
        permission_classes=[IsOwner],
    )
    def reassign(self, request, pk=None):
        enquiry = self.get_object()
        serializer = ReassignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target = get_object_or_404(
            User,
            pk=serializer.validated_data["user_id"],
            role__in=[User.Role.STAFF, User.Role.OWNER],
        )
        assign(enquiry, target, actor=request.user)
        return Response(
            EnquirySerializer(enquiry, context=self.get_serializer_context()).data
        )

    @action(detail=True, methods=["post"], url_path="trial-request")
    def trial_request(self, request, pk=None):
        enquiry = self.get_object()
        serializer = TrialRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        window = get_object_or_404(TrialWindow, pk=serializer.validated_data["window_id"])
        try:
            req = request_trial(
                enquiry,
                window,
                serializer.validated_data["date"],
                actor=request.user,
            )
        except OutsideHorizon as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except TrialFull as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(TrialRequestSerializer(req).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="book-trial")
    def book_trial(self, request, pk=None):
        enquiry = self.get_object()
        serializer = BookTrialSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        window = get_object_or_404(TrialWindow, pk=serializer.validated_data["window_id"])
        instructor = get_object_or_404(User, pk=serializer.validated_data["instructor_id"])
        vehicle = get_object_or_404(Vehicle, pk=serializer.validated_data["vehicle_id"])
        try:
            lesson = book_by_staff(
                enquiry,
                window,
                serializer.validated_data["date"],
                instructor=instructor,
                vehicle=vehicle,
                actor=request.user,
            )
        except (OutsideHorizon, InvalidAssignment) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except TrialFull as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(
            {"lesson_id": str(lesson.id), "start": lesson.start.isoformat(), "end": lesson.end.isoformat()},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="convert")
    def convert_enquiry(self, request, pk=None):
        enquiry = self.get_object()
        try:
            learner = convert(enquiry, actor=request.user)
        except ConversionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"learner_id": str(learner.id)})

    @action(detail=True, methods=["post"], url_path="status")
    def set_status(self, request, pk=None):
        enquiry = self.get_object()
        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            change_status(
                enquiry,
                serializer.validated_data["status"],
                actor=request.user,
                lost_reason=serializer.validated_data["lost_reason"],
                lost_note=serializer.validated_data["lost_note"],
            )
        except TransitionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            EnquirySerializer(enquiry, context=self.get_serializer_context()).data
        )

    @action(detail=True, methods=["post"], url_path="trial-request")
    def trial_request(self, request, pk=None):
        enquiry = self.get_object()
        serializer = TrialRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        window = get_object_or_404(TrialWindow, pk=serializer.validated_data["window_id"])
        try:
            req = request_trial(
                enquiry,
                window,
                serializer.validated_data["date"],
                actor=request.user,
            )
        except OutsideHorizon as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except TrialFull as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(TrialRequestSerializer(req).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="book-trial")
    def book_trial(self, request, pk=None):
        enquiry = self.get_object()
        serializer = BookTrialSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        window = get_object_or_404(TrialWindow, pk=serializer.validated_data["window_id"])
        instructor = get_object_or_404(User, pk=serializer.validated_data["instructor_id"])
        vehicle = get_object_or_404(Vehicle, pk=serializer.validated_data["vehicle_id"])
        try:
            lesson = book_by_staff(
                enquiry,
                window,
                serializer.validated_data["date"],
                instructor=instructor,
                vehicle=vehicle,
                actor=request.user,
            )
        except (OutsideHorizon, InvalidAssignment) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except TrialFull as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(
            {"lesson_id": str(lesson.id), "start": lesson.start.isoformat(), "end": lesson.end.isoformat()},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="convert")
    def convert_enquiry(self, request, pk=None):
        enquiry = self.get_object()
        try:
            learner = convert(enquiry, actor=request.user)
        except ConversionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"learner_id": str(learner.id)})


class ContactViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Contact.objects.all()
    permission_classes = [IsStaffOrOwner]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ContactDetailSerializer
        return ContactSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        q = (self.request.query_params.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q))
        if self.action == "retrieve":
            qs = qs.prefetch_related("enquiries__course_interest", "enquiries__assigned_to")
        return qs


class FollowUpViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = FollowUp.objects.select_related("enquiry__contact", "assigned_to").all()
    serializer_class = FollowUpSerializer
    permission_classes = [IsStaffOrOwner]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get("mine") == "1":
            qs = qs.filter(assigned_to=self.request.user)
        if self.request.query_params.get("due") == "1":
            qs = qs.filter(done_at__isnull=True, due_at__lte=timezone.now())
        return qs

    def perform_create(self, serializer):
        assigned_to = serializer.validated_data.get("assigned_to") or self.request.user
        serializer.save(assigned_to=assigned_to, created_by=self.request.user)

    @action(detail=True, methods=["post"], url_path="done")
    def mark_done(self, request, pk=None):
        followup = self.get_object()
        if followup.done_at is None:
            followup.done_at = timezone.now()
            followup.save(update_fields=["done_at", "updated_at"])
        return Response(FollowUpSerializer(followup).data)


class DutyView(APIView):
    permission_classes = [IsStaffOrOwner]

    def get(self, request):
        today = timezone.localdate()
        payload = {
            "user_id": str(request.user.id),
            "name": request.user.get_full_name() or request.user.username,
            "on_duty": is_on_duty(request.user, today=today),
            "on_duty_date": str(today),
        }
        if request.user.role == User.Role.OWNER:
            staff_users = User.objects.filter(
                role__in=[User.Role.STAFF, User.Role.OWNER],
                is_active=True,
            ).order_by("username")
            duties = {
                d.user_id: d.on_duty_date
                for d in StaffDuty.objects.filter(user__in=staff_users)
            }
            payload["staff"] = [
                {
                    "user_id": str(u.id),
                    "name": u.get_full_name() or u.username,
                    "role": u.role,
                    "on_duty": duties.get(u.id) == today,
                }
                for u in staff_users
            ]
        return Response(payload)

    def post(self, request):
        on = bool(request.data.get("on"))
        user_id = request.data.get("user_id")
        target = request.user
        if user_id and str(user_id) != str(request.user.id):
            if request.user.role != User.Role.OWNER:
                return Response(
                    {"detail": "Only the owner can change another staff member's duty."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            target = get_object_or_404(
                User,
                pk=user_id,
                role__in=[User.Role.STAFF, User.Role.OWNER],
            )
        today = timezone.localdate()
        duty = set_duty(target, on, today=today)
        return Response(
            {
                "user_id": str(target.id),
                "name": target.get_full_name() or target.username,
                "on_duty": duty.on_duty_date == today,
                "on_duty_date": str(today),
            }
        )


class TrialWindowViewSet(viewsets.ModelViewSet):
    queryset = TrialWindow.objects.all()
    serializer_class = TrialWindowSerializer
    permission_classes = [
        ReadRolesWriteRoles(
            read_roles=[User.Role.STAFF, User.Role.OWNER],
            write_roles=[User.Role.OWNER],
        )
    ]


class TrialRequestViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = TrialRequest.objects.select_related(
        "enquiry__contact",
        "window",
        "confirmed_by",
    ).all()
    serializer_class = TrialRequestSerializer
    permission_classes = [IsStaffOrOwner]

    def get_queryset(self):
        qs = super().get_queryset()
        req_status = self.request.query_params.get("status")
        if req_status:
            qs = qs.filter(status=req_status)
        return qs

    @action(detail=True, methods=["post"], url_path="decline")
    def decline_request(self, request, pk=None):
        trial_req = self.get_object()
        serializer = TrialDeclineSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decline(
            trial_req,
            actor=request.user,
            reason=serializer.validated_data["reason"],
        )
        return Response(TrialRequestSerializer(trial_req).data)

    @action(detail=True, methods=["post"], url_path="confirm")
    def confirm_request(self, request, pk=None):
        trial_req = self.get_object()
        serializer = TrialConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instructor = get_object_or_404(User, pk=serializer.validated_data["instructor_id"])
        vehicle = get_object_or_404(Vehicle, pk=serializer.validated_data["vehicle_id"])
        try:
            lesson = confirm(
                trial_req,
                instructor=instructor,
                vehicle=vehicle,
                actor=request.user,
            )
        except SlotTaken as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except InvalidAssignment as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "trial_request": TrialRequestSerializer(trial_req).data,
                "lesson_id": str(lesson.id),
            }
        )


def _serialize_my_trial(lesson: Lesson, today) -> dict:
    lesson_date = timezone.localtime(lesson.start).date()
    show_phone = lesson_date == today
    if lesson.enquiry is not None:
        learner_name = lesson.enquiry.learner_name or lesson.enquiry.contact.name
        phone = lesson.enquiry.contact.phone if show_phone else None
        notes = lesson.enquiry.notes
        tags = list(lesson.enquiry.tags or [])
    else:
        learner_name = lesson.learner.user.get_full_name() or lesson.learner.user.username
        phone = lesson.learner.user.phone if show_phone else None
        notes = ""
        tags = ["FEMALE_INSTRUCTOR"] if lesson.learner.prefers_female_instructor else []
    return {
        "lesson_id": str(lesson.id),
        "start": lesson.start.isoformat(),
        "end": lesson.end.isoformat(),
        "status": lesson.status,
        "learner_name": learner_name,
        "pickup_address": lesson.pickup_address,
        "notes": notes,
        "tags": tags,
        "phone": phone,
    }


class MyTrialsView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR, User.Role.STAFF, User.Role.OWNER)]

    def get(self, request):
        today = timezone.localdate()
        qs = Lesson.objects.filter(kind=Lesson.Kind.TRIAL).select_related(
            "enquiry__contact",
            "learner__user",
        ).order_by("start")
        if request.user.role == User.Role.INSTRUCTOR:
            qs = qs.filter(instructor=request.user)
        return Response([_serialize_my_trial(lesson, today) for lesson in qs])


class MyTrialDoneView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR, User.Role.STAFF, User.Role.OWNER)]

    def post(self, request, lesson_id):
        lesson = get_object_or_404(
            Lesson.objects.select_related("enquiry__contact"),
            pk=lesson_id,
            kind=Lesson.Kind.TRIAL,
        )
        if (
            request.user.role == User.Role.INSTRUCTOR
            and lesson.instructor_id != request.user.id
        ):
            return Response(
                {"detail": "You can only mark your own trial lessons done."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = TrialVerdictSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            mark_done(
                lesson,
                verdict=serializer.validated_data["verdict"],
                note=serializer.validated_data["note"],
                actor=request.user,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_serialize_my_trial(lesson, timezone.localdate()))


def _parse_report_dates(request):
    from datetime import date as date_cls, timedelta

    today = timezone.localdate()
    default_start = today - timedelta(days=29)
    raw_start = request.query_params.get("start")
    raw_end = request.query_params.get("end")
    try:
        start = date_cls.fromisoformat(raw_start) if raw_start else default_start
        end = date_cls.fromisoformat(raw_end) if raw_end else today
    except ValueError:
        return None, None
    return start, end


from apps.core.csv import safe_csv_cell


def _safe_csv_cell(value: str) -> str:
    return safe_csv_cell(value)


class CrmSummaryReportView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        start, end = _parse_report_dates(request)
        if start is None or end is None:
            return Response(
                {"detail": "start and end must be valid YYYY-MM-DD dates."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(crm_summary(start, end))


class CrmExportCsvView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        start, end = _parse_report_dates(request)
        if start is None or end is None:
            return Response(
                {"detail": "start and end must be valid YYYY-MM-DD dates."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        enquiries = list(export_queryset(start, end))

        AuditLog.objects.create(
            actor=request.user,
            action="CRM_EXPORT",
            target_type="Enquiry",
            target_id="",
            ip_address=request.META.get("REMOTE_ADDR"),
            metadata={
                "start": start.isoformat(),
                "end": end.isoformat(),
                "count": len(enquiries),
            },
        )

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="enquiries-{start.isoformat()}-{end.isoformat()}.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(
            ["created_at", "name", "phone", "source", "status", "assigned_to", "lost_reason"]
        )
        for e in enquiries:
            assigned_name = (
                (e.assigned_to.get_full_name() or e.assigned_to.username)
                if e.assigned_to is not None
                else ""
            )
            writer.writerow(
                [
                    e.created_at.isoformat(),
                    _safe_csv_cell(e.contact.name),
                    e.contact.phone,
                    e.source,
                    e.status,
                    _safe_csv_cell(assigned_name),
                    e.lost_reason,
                ]
            )
        return response
