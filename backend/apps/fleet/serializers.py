from decimal import Decimal

from rest_framework import serializers

from .fuel import estimate_fuel, mileage_for
from .models import Breakdown, FuelLog, TrafficFine, Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    fuel_cost_per_hour_paise = serializers.SerializerMethodField()
    estimated_mileage_kmpl = serializers.SerializerMethodField()
    papers = serializers.SerializerMethodField()

    class Meta:
        model = Vehicle
        fields = [
            "id",
            "name",
            "registration_number",
            "vehicle_type",
            "make_model",
            "fuel_type",
            "mileage_kmpl",
            "estimated_mileage_kmpl",
            "fuel_cost_per_hour_paise",
            "is_dual_control",
            "status",
            "odometer_km",
            "papers",
        ]
        read_only_fields = ["id", "estimated_mileage_kmpl", "fuel_cost_per_hour_paise"]

    def get_fuel_cost_per_hour_paise(self, obj):
        return estimate_fuel(obj, 60)["est_cost_paise"]

    def get_papers(self, obj) -> dict:
        """When each paper runs out, by type."""
        return {d.doc_type: d.valid_until.isoformat() for d in obj.documents.all()}

    def get_estimated_mileage_kmpl(self, obj):
        return mileage_for(obj)


class BreakdownSerializer(serializers.ModelSerializer):
    vehicle_name = serializers.CharField(source="vehicle.name", read_only=True)
    reported_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Breakdown
        fields = [
            "id",
            "vehicle",
            "vehicle_name",
            "reported_by",
            "reported_by_name",
            "reported_at",
            "description",
            "photo_path",
            "media_type",
            "status",
            "resolved_at",
        ]
        read_only_fields = fields

    def get_reported_by_name(self, obj):
        return obj.reported_by.get_full_name() or obj.reported_by.username


class TrafficFineSerializer(serializers.ModelSerializer):
    vehicle_name = serializers.CharField(source="vehicle.name", read_only=True)
    driver_name = serializers.SerializerMethodField()
    learner_name = serializers.SerializerMethodField()
    driver_summary = serializers.SerializerMethodField()

    class Meta:
        model = TrafficFine
        fields = [
            "id",
            "vehicle",
            "vehicle_name",
            "occurred_at",
            "challan_number",
            "amount_paise",
            "driver",
            "driver_name",
            "learner",
            "learner_name",
            "driver_summary",
        ]
        read_only_fields = ["id", "vehicle_name", "driver", "driver_name", "learner", "learner_name", "driver_summary"]

    def get_driver_name(self, obj):
        if obj.driver is None:
            return None
        return obj.driver.get_full_name() or obj.driver.username

    def get_learner_name(self, obj):
        if obj.learner is None:
            return None
        return obj.learner.user.get_full_name() or obj.learner.user.username

    def get_driver_summary(self, obj):
        if obj.driver is None:
            return "No lesson at that time"
        instructor_name = self.get_driver_name(obj)
        learner_name = self.get_learner_name(obj) or "Trial learner"
        return f"Driver at the time: {instructor_name} with learner {learner_name}"


class FuelLogSerializer(serializers.ModelSerializer):
    vehicle_name = serializers.CharField(source="vehicle.name", read_only=True)
    filled_by_name = serializers.SerializerMethodField()

    class Meta:
        model = FuelLog
        fields = ["id", "vehicle", "vehicle_name", "filled_on", "litres", "cost_paise", "filled_by_name", "created_at"]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {
            "litres": {"min_value": Decimal("0.1"), "max_value": Decimal("200")},
            "cost_paise": {"min_value": 1, "max_value": 5_000_000},
        }

    def get_filled_by_name(self, obj):
        u = obj.filled_by
        return (u.get_full_name() or u.username) if u else ""

    def validate_filled_on(self, value):
        from django.utils import timezone

        if value > timezone.localdate():
            raise serializers.ValidationError("The date cannot be in the future.")
        return value

    def validate_vehicle(self, value):
        if value.status == Vehicle.Status.RETIRED:
            raise serializers.ValidationError("This car is not in use.")
        return value
