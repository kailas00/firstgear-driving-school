from django.contrib import admin

from .models import NotificationLog


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "to", "channel", "status")
    list_filter = ("channel", "status")
    search_fields = ("to", "body")
