from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import LearnerProgressView, LessonViewSet

router = DefaultRouter(trailing_slash=False)
router.register("lessons", LessonViewSet, basename="lesson")

urlpatterns = [
    path(
        "learners/<uuid:learner_id>/progress",
        LearnerProgressView.as_view(),
        name="learner-progress",
    ),
    *router.urls,
]
