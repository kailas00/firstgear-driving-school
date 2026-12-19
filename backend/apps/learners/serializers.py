from rest_framework import serializers

from .models import Enquiry, Learner


class EnquirySerializer(serializers.ModelSerializer):
    course_interest_name = serializers.CharField(
        source="course_interest.name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = Enquiry
        fields = [
            "id",
            "name",
            "phone",
            "source",
            "course_interest",
            "course_interest_name",
            "has_learner_licence",
            "preferred_time",
            "pickup_address",
            "status",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "course_interest_name", "created_at"]


class LearnerSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    full_name = serializers.SerializerMethodField()
    phone = serializers.CharField(source="user.phone", read_only=True)

    class Meta:
        model = Learner
        fields = [
            "id",
            "username",
            "full_name",
            "phone",
            "date_of_birth",
            "pickup_address",
            "prefers_female_instructor",
        ]
        read_only_fields = fields

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
