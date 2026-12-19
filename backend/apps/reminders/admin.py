from django.contrib import admin

from .models import ReminderSent


@admin.register(ReminderSent)
class ReminderSentAdmin(admin.ModelAdmin):
    list_display = ("lesson", "kind", "sent_at")
    list_filter = ("kind", "sent_at")
