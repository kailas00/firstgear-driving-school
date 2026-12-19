from rest_framework import serializers

from .models import Learner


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
