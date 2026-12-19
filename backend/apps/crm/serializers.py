from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User
from apps.courses.models import Course

from .models import Activity, Contact, Enquiry, FollowUp, TrialRequest, TrialWindow
from .phone import InvalidPhone, normalize_phone
from .pipeline import allowed_next_statuses
from .workhours import is_overdue


class ActivitySerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            "id",
            "enquiry",
            "kind",
            "summary",
            "actor",
            "actor_name",
            "created_at",
        ]
        read_only_fields = fields

    def get_actor_name(self, obj):
        if obj.actor is None:
            return None
        return obj.actor.get_full_name() or obj.actor.username


class FollowUpSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.SerializerMethodField()
    enquiry_name = serializers.CharField(source="enquiry.contact.name", read_only=True)
    enquiry_phone = serializers.CharField(source="enquiry.contact.phone", read_only=True)

    class Meta:
        model = FollowUp
        fields = [
            "id",
            "enquiry",
            "enquiry_name",
            "enquiry_phone",
            "due_at",
            "assigned_to",
            "assigned_to_name",
            "note",
            "done_at",
            "created_by",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "enquiry_name",
            "enquiry_phone",
            "assigned_to_name",
            "done_at",
            "created_by",
            "created_at",
        ]

    def validate_assigned_to(self, value):
        if value is not None and value.role not in (User.Role.STAFF, User.Role.OWNER):
            raise serializers.ValidationError("Follow-ups can only be assigned to staff or owner users.")
        return value

    def get_assigned_to_name(self, obj):
        if obj.assigned_to is None:
            return None
        return obj.assigned_to.get_full_name() or obj.assigned_to.username


class EnquirySerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="contact.name", read_only=True)
    phone = serializers.CharField(source="contact.phone", read_only=True)
    contact_id = serializers.UUIDField(source="contact.id", read_only=True)
    course_interest_name = serializers.CharField(
        source="course_interest.name",
        read_only=True,
        allow_null=True,
        default=None,
    )
    assigned_to_name = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()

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
            # Extended CRM fields
            "contact_id",
            "for_whom",
            "learner_name",
            "learner_date_of_birth",
            "source_detail",
            "tags",
            "assigned_to",
            "assigned_to_name",
            "first_contacted_at",
            "is_overdue",
            "lost_reason",
            "lost_note",
            "converted_learner",
        ]
        read_only_fields = [
            "id",
            "name",
            "phone",
            "source",
            "course_interest_name",
            "status",
            "created_at",
            "contact_id",
            "assigned_to",
            "assigned_to_name",
            "first_contacted_at",
            "is_overdue",
            "lost_reason",
            "lost_note",
            "converted_learner",
        ]

    def get_assigned_to_name(self, obj):
        if obj.assigned_to is None:
            return None
        return obj.assigned_to.get_full_name() or obj.assigned_to.username

    def get_is_overdue(self, obj):
        now = self.context.get("now") or timezone.now()
        return is_overdue(obj, now)


class TrialWindowSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrialWindow
        fields = [
            "id",
            "weekday",
            "date",
            "start_time",
            "vehicle_type",
            "capacity",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        weekday = attrs.get("weekday", getattr(self.instance, "weekday", None))
        date_val = attrs.get("date", getattr(self.instance, "date", None))
        if (weekday is None) == (date_val is None):
            raise serializers.ValidationError("Provide exactly one of weekday or date.")
        if weekday is not None and not (0 <= weekday <= 6):
            raise serializers.ValidationError("weekday must be between 0 (Mon) and 6 (Sun).")
        return attrs


class TrialRequestSerializer(serializers.ModelSerializer):
    enquiry_name = serializers.CharField(source="enquiry.contact.name", read_only=True)
    enquiry_phone = serializers.CharField(source="enquiry.contact.phone", read_only=True)
    start_time = serializers.TimeField(source="window.start_time", format="%H:%M", read_only=True)
    vehicle_type = serializers.CharField(source="window.vehicle_type", read_only=True)
    confirmed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = TrialRequest
        fields = [
            "id",
            "enquiry",
            "enquiry_name",
            "enquiry_phone",
            "window",
            "date",
            "start_time",
            "vehicle_type",
            "status",
            "confirmed_lesson",
            "confirmed_by",
            "confirmed_by_name",
            "decline_reason",
            "created_at",
        ]
        read_only_fields = fields

    def get_confirmed_by_name(self, obj):
        if obj.confirmed_by is None:
            return None
        return obj.confirmed_by.get_full_name() or obj.confirmed_by.username


class EnquiryDetailSerializer(EnquirySerializer):
    activities = ActivitySerializer(many=True, read_only=True)
    followups = FollowUpSerializer(many=True, read_only=True)
    trial_requests = TrialRequestSerializer(many=True, read_only=True)
    allowed_next_statuses = serializers.SerializerMethodField()

    class Meta(EnquirySerializer.Meta):
        fields = EnquirySerializer.Meta.fields + [
            "activities",
            "followups",
            "trial_requests",
            "allowed_next_statuses",
        ]
        read_only_fields = EnquirySerializer.Meta.read_only_fields + [
            "activities",
            "followups",
            "trial_requests",
            "allowed_next_statuses",
        ]

    def get_allowed_next_statuses(self, obj):
        return allowed_next_statuses(
            obj.status,
            has_converted_learner=obj.converted_learner_id is not None,
        )


class EnquiryCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=32)
    source = serializers.ChoiceField(choices=Enquiry.Source.choices)
    source_detail = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    course_interest = serializers.PrimaryKeyRelatedField(
        queryset=Course.objects.all(),
        required=False,
        allow_null=True,
        default=None,
    )
    has_learner_licence = serializers.BooleanField(required=False, default=False)
    preferred_time = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    pickup_address = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    for_whom = serializers.ChoiceField(
        choices=Enquiry.ForWhom.choices,
        required=False,
        default=Enquiry.ForWhom.SELF,
    )
    learner_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    learner_date_of_birth = serializers.DateField(required=False, allow_null=True, default=None)
    tags = serializers.ListField(
        child=serializers.ChoiceField(choices=Enquiry.Tag.choices),
        required=False,
        default=list,
    )

    def validate_phone(self, value):
        try:
            return normalize_phone(value)
        except InvalidPhone as exc:
            raise serializers.ValidationError(str(exc)) from exc


class ContactSerializer(serializers.ModelSerializer):
    enquiries_count = serializers.IntegerField(source="enquiries.count", read_only=True)

    class Meta:
        model = Contact
        fields = [
            "id",
            "phone",
            "name",
            "email",
            "consent_at",
            "consent_version",
            "preferred_language",
            "notes",
            "enquiries_count",
            "created_at",
        ]
        read_only_fields = fields


class ContactDetailSerializer(ContactSerializer):
    enquiries = EnquirySerializer(many=True, read_only=True)

    class Meta(ContactSerializer.Meta):
        fields = ContactSerializer.Meta.fields + ["enquiries"]
        read_only_fields = fields


class LogActivitySerializer(serializers.Serializer):
    kind = serializers.ChoiceField(
        choices=[
            Activity.Kind.CALL_OUT,
            Activity.Kind.CALL_IN,
            Activity.Kind.MISSED_CALL,
            Activity.Kind.WHATSAPP_IN,
            Activity.Kind.WHATSAPP_OUT,
            Activity.Kind.VISIT,
            Activity.Kind.NOTE,
        ]
    )
    summary = serializers.CharField(max_length=2000)


class ReassignSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()


class StatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Enquiry.Status.choices)
    lost_reason = serializers.ChoiceField(
        choices=Enquiry.LostReason.choices, required=False, allow_blank=True, default=""
    )
    lost_note = serializers.CharField(required=False, allow_blank=True, default="")


class TrialRequestCreateSerializer(serializers.Serializer):
    window_id = serializers.UUIDField()
    date = serializers.DateField()


class TrialDeclineSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class TrialConfirmSerializer(serializers.Serializer):
    instructor_id = serializers.UUIDField()
    vehicle_id = serializers.UUIDField()


class BookTrialSerializer(serializers.Serializer):
    window_id = serializers.UUIDField()
    date = serializers.DateField()
    instructor_id = serializers.UUIDField()
    vehicle_id = serializers.UUIDField()


class TrialVerdictSerializer(serializers.Serializer):
    verdict = serializers.ChoiceField(
        choices=[
            ("READY_TO_ENROL", "Ready to enrol"),
            ("NEEDS_MORE_TIME", "Needs more time"),
            ("NOT_INTERESTED", "Not interested"),
        ]
    )
    note = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
