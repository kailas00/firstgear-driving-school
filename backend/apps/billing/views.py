import hashlib
import hmac
import json
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import HttpResponse
from django.test import RequestFactory
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from apps.accounts.models import User
from apps.core.net import client_ip
from apps.core.permissions import HasRole, IsOwner, IsStaffOrOwner
from apps.learners.access import parent_can
from apps.learners.models import Enrollment, ParentLink

from . import gateway
from .models import GatewayOrder, Invoice, Payment
from .serializers import (
    CreateInvoiceSerializer,
    InvoiceDetailSerializer,
    InvoiceSerializer,
    PaymentSerializer,
    RecordPaymentSerializer,
)
from .services import (
    balance_paise,
    create_enrollment_invoice,
    due_now_paise,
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
        with transaction.atomic():
            invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
            owed = balance_paise(invoice)
            if invoice.status == Invoice.Status.VOID or serializer.validated_data["amount_paise"] > owed:
                return Response(
                    {"detail": f"This bill only needs {owed / 100:.2f} rupees. Check the amount."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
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

    def _payable(self, request, pk):
        """The bill, or the reason this person can't pay it."""
        invoice = get_object_or_404(Invoice.objects.select_related("learner__user", "enrollment__course"), pk=pk)
        if not _can_view_invoice(request.user, invoice):
            raise PermissionDenied("You do not have permission to access this invoice.")
        return invoice

    def _amount(self, request, invoice) -> int:
        """Pay the next part unless the payer chose another amount, never more than is owed."""
        balance = balance_paise(invoice)
        if invoice.status == Invoice.Status.VOID or balance <= 0:
            raise ValidationError({"detail": "Invoice is already paid."})
        try:
            amount = int(request.data.get("amount_paise") or due_now_paise(invoice))
        except (TypeError, ValueError) as exc:
            raise ValidationError({"detail": "Enter a valid amount."}) from exc
        return max(100, min(amount, balance)) if balance >= 100 else balance

    @action(detail=True, methods=["get", "post"], url_path="checkout")
    def checkout(self, request, pk=None):
        """GET: what the payment page shows. POST: open a Razorpay order for it."""
        invoice = self._payable(request, pk)
        if request.method == "GET":
            return Response(
                {
                    "provider": gateway.provider(),
                    "test_mode": gateway.is_test_mode(),
                    "invoice": InvoiceDetailSerializer(invoice).data,
                    "due_now_paise": due_now_paise(invoice),
                    "balance_paise": balance_paise(invoice),
                }
            )
        if gateway.provider() != gateway.RAZORPAY:
            return Response(
                {"detail": "Online payment not configured"}, status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        try:
            order = gateway.create_order(invoice, self._amount(request, invoice))
        except gateway.GatewayError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        user = invoice.learner.user
        return Response(
            {
                "key_id": settings.RAZORPAY_KEY_ID,
                "order_id": order.order_id,
                "amount_paise": order.amount_paise,
                "prefill": {"name": user.get_full_name(), "email": user.email, "contact": user.phone or ""},
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="checkout/verify")
    def checkout_verify(self, request, pk=None):
        invoice = self._payable(request, pk)
        try:
            result = gateway.verify_checkout(
                invoice,
                str(request.data.get("razorpay_order_id") or ""),
                str(request.data.get("razorpay_payment_id") or ""),
                str(request.data.get("razorpay_signature") or ""),
            )
        except gateway.GatewayError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"recorded": result == "recorded", "needs_refund": result == "needs_refund"})

    @action(detail=True, methods=["post"], url_path="demo-pay")
    def demo_pay(self, request, pk=None):
        """Demo only: send a correctly signed Razorpay-style event to our own webhook.

        This lets an evaluator watch the real verification path (signature check,
        duplicate protection, invoice update) without Razorpay keys or internet.
        """
        if gateway.provider() != gateway.DEMO:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        invoice = self._payable(request, pk)
        amount = self._amount(request, invoice)
        secret = settings.RAZORPAY_WEBHOOK_SECRET
        if not secret:
            return Response(
                {"detail": "Set RAZORPAY_WEBHOOK_SECRET to use the demo checkout."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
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
        if event != "payment.captured":
            return Response({"detail": "Ignored."}, status=status.HTTP_200_OK)

        payment_entity = (
            payload.get("payload", {}).get("payment", {}).get("entity", {})
        )
        gw_payment_id = str(payment_entity.get("id") or "").strip()
        if not gw_payment_id:
            return Response({"detail": "Missing payment id."}, status=status.HTTP_400_BAD_REQUEST)
        order = GatewayOrder.objects.filter(order_id=payment_entity.get("order_id") or "").first()
        notes = payment_entity.get("notes") or {}  # Razorpay sends [] when there are none
        invoice_id = order.invoice_id if order else (notes.get("invoice_id") if isinstance(notes, dict) else None)
        try:
            invoice = Invoice.objects.filter(pk=invoice_id).first() if invoice_id else None
        except (ValueError, DjangoValidationError):
            invoice = None
        if invoice is None:
            # Some other payment on the same Razorpay account. A 4xx would make Razorpay
            # retry for a day and then switch the webhook off.
            return Response({"detail": "Not one of our bills. Ignored."})
        if str(payment_entity.get("currency") or "INR").upper() != "INR":
            return Response({"detail": "Unsupported currency."}, status=status.HTTP_400_BAD_REQUEST)
        amount = int(payment_entity.get("amount") or 0)
        if amount <= 0:
            return Response({"detail": "Invalid payment amount."}, status=status.HTTP_400_BAD_REQUEST)
        result = gateway.capture(invoice, gw_payment_id, amount, ip_address=client_ip(request) or None)
        return Response({"detail": result})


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
