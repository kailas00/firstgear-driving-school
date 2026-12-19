from django.contrib import admin

from .models import Lesson, LessonReport, SkillRating


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = (
        "learner",
        "enquiry",
        "instructor",
        "vehicle",
        "start",
        "end",
        "kind",
        "status",
        "pickup_required",
    )
    list_filter = ("kind", "status", "pickup_required", "start")
    search_fields = (
        "learner__user__username",
        "enquiry__contact__name",
        "enquiry__contact__phone",
        "instructor__username",
        "vehicle__name",
        "pickup_address",
    )


@admin.register(LessonReport)
class LessonReportAdmin(admin.ModelAdmin):
    list_display = ("lesson", "written_by", "created_at")
    list_filter = ("created_at",)
    search_fields = (
        "lesson__learner__user__username",
        "written_by__username",
        "notes",
    )


@admin.register(SkillRating)
class SkillRatingAdmin(admin.ModelAdmin):
    list_display = ("report", "skill", "score")
    list_filter = ("skill", "score")
    search_fields = ("report__lesson__learner__user__username", "skill")
