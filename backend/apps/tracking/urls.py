from django.urls import path

from .views import LessonLatestPingView, LessonPingView

urlpatterns = [
    path(
        "tracking/lessons/<uuid:lesson_id>/ping",
        LessonPingView.as_view(),
        name="tracking-lesson-ping",
    ),
    path(
        "tracking/lessons/<uuid:lesson_id>/latest",
        LessonLatestPingView.as_view(),
        name="tracking-lesson-latest",
    ),
]
