from rest_framework import serializers

from .models import Breakdown, TrafficFine, Vehicle


class VehicleSerializer(serializers.ModelSerializer):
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
            "is_dual_control",
            "status",
            "odometer_km",
        ]
        read_only_fields = ["id"]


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
