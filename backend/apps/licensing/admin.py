from django.contrib import admin

from .models import LicenceRecord, MockQuestion, MockTestAttempt, TestAttempt


@admin.register(LicenceRecord)
class LicenceRecordAdmin(admin.ModelAdmin):
    list_display = (
        "learner",
        "stage",
        "ll_number",
        "ll_issued_on",
        "ll_expires_on",
        "dl_test_date",
    )
    list_filter = ("stage",)
    search_fields = (
        "learner__user__username",
        "learner__user__first_name",
        "learner__user__last_name",
        "ll_number",
    )


@admin.register(TestAttempt)
class TestAttemptAdmin(admin.ModelAdmin):
    list_display = ("licence", "test_date", "vehicle", "result")
    list_filter = ("result", "test_date")
    search_fields = ("licence__learner__user__username", "licence__ll_number", "remarks")


@admin.register(MockQuestion)
class MockQuestionAdmin(admin.ModelAdmin):
    list_display = ("short_text", "category", "correct_index", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("text",)

    @admin.display(description="Question")
    def short_text(self, obj):
        return obj.text[:80]


@admin.register(MockTestAttempt)
class MockTestAttemptAdmin(admin.ModelAdmin):
    list_display = ("learner", "score", "total", "taken_at")
    list_filter = ("taken_at",)
    search_fields = ("learner__user__username",)
