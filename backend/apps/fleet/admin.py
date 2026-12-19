from django.contrib import admin

from .models import (
    Breakdown,
    FuelLog,
    ServiceRecord,
    TrafficFine,
    Vehicle,
    VehicleDocument,
)


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "registration_number",
        "vehicle_type",
        "make_model",
        "is_dual_control",
        "status",
        "odometer_km",
    )
    list_filter = ("vehicle_type", "status", "is_dual_control")
    search_fields = ("name", "registration_number", "make_model")


@admin.register(VehicleDocument)
class VehicleDocumentAdmin(admin.ModelAdmin):
    list_display = ("vehicle", "doc_type", "number", "valid_until")
    list_filter = ("doc_type", "valid_until")
    search_fields = ("vehicle__name", "vehicle__registration_number", "number")


@admin.register(ServiceRecord)
class ServiceRecordAdmin(admin.ModelAdmin):
    list_display = (
        "vehicle",
        "serviced_on",
        "odometer_km",
        "cost_paise",
        "next_due_on",
        "next_due_km",
    )
    list_filter = ("serviced_on",)
    search_fields = ("vehicle__name", "vehicle__registration_number", "description")


@admin.register(FuelLog)
class FuelLogAdmin(admin.ModelAdmin):
    list_display = ("vehicle", "filled_on", "litres", "cost_paise", "filled_by")
    list_filter = ("filled_on",)
    search_fields = ("vehicle__name", "vehicle__registration_number", "filled_by__username")


@admin.register(Breakdown)
class BreakdownAdmin(admin.ModelAdmin):
    list_display = (
        "vehicle",
        "reported_by",
        "reported_at",
        "status",
        "assigned_mechanic",
    )
    list_filter = ("status", "reported_at")
    search_fields = (
        "vehicle__name",
        "vehicle__registration_number",
        "description",
        "reported_by__username",
    )


@admin.register(TrafficFine)
class TrafficFineAdmin(admin.ModelAdmin):
    list_display = ("challan_number", "vehicle", "occurred_at", "amount_paise", "driver")
    list_filter = ("occurred_at",)
    search_fields = (
        "challan_number",
        "vehicle__name",
        "vehicle__registration_number",
        "driver__username",
    )
