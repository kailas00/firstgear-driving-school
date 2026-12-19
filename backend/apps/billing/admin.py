from django.contrib import admin

from .models import InstalmentDue, Invoice, InvoiceLine, Payment


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "number",
        "learner",
        "enrollment",
        "status",
        "subtotal_paise",
        "gst_paise",
        "total_paise",
        "issued_at",
    )
    list_filter = ("status", "issued_at")
    search_fields = (
        "number",
        "learner__user__username",
        "learner__user__phone",
    )


@admin.register(InvoiceLine)
class InvoiceLineAdmin(admin.ModelAdmin):
    list_display = (
        "invoice",
        "description",
        "kind",
        "quantity",
        "unit_price_paise",
        "gst_rate_bp",
    )
    list_filter = ("kind",)
    search_fields = ("invoice__number", "description")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "invoice",
        "amount_paise",
        "method",
        "reference",
        "gateway_payment_id",
        "received_by",
        "received_at",
    )
    list_filter = ("method", "received_at")
    search_fields = ("invoice__number", "reference", "gateway_payment_id")


@admin.register(InstalmentDue)
class InstalmentDueAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "label", "amount_paise", "due_stage", "is_paid")
    list_filter = ("due_stage", "is_paid")
    search_fields = ("enrollment__learner__user__username", "label")
