from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import InstructorProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = BaseUserAdmin.list_display + ("role", "phone", "gender")
    list_filter = BaseUserAdmin.list_filter + ("role", "gender")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("FirstGear", {"fields": ("role", "phone", "gender")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("FirstGear", {"fields": ("role", "phone", "gender")}),
    )


@admin.register(InstructorProfile)
class InstructorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "shift", "teaches_car", "teaches_scooter", "hourly_rate_paise", "is_active")
    list_filter = ("shift", "teaches_car", "teaches_scooter", "is_active")
    search_fields = ("user__username", "user__first_name", "user__last_name", "user__phone")
