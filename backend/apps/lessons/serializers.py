from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User
from apps.fleet.models import Vehicle

from .models import Lesson, SkillRating


class LessonSerializer(serializers.ModelSerializer):
    learner_name = serializers.SerializerMethodField()
    learner_phone = serializers.SerializerMethodField()
    instructor_name = serializers.SerializerMethodField()
    vehicle_name = serializers.CharField(source="vehicle.name", read_only=True)
    vehicle_type = serializers.CharField(source="vehicle.vehicle_type", read_only=True)
    has_report = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = [
            "id",
            "learner",
            "learner_name",
            "learner_phone",
            "enquiry",
            "enrollment",
            "instructor",
            "instructor_name",
            "vehicle",
            "vehicle_name",
            "vehicle_type",
            "start",
            "end",
            "kind",
            "status",
            "extra_fee_paise",
            "started_at",
            "pickup_required",
            "pickup_address",
            "has_report",
        ]
        read_only_fields = fields

    def get_learner_name(self, obj):
        if obj.learner is not None:
            return obj.learner.user.get_full_name() or obj.learner.user.username
        if obj.enquiry is not None:
            return obj.enquiry.contact.name
        return ""

    def get_learner_phone(self, obj):
        request = self.context.get("request")
        today = self.context.get("today") or timezone.localdate()
        if request is not None and request.user.role == User.Role.INSTRUCTOR:
            if timezone.localtime(obj.start).date() != today:
                return None
        if obj.learner is not None:
            return obj.learner.user.phone
        if obj.enquiry is not None:
            return obj.enquiry.contact.phone
        return None

    def get_instructor_name(self, obj):
        return obj.instructor.get_full_name() or obj.instructor.username

    def get_has_report(self, obj):
        return hasattr(obj, "report")


class BookLessonSerializer(serializers.Serializer):
    learner_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    start = serializers.DateTimeField()
    vehicle_type = serializers.ChoiceField(choices=Vehicle.VehicleType.choices)
    instructor_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    vehicle_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    kind = serializers.ChoiceField(
        choices=[Lesson.Kind.REGULAR, Lesson.Kind.EXTRA, Lesson.Kind.REFRESHER],
        required=False,
        default=Lesson.Kind.REGULAR,
    )
    pickup_required = serializers.BooleanField(required=False, default=False)
    pickup_address = serializers.CharField(required=False, allow_blank=True, default="")
    hours = serializers.IntegerField(required=False, default=1, min_value=1, max_value=4)


class RatingInputSerializer(serializers.Serializer):
    skill = serializers.ChoiceField(choices=SkillRating.Skill.choices)
    score = serializers.IntegerField(min_value=1, max_value=5)


class ReportInputSerializer(serializers.Serializer):
    notes = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    ratings = RatingInputSerializer(many=True, required=False, default=list)
