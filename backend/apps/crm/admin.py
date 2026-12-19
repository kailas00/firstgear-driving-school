from django.contrib import admin

from .models import (
    Activity,
    Contact,
    Enquiry,
    FollowUp,
    StaffDuty,
    TrialRequest,
    TrialWindow,
)


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "phone",
        "preferred_language",
        "consent_at",
        "consent_version",
        "created_at",
    )
    list_filter = ("preferred_language", "consent_version")
    search_fields = ("name", "phone", "email", "notes")


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = (
        "contact",
        "for_whom",
        "source",
        "course_interest",
        "status",
        "assigned_to",
        "created_at",
    )
    list_filter = ("status", "source", "for_whom", "has_learner_licence", "course_interest")
    search_fields = ("contact__name", "contact__phone", "learner_name", "pickup_address", "notes")


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ("enquiry", "kind", "actor", "external_id", "created_at")
    list_filter = ("kind", "created_at")
    search_fields = ("summary", "external_id", "enquiry__contact__name", "enquiry__contact__phone")


@admin.register(StaffDuty)
class StaffDutyAdmin(admin.ModelAdmin):
    list_display = ("user", "on_duty_date", "last_assigned_at")
    list_filter = ("on_duty_date",)
    search_fields = ("user__username", "user__first_name", "user__last_name")


@admin.register(FollowUp)
class FollowUpAdmin(admin.ModelAdmin):
    list_display = ("enquiry", "due_at", "assigned_to", "done_at", "created_by")
    list_filter = ("done_at", "due_at")
    search_fields = ("note", "enquiry__contact__name", "enquiry__contact__phone")


@admin.register(TrialWindow)
class TrialWindowAdmin(admin.ModelAdmin):
    list_display = ("vehicle_type", "weekday", "date", "start_time", "capacity", "is_active")
    list_filter = ("vehicle_type", "weekday", "is_active")


@admin.register(TrialRequest)
class TrialRequestAdmin(admin.ModelAdmin):
    list_display = ("enquiry", "window", "date", "status", "confirmed_by", "created_at")
    list_filter = ("status", "date", "window__vehicle_type")
    search_fields = ("enquiry__contact__name", "enquiry__contact__phone")
