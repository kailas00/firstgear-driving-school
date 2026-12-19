from rest_framework import serializers

from .models import InstructorProfile, User


class UserMeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "role", "phone"]
        read_only_fields = fields


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)


class OtpRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(required=True, max_length=32)


class OtpVerifySerializer(serializers.Serializer):
    phone = serializers.CharField(required=True, max_length=32)
    code = serializers.RegexField(r"^\d{6}$", required=True)


class Otp2FaVerifySerializer(serializers.Serializer):
    code = serializers.RegexField(r"^\d{6}$", required=True)


class InstructorProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    full_name = serializers.SerializerMethodField()
    gender = serializers.CharField(source="user.gender", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)

    class Meta:
        model = InstructorProfile
        fields = [
            "id",
            "user_id",
            "full_name",
            "gender",
            "phone",
            "shift",
            "teaches_car",
            "teaches_scooter",
            "is_active",
        ]
        read_only_fields = fields

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
