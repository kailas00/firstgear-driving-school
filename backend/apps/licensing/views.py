import hmac

from django.conf import settings
from django.db import transaction
from django.core.cache import cache
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.audit import log_audit
from apps.core.permissions import HasRole, IsStaffOrOwner
from apps.learners.models import ParentLink
from apps.notifications.senders import notify_user

from .models import LicenceRecord, TestAttempt
from .rules import (
    LicenceRuleError,
    deadline_status,
    ll_expires_on,
    test_eligible_from,
    validate_test_booking,
)

REMINDER_DAYS = (30, 14, 3)


def _serialize_attempt(attempt) -> dict | None:
    if attempt is None:
        return None
    return {
        "id": str(attempt.id),
        "test_date": attempt.test_date.isoformat(),
        "result": attempt.result,
        "remarks": attempt.remarks,
    }


def _serialize_record(record: LicenceRecord, today) -> dict:
    eligible = test_eligible_from(record)
    expires = ll_expires_on(record)
    latest = max(
        record.test_attempts.all(), key=lambda a: (a.test_date, a.created_at), default=None
    )
    return {
        "latest_attempt": _serialize_attempt(latest),
        "id": str(record.id),
        "learner_id": str(record.learner_id),
        "learner_name": record.learner.user.get_full_name() or record.learner.user.username,
        "stage": record.stage,
        "ll_number": record.ll_number,
        "ll_issued_on": record.ll_issued_on.isoformat() if record.ll_issued_on else None,
        "test_eligible_from": eligible.isoformat() if eligible else None,
        "ll_expires_on": expires.isoformat() if expires else None,
        "dl_test_date": record.dl_test_date.isoformat() if record.dl_test_date else None,
        "days_left": (expires - today).days if expires else None,
        "deadline_status": deadline_status(record, today),
    }


class LicenceDeadlinesView(APIView):
    permission_classes = [
        HasRole(User.Role.OWNER, User.Role.STAFF, User.Role.LEARNER, User.Role.PARENT)
    ]

    def get(self, request):
        today = timezone.localdate()
        qs = LicenceRecord.objects.select_related("learner__user").prefetch_related("test_attempts")
        if request.user.role == User.Role.LEARNER:
            qs = qs.filter(learner__user=request.user)
        elif request.user.role == User.Role.PARENT:
            linked = ParentLink.objects.filter(
                parent=request.user,
                revoked_at__isnull=True,
                can_view_progress=True,
            ).values_list("learner_id", flat=True)
            qs = qs.filter(learner_id__in=linked)

        grouped: dict[str, list[dict]] = {
            "WAITING": [],
            "ELIGIBLE": [],
            "EXPIRING_SOON": [],
            "EXPIRED": [],
        }
        for rec in qs:
            item = _serialize_record(rec, today)
            grouped[item["deadline_status"]].append(item)

        for key in grouped:
            grouped[key].sort(
                key=lambda x: (x["days_left"] is None, x["days_left"] or 0, x["learner_name"])
            )
        return Response(grouped)


class BookTestAttemptSerializer(serializers.Serializer):
    licence_id = serializers.UUIDField()
    test_date = serializers.DateField()
    vehicle_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    remarks = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class BookTestAttemptView(APIView):
    permission_classes = [IsStaffOrOwner]

    def post(self, request):
        serializer = BookTestAttemptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = get_object_or_404(
            LicenceRecord.objects.select_related("learner__user"),
            pk=serializer.validated_data["licence_id"],
        )
        test_date = serializer.validated_data["test_date"]
        try:
            validate_test_booking(record, test_date)
        except LicenceRuleError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        attempt = TestAttempt.objects.create(
            licence=record,
            test_date=test_date,
            vehicle_id=serializer.validated_data["vehicle_id"],
            remarks=serializer.validated_data["remarks"],
        )
        record.dl_test_date = test_date
        record.stage = LicenceRecord.Stage.TEST_BOOKED
        record.save(update_fields=["dl_test_date", "stage", "updated_at"])
        return Response(
            {
                "id": str(attempt.id),
                "licence_id": str(record.id),
                "test_date": attempt.test_date.isoformat(),
                "result": attempt.result,
            },
            status=status.HTTP_201_CREATED,
        )


class TestResultSerializer(serializers.Serializer):
    result = serializers.ChoiceField(choices=[TestAttempt.Result.PASSED, TestAttempt.Result.FAILED])
    notes = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class TestAttemptResultView(APIView):
    permission_classes = [IsStaffOrOwner]

    def post(self, request, attempt_id):
        serializer = TestResultSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            attempt = get_object_or_404(
                TestAttempt.objects.select_related("licence").select_for_update(of=("self",)),
                pk=attempt_id,
            )
            if attempt.test_date > timezone.localdate():
                return Response(
                    {"detail": "This test is in the future. Record the result on or after the test date."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if attempt.result != TestAttempt.Result.PENDING and request.user.role != User.Role.OWNER:
                return Response(
                    {"detail": "A result is already recorded. Only the owner can change it."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            previous = attempt.result
            attempt.result = serializer.validated_data["result"]
            notes = serializer.validated_data["notes"].strip()
            if notes:
                attempt.remarks = notes
            attempt.save(update_fields=["result", "remarks", "updated_at"])
            licence = attempt.licence
            licence.stage = (
                LicenceRecord.Stage.PASSED
                if attempt.result == TestAttempt.Result.PASSED
                else LicenceRecord.Stage.FAILED
            )
            licence.save(update_fields=["stage", "updated_at"])
            log_audit(
                request.user,
                "TEST_RESULT_RECORDED",
                "TestAttempt",
                str(attempt.id),
                request=request,
                metadata={"result": attempt.result, "previous": previous},
            )
            return Response(_serialize_attempt(attempt))


@method_decorator(csrf_exempt, name="dispatch")
class LicenceAlertsCronView(APIView):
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
        sent = 0
        for rec in LicenceRecord.objects.select_related("learner__user").exclude(
            ll_issued_on__isnull=True
        ):
            expires = ll_expires_on(rec)
            if expires is None:
                continue
            days_left = (expires - today).days
            if days_left not in REMINDER_DAYS:
                continue
            cache_key = f"cron_ll_alert:{rec.id}:{today.isoformat()}"
            if cache.get(cache_key):
                continue
            msg = (
                f"Hi {rec.learner.user.first_name or rec.learner.user.username}, "
                f"your FirstGear Learner's Licence expires in {days_left} days "
                f"({expires.isoformat()}). Contact us to book your test."
            )
            notify_user(rec.learner.user, msg, subject="Your learner's licence is about to expire")
            cache.set(cache_key, True, timeout=86400)
            sent += 1

        return Response({"sent": sent, "date": today.isoformat()})
