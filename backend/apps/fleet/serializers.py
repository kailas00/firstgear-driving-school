from rest_framework import serializers

from .models import Vehicle


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = [
            "id",
            "name",
            "registration_number",
            "vehicle_type",
            "make_model",
            "is_dual_control",
            "status",
            "odometer_km",
        ]
        read_only_fields = ["id"]
