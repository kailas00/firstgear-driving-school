from django.contrib import admin

from .models import Enquiry, Enrollment, Learner, ParentLink


@admin.register(Learner)
class LearnerAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "date_of_birth",
        "prefers_female_instructor",
        "preferred_instructor",
        "created_at",
    )
    list_filter = ("prefers_female_instructor",)
    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "user__phone",
        "pickup_address",
    )


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "phone",
        "source",
        "course_interest",
        "status",
        "has_learner_licence",
        "assigned_to",
        "created_at",
    )
    list_filter = ("status", "source", "has_learner_licence", "course_interest")
    search_fields = ("name", "phone", "pickup_address", "notes")


@admin.register(ParentLink)
class ParentLinkAdmin(admin.ModelAdmin):
    list_display = ("parent", "learner", "created_at")
    search_fields = (
        "parent__username",
        "parent__phone",
        "learner__user__username",
        "learner__user__phone",
    )


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = (
        "learner",
        "course",
        "status",
        "lessons_used",
        "lessons_total",
        "start_date",
        "price_paise",
    )
    list_filter = ("status", "course", "start_date")
    search_fields = (
        "learner__user__username",
        "learner__user__first_name",
        "learner__user__last_name",
        "course__name",
    )
