from django.urls import path

from .views import (
    LearnerDataExportView,
    LearnerOverviewView,
    LearnerSearchView,
)

urlpatterns = [
    path(
        "privacy/learners/search",
        LearnerSearchView.as_view(),
        name="privacy-learner-search",
    ),
    path(
        "privacy/learners/<uuid:learner_id>/overview",
        LearnerOverviewView.as_view(),
        name="privacy-learner-overview",
    ),
    path(
        "privacy/learners/<uuid:learner_id>/export",
        LearnerDataExportView.as_view(),
        name="privacy-learner-export",
    ),
]
