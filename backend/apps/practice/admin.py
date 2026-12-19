from django.contrib import admin

from .models import MockAnswer, PracticeSession


@admin.register(PracticeSession)
class PracticeSessionAdmin(admin.ModelAdmin):
    list_display = ("learner", "started_at", "submitted_at", "attempt")


@admin.register(MockAnswer)
class MockAnswerAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question", "chosen_index", "correct")
    list_filter = ("correct",)
