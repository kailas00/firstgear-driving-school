from django.contrib import admin

from .models import Course


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "vehicle_type",
        "price_paise",
        "pricing",
        "lesson_count",
        "lesson_minutes",
        "is_active",
    )
    list_filter = ("vehicle_type", "pricing", "is_active")
    search_fields = ("code", "name")
