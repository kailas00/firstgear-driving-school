from django.urls import path

from .views import LessonRemindersCronView

urlpatterns = [
    path(
        "cron/lesson-reminders",
        LessonRemindersCronView.as_view(),
        name="cron-lesson-reminders",
    ),
]
