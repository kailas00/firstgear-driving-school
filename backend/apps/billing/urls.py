from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    InvoiceViewSet,
    PayrollReportView,
    RazorpayWebhookView,
    ReversePaymentView,
)

router = DefaultRouter(trailing_slash=False)
router.register("billing/invoices", InvoiceViewSet, basename="billing-invoice")

urlpatterns = [
    path(
        "billing/payments/<uuid:payment_id>/reverse",
        ReversePaymentView.as_view(),
        name="billing-payment-reverse",
    ),
    path(
        "billing/webhooks/razorpay",
        RazorpayWebhookView.as_view(),
        name="billing-razorpay-webhook",
    ),
    path(
        "billing/payroll",
        PayrollReportView.as_view(),
        name="billing-payroll",
    ),
    *router.urls,
]
