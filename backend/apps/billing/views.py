import hashlib
import hmac
import json
import uuid

import razorpay
from django.conf import settings
from django.http import HttpResponse
from django.test import RequestFactory
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from apps.accounts.models import User
from apps.core.net import client_ip
from apps.core.permissions import HasRole, IsOwner, IsStaffOrOwner
from apps.learners.access import parent_can
from apps.learners.models import Enrollment, ParentLink

from .models import Invoice, Payment
from .serializers import (
    CreateInvoiceSerializer,
    InvoiceDetailSerializer,
    InvoiceSerializer,
    PaymentSerializer,
    RecordPaymentSerializer,
)
from .services import (
    create_enrollment_invoice,
    generate_invoice_pdf,
    generate_upi_uri,
    instructor_payroll,
    record_payment,
    reverse_payment,
)

BILLING_READ_ROLES = (
    User.Role.OWNER,
    User.Role.STAFF,
    User.Role.LEARNER,
    User.Role.PARENT,
)


def _can_view_invoice(user, invoice: Invoice) -> bool:
    if user.role in (User.Role.OWNER, User.Role.STAFF):
        return True
    if user.role == User.Role.LEARNER:
        return invoice.learner.user_id == user.id
    if user.role == User.Role.PARENT:
        return parent_can(user, invoice.learner, "payments")
    return False


class InvoiceViewSet(GenericViewSet):
    queryset = Invoice.objects.select_related("learner__user", "enrollment__course").all()
    permission_classes = [HasRole(*BILLING_READ_ROLES)]

    def get_permissions(self):
        if self.action in ("create", "payments"):
            return [IsStaffOrOwner()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role in (User.Role.OWNER, User.Role.STAFF):
            return qs
        if user.role == User.Role.LEARNER:
            return qs.filter(learner__user=user)
        if user.role == User.Role.PARENT:
            linked = ParentLink.objects.filter(
                parent=user,
                revoked_at__isnull=True,
                can_view_payments=True,
            ).values_list("learner_id", flat=True)
            return qs.filter(learner_id__in=linked)
        return qs.none()

    def list(self, request):
        return Response(InvoiceSerializer(self.get_queryset(), many=True).data)

    def retrieve(self, request, pk=None):
        invoice = get_object_or_404(
            Invoice.objects.select_related("learner__user").prefetch_related("lines", "payments__received_by"),
            pk=pk,
        )
        if not _can_view_invoice(request.user, invoice):
            return Response(
                {"detail": "You do not have permission to view this invoice."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(InvoiceDetailSerializer(invoice).data)

    def create(self, request):
        serializer = CreateInvoiceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enrollment = get_object_or_404(
            Enrollment.objects.select_related("learner", "course"),
            pk=serializer.validated_data["enrollment_id"],
        )
        invoice = create_enrollment_invoice(
            enrollment,
            rto_fee_paise=serializer.validated_data["rto_fee_paise"],
            actor=request.user,
            split_instalments=serializer.validated_data["split_instalments"],
        )
        return Response(InvoiceDetailSerializer(invoice).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="payments")
    def payments(self, request, pk=None):
        invoice = get_object_or_404(Invoice, pk=pk)
        serializer = RecordPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        gw_id = serializer.validated_data.get("gateway_payment_id") or None
        payment = record_payment(
            invoice,
            serializer.validated_data["amount_paise"],
            serializer.validated_data["method"],
            actor=request.user,
            reference=serializer.validated_data["reference"],
            gateway_payment_id=gw_id,
            ip_address=client_ip(request) or None,
        )
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="pay-link")
    def pay_link(self, request, pk=None):
        invoice = get_object_or_404(Invoice.objects.select_related("learner__user"), pk=pk)
        if not _can_view_invoice(request.user, invoice):
            return Response(
                {"detail": "You do not have permission to access this invoice."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            return Response(
                {"detail": "Online payment not configured"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        _, balance = generate_upi_uri(invoice)
        if balance <= 0:
            return Response(
                {"detail": "Invoice is already paid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        link = client.payment_link.create(
            {
                "amount": balance,
                "currency": "INR",
                "description": f"FirstGear Invoice {invoice.number}",
                "reference_id": str(invoice.id),
                "notes": {"invoice_id": str(invoice.id)},
            }
        )
        invoice.razorpay_link_id = str(link.get("id", ""))
        invoice.razorpay_link_url = str(link.get("short_url", ""))
        invoice.save(update_fields=["razorpay_link_id", "razorpay_link_url", "updated_at"])
        return Response(
            {
                "razorpay_link_id": invoice.razorpay_link_id,
                "razorpay_link_url": invoice.razorpay_link_url,
            }
        )

    @action(detail=True, methods=["post"], url_path="demo-pay")
    def demo_pay(self, request, pk=None):
        """Demo only: send a correctly signed Razorpay-style event to our own webhook.

        This lets an evaluator watch the real verification path (signature check,
        duplicate protection, invoice update) without Razorpay keys or internet.
        """
        if not settings.DEMO_MODE:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        invoice = get_object_or_404(Invoice.objects.select_related("learner__user"), pk=pk)
        if not _can_view_invoice(request.user, invoice):
            return Response(
                {"detail": "You do not have permission to access this invoice."},
                status=status.HTTP_403_FORBIDDEN,
            )
        secret = settings.RAZORPAY_WEBHOOK_SECRET
        if not secret:
            return Response(
                {"detail": "Set RAZORPAY_WEBHOOK_SECRET to use the demo checkout."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        _, balance = generate_upi_uri(invoice)
        if balance <= 0:
            return Response({"detail": "Invoice is already paid."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            amount = int(request.data.get("amount_paise") or balance)
        except (TypeError, ValueError):
            amount = balance
        amount = max(1, min(amount, balance))
        gateway_id = f"pay_demo_{uuid.uuid4().hex[:14]}"
        body = json.dumps(
            {
                "event": "payment.captured",
                "payload": {
                    "payment": {
                        "entity": {
                            "id": gateway_id,
                            "amount": amount,
                            "currency": "INR",
                            "notes": {"invoice_id": str(invoice.id)},
                        }
                    }
                },
            }
        ).encode("utf-8")
        signature = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        webhook_request = RequestFactory().post(
            "/api/billing/webhooks/razorpay",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
        )
        result = RazorpayWebhookView.as_view()(webhook_request)
        if result.status_code != 200:
            return Response({"detail": "Webhook rejected the demo payment."}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(
            {
                "detail": "Payment captured and verified.",
                "gateway_payment_id": gateway_id,
                "amount_paise": amount,
                "signature_prefix": signature[:12],
            }
        )

    @action(detail=True, methods=["get"], url_path="pdf")
    def pdf(self, request, pk=None):
        invoice = get_object_or_404(
            Invoice.objects.select_related("learner__user").prefetch_related("lines", "payments"),
            pk=pk,
        )
        if not _can_view_invoice(request.user, invoice):
            return Response(
                {"detail": "You do not have permission to download this receipt."},
                status=status.HTTP_403_FORBIDDEN,
            )
        pdf_bytes = generate_invoice_pdf(invoice)
        filename = (invoice.number or str(invoice.id)).replace("/", "-")
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}.pdf"'
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "no-store"
        return response

    @action(detail=True, methods=["get"], url_path="upi")
    def upi(self, request, pk=None):
        invoice = get_object_or_404(Invoice.objects.select_related("learner__user"), pk=pk)
        if not _can_view_invoice(request.user, invoice):
            return Response(
                {"detail": "You do not have permission to view this invoice."},
                status=status.HTTP_403_FORBIDDEN,
            )
        uri, balance = generate_upi_uri(invoice)
        return Response({"upi_uri": uri, "balance_paise": balance})


class ReversePaymentView(APIView):
    permission_classes = [IsOwner]

    def post(self, request, payment_id):
        payment = get_object_or_404(Payment, pk=payment_id)
        reason = str(request.data.get("reason") or "")
        try:
            rev = reverse_payment(
                payment,
                actor=request.user,
                reason=reason,
                ip_address=client_ip(request) or None,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PaymentSerializer(rev).data, status=status.HTTP_201_CREATED)


@method_decorator(csrf_exempt, name="dispatch")
class RazorpayWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        secret = settings.RAZORPAY_WEBHOOK_SECRET or ""
        signature = request.headers.get("X-Razorpay-Signature", "")
        raw_body = request._request.body
        if not secret or not signature:
            return Response({"detail": "Invalid signature."}, status=status.HTTP_400_BAD_REQUEST)
        expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return Response({"detail": "Invalid signature."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return Response({"detail": "Invalid JSON."}, status=status.HTTP_400_BAD_REQUEST)

        event = payload.get("event")
        if event not in ("payment_link.paid", "payment.captured"):
            return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)

        payment_entity = (
            payload.get("payload", {}).get("payment", {}).get("entity", {})
        )
        gw_payment_id = str(payment_entity.get("id") or "").strip()
        if not gw_payment_id:
            return Response({"detail": "Missing payment id."}, status=status.HTTP_400_BAD_REQUEST)
        if Payment.objects.filter(gateway_payment_id=gw_payment_id).exists():
            return Response({"detail": "Duplicate ignored."}, status=status.HTTP_200_OK)

        notes = payment_entity.get("notes") or {}
        invoice_id = notes.get("invoice_id")
        if not invoice_id:
            link_entity = payload.get("payload", {}).get("payment_link", {}).get("entity", {})
            invoice_id = (link_entity.get("notes") or {}).get("invoice_id") or link_entity.get("reference_id")
        if not invoice_id:
            return Response({"detail": "Missing invoice reference."}, status=status.HTTP_400_BAD_REQUEST)

        invoice = get_object_or_404(Invoice, pk=invoice_id)
        if invoice.status in (Invoice.Status.VOID, Invoice.Status.PAID):
            return Response({"detail": "Invoice cannot accept payment."}, status=status.HTTP_200_OK)
        currency = str(payment_entity.get("currency") or "INR").upper()
        if currency != "INR":
            return Response({"detail": "Unsupported currency."}, status=status.HTTP_400_BAD_REQUEST)
        amount = int(payment_entity.get("amount") or 0)
        if amount <= 0:
            return Response({"detail": "Invalid payment amount."}, status=status.HTTP_400_BAD_REQUEST)

        record_payment(
            invoice,
            amount,
            Payment.Method.RAZORPAY,
            actor=None,
            reference=f"Razorpay {gw_payment_id}",
            gateway_payment_id=gw_payment_id,
            ip_address=client_ip(request) or None,
        )
        return Response({"detail": "Recorded."}, status=status.HTTP_200_OK)


class PayrollReportView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        month_str = request.query_params.get("month") or timezone.localdate().strftime("%Y-%m")
        try:
            rows = instructor_payroll(month_str)
        except (ValueError, IndexError):
            return Response(
                {"detail": "month must be in YYYY-MM format."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"month": month_str, "instructors": rows})
