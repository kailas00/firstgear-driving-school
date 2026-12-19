from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import LearnerProgressView, LessonViewSet, MyProgressView

router = DefaultRouter(trailing_slash=False)
router.register("lessons", LessonViewSet, basename="lesson")

urlpatterns = [
    path(
        "learners/me/progress",
        MyProgressView.as_view(),
        name="learner-my-progress",
    ),
    path(
        "learners/<uuid:learner_id>/progress",
        LearnerProgressView.as_view(),
        name="learner-progress",
    ),
    *router.urls,
]
