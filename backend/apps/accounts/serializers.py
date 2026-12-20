from rest_framework import serializers

from .models import InstructorProfile, User


MEMBER_PREFIX = {
    "OWNER": "OWN",
    "STAFF": "STF",
    "INSTRUCTOR": "INS",
    "MECHANIC": "MEC",
    "LEARNER": "LRN",
    "PARENT": "PAR",
}


def member_id(user) -> str:
    """The FirstGear ID printed on a person's card, e.g. FG-LRN-3F9A2C. Never changes."""
    return f"FG-{MEMBER_PREFIX.get(user.role, 'USR')}-{user.id.hex[:6].upper()}"


class UserMeSerializer(serializers.ModelSerializer):
    member_id = serializers.SerializerMethodField()
    member_since = serializers.DateTimeField(source="date_joined", read_only=True)
    has_active_learner_link = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "role",
            "phone",
            "email",
            "email_reminders",
            "email_verified",
            "member_id",
            "member_since",
            "has_active_learner_link",
        ]
        read_only_fields = fields

    def get_member_id(self, obj) -> str:
        return member_id(obj)

    def get_has_active_learner_link(self, obj) -> bool:
        if obj.role != User.Role.PARENT:
            return True
        from apps.learners.models import ParentLink

        return ParentLink.objects.filter(parent=obj, revoked_at__isnull=True).exists()


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)


class InstructorProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    full_name = serializers.SerializerMethodField()
    gender = serializers.CharField(source="user.gender", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    assigned_vehicle_name = serializers.CharField(
        source="assigned_vehicle.name", read_only=True, default=""
    )
    assigned_vehicle_registration = serializers.CharField(
        source="assigned_vehicle.registration_number", read_only=True, default=""
    )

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
            "assigned_vehicle",
            "assigned_vehicle_name",
            "assigned_vehicle_registration",
        ]
        read_only_fields = [
            "id",
            "user_id",
            "full_name",
            "gender",
            "phone",
            "shift",
            "teaches_car",
            "teaches_scooter",
            "is_active",
            "assigned_vehicle_name",
            "assigned_vehicle_registration",
        ]

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
