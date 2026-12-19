from django.contrib import admin

from .models import Contact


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
