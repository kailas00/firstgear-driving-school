import hashlib
import hmac
import json

from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django_ratelimit.decorators import ratelimit
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.net import client_ip
from apps.courses.models import Course
from apps.notifications.senders import send_quietly

from .intake import intake
from .models import Activity, Enquiry, TrialWindow
from .phone import InvalidPhone, normalize_phone
from .trials import OutsideHorizon, TrialFull, available_slots, request_trial

PUBLIC_ALLOWED_TAGS = (
    Enquiry.Tag.FIRST_TIMER,
    Enquiry.Tag.NERVOUS,
    Enquiry.Tag.FEMALE_INSTRUCTOR,
    Enquiry.Tag.EARLY_MORNING,
    Enquiry.Tag.WEEKEND_ONLY,
    Enquiry.Tag.LICENCE_HOLDER,
    Enquiry.Tag.NEEDS_PICKUP,
)

SUCCESS_DETAIL = "Thanks! Our team will call you shortly."
SUCCESS_TRIAL_DETAIL = (
    "Thanks! Our team will call you shortly. "
    "Your trial request is noted; our team will confirm it."
)
RATE_LIMIT_DETAIL = "Too many requests. Please try again later."


def _map_source(raw_src: str) -> tuple[str, str]:
    src = (raw_src or "").strip()
    lowered = src.lower()
    if lowered == "google":
        return Enquiry.Source.GOOGLE, ""
    if lowered == "qr":
        return Enquiry.Source.WALK_IN, "qr"
    if lowered.startswith("ref-"):
        return Enquiry.Source.REFERRAL, src[:120]
    return Enquiry.Source.WEBSITE, src[:120]


class PublicEnquirySerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=32)
    course_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    for_whom = serializers.ChoiceField(
        choices=Enquiry.ForWhom.choices,
        required=False,
        default=Enquiry.ForWhom.SELF,
    )
    learner_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    learner_date_of_birth = serializers.DateField(required=False, allow_null=True, default=None)
    preferred_time = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    pickup_address = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    notes = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    query = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    tags = serializers.ListField(
        child=serializers.ChoiceField(choices=[(t, t) for t in PUBLIC_ALLOWED_TAGS]),
        required=False,
        default=list,
    )
    consent = serializers.BooleanField()
    consent_version = serializers.CharField(max_length=32, required=False, default="v1")
    website = serializers.CharField(required=False, allow_blank=True, default="")
    src = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    window_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    date = serializers.DateField(required=False, allow_null=True, default=None)

    def validate_phone(self, value):
        try:
            return normalize_phone(value)
        except InvalidPhone as exc:
            raise serializers.ValidationError(str(exc)) from exc

    def validate_consent(self, value):
        if value is not True:
            raise serializers.ValidationError("Consent is required to submit an enquiry.")
        return value

    def validate(self, attrs):
        if bool(attrs.get("window_id")) != bool(attrs.get("date")):
            raise serializers.ValidationError("Provide both window_id and date to request a trial.")
        return attrs


def _rate_limit_key(group, request):
    return client_ip(request)


def _enquiry_rate(group, request):
    # Demo mode is for showing the app to people from one machine, so be generous there.
    return "300/h" if settings.DEMO_MODE else "5/h"


def _phone_daily_limit() -> int:
    return 100 if settings.DEMO_MODE else 3


class PublicCoursesView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        courses = Course.objects.filter(is_active=True).order_by("price_paise", "name")
        return Response(
            [
                {
                    "id": str(c.id),
                    "code": c.code,
                    "name": c.name,
                    "vehicle_type": c.vehicle_type,
                    "price_paise": c.price_paise,
                    "pricing": c.pricing,
                }
                for c in courses
            ]
        )


class PublicTrialSlotsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        vehicle_type = (request.query_params.get("vehicle_type") or "CAR").upper()
        if vehicle_type not in (TrialWindow.VehicleType.CAR, TrialWindow.VehicleType.SCOOTER):
            return Response(
                {"detail": "vehicle_type must be CAR or SCOOTER."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(available_slots(vehicle_type))


@method_decorator(csrf_exempt, name="dispatch")
@method_decorator(
    ratelimit(key=_rate_limit_key, rate=_enquiry_rate, method="POST", block=False),
    name="dispatch",
)
class PublicEnquiryView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        if getattr(request, "limited", False):
            return Response(
                {"detail": RATE_LIMIT_DETAIL},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        # Honeypot check before any validation leaks or DB writes
        if str(request.data.get("website") or "").strip():
            has_trial = bool(request.data.get("window_id") and request.data.get("date"))
            return Response(
                {"detail": SUCCESS_TRIAL_DETAIL if has_trial else SUCCESS_DETAIL},
                status=status.HTTP_201_CREATED,
            )

        serializer = PublicEnquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        phone = data["phone"]
        today = timezone.localdate()
        phone_key = f"crm_pub_phone:{phone}:{today.isoformat()}"
        phone_count = cache.get(phone_key, 0)
        if phone_count >= _phone_daily_limit():
            return Response(
                {"detail": RATE_LIMIT_DETAIL},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        course = None
        if data["course_id"] is not None:
            course = Course.objects.filter(pk=data["course_id"], is_active=True).first()
            if course is None:
                return Response(
                    {"detail": "Selected course was not found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        source, source_detail = _map_source(data["src"])
        note_text = (data.get("notes") or data.get("query") or "").strip()
        activity_summary = (
            f"Public query: {note_text[:180]}"
            if note_text
            else "Public enquiry form submission"
        )
        wants_trial = bool(data["window_id"] and data["date"])
        response_detail = SUCCESS_TRIAL_DETAIL if wants_trial else SUCCESS_DETAIL

        try:
            with transaction.atomic():
                enquiry, created = intake(
                    phone=phone,
                    name=data["name"],
                    source=source,
                    activity_kind=Activity.Kind.NOTE,
                    summary=activity_summary,
                    for_whom=data["for_whom"],
                    learner_name=data["learner_name"],
                    learner_date_of_birth=data["learner_date_of_birth"],
                    source_detail=source_detail,
                    course_interest=course,
                    preferred_time=data["preferred_time"],
                    pickup_address=data["pickup_address"],
                    tags=data["tags"],
                    notes=note_text,
                )
                if not created and note_text and note_text not in (enquiry.notes or ""):
                    enquiry.notes = (
                        f"{enquiry.notes}\n{note_text}".strip()
                        if enquiry.notes
                        else note_text
                    )
                    enquiry.save(update_fields=["notes", "updated_at"])
                contact = enquiry.contact
                if contact.consent_at is None:
                    contact.consent_at = timezone.now()
                    contact.consent_version = data["consent_version"]
                    contact.save(update_fields=["consent_at", "consent_version", "updated_at"])
                Activity.objects.create(
                    enquiry=enquiry,
                    kind=Activity.Kind.NOTE,
                    summary=f"Consent given (version {data['consent_version']}) via public form",
                )

                if wants_trial:
                    window = get_object_or_404(TrialWindow, pk=data["window_id"])
                    request_trial(enquiry, window, data["date"], actor=None)

                transaction.on_commit(lambda: send_quietly(phone, response_detail))
        except OutsideHorizon as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except TrialFull:
            return Response(
                {"detail": "That time just filled up. Please pick another."},
                status=status.HTTP_409_CONFLICT,
            )

        cache.set(phone_key, phone_count + 1, timeout=86400)
        return Response({"detail": response_detail}, status=status.HTTP_201_CREATED)


@method_decorator(csrf_exempt, name="dispatch")
class WhatsAppInboundView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        expected = settings.CRM_WHATSAPP_WEBHOOK_SECRET or ""
        provided = request.headers.get("X-Webhook-Secret", "")
        if not expected or not hmac.compare_digest(
            provided.encode("utf-8"), expected.encode("utf-8")
        ):
            return Response(
                {"detail": "Invalid webhook secret."},
                status=status.HTTP_403_FORBIDDEN,
            )

        raw_from = request.data.get("from", "")
        body = str(request.data.get("body") or "")
        message_id = str(request.data.get("message_id") or "").strip()

        if not message_id:
            return Response(
                {"detail": "message_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Activity.objects.filter(external_id=message_id).exists():
            return Response({"detail": "Duplicate ignored."}, status=status.HTTP_200_OK)

        try:
            intake(
                phone=raw_from,
                name="",
                source=Enquiry.Source.WHATSAPP,
                actor=None,
                activity_kind=Activity.Kind.WHATSAPP_IN,
                summary=body[:500] or "Inbound WhatsApp message",
                external_id=message_id,
            )
        except InvalidPhone as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except IntegrityError:
            return Response({"detail": "Duplicate ignored."}, status=status.HTTP_200_OK)

        return Response({"detail": "Received."}, status=status.HTTP_201_CREATED)


def _verify_openwa_signature(raw_body: bytes, signature: str, secret: str) -> bool:
    if not secret or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(signature, expected)


@method_decorator(csrf_exempt, name="dispatch")
class OpenWAInboundView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        raw_body = request._request.body
        signature = request.headers.get("X-OpenWA-Signature", "")
        secret = settings.OPENWA_WEBHOOK_SECRET or ""
        if not _verify_openwa_signature(raw_body, signature, secret):
            return Response(
                {"detail": "Invalid signature."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return Response(
                {"detail": "Invalid JSON body."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(payload, dict):
            return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)

        if payload.get("event") != "message.received":
            return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)

        data = payload.get("data")
        if (
            not isinstance(data, dict)
            or data.get("fromMe")
            or data.get("isGroup")
            or data.get("kind") != "individual"
        ):
            return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)

        raw_from = str(data.get("from") or "").strip()
        if raw_from.endswith("@lid"):
            phone_candidate = str(data.get("senderPhone") or "").strip()
            if not phone_candidate:
                return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)
        elif raw_from.endswith("@c.us"):
            phone_candidate = raw_from[:-5]
        else:
            phone_candidate = raw_from

        if phone_candidate and not phone_candidate.startswith("+"):
            phone_candidate = f"+{phone_candidate}"

        idempotency_key = str(payload.get("idempotencyKey") or "").strip() or None
        if idempotency_key and Activity.objects.filter(external_id=idempotency_key).exists():
            return Response({"detail": "Duplicate ignored."}, status=status.HTTP_200_OK)

        body_text = str(data.get("body") or "")[:500] or "Inbound WhatsApp message"

        try:
            intake(
                phone=phone_candidate,
                name="",
                source=Enquiry.Source.WHATSAPP,
                actor=None,
                activity_kind=Activity.Kind.WHATSAPP_IN,
                summary=body_text,
                external_id=idempotency_key,
            )
        except InvalidPhone as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except IntegrityError:
            return Response({"detail": "Duplicate ignored."}, status=status.HTTP_200_OK)

        return Response({"detail": "Received."}, status=status.HTTP_201_CREATED)
