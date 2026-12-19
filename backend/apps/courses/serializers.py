from rest_framework import serializers

from .models import Course


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = [
            "id",
            "code",
            "name",
            "vehicle_type",
            "price_paise",
            "pricing",
            "lesson_count",
            "lesson_minutes",
            "extra_lesson_price_paise",
            "is_active",
        ]
