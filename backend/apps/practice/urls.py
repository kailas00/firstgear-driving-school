from django.urls import path

from .views import (
    LearnerReadinessView,
    MyReadinessView,
    StartPracticeTestView,
    SubmitPracticeTestView,
)

urlpatterns = [
    path("practice/tests", StartPracticeTestView.as_view(), name="practice-test-start"),
    path(
        "practice/tests/<uuid:session_id>/submit",
        SubmitPracticeTestView.as_view(),
        name="practice-test-submit",
    ),
    path(
        "practice/readiness/me",
        MyReadinessView.as_view(),
        name="practice-readiness-me",
    ),
    path(
        "practice/readiness/<uuid:learner_id>",
        LearnerReadinessView.as_view(),
        name="practice-readiness",
    ),
]
