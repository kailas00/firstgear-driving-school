from django.urls import path
from rest_framework.routers import DefaultRouter

from .guardian_views import (
    LearnerGuardiansReadView,
    MyGuardianDetailView,
    MyGuardiansView,
)
from .enroll_views import EnrollLearnerView
from .views import LearnerOverviewView, LearnerViewSet

router = DefaultRouter(trailing_slash=False)
router.register("learners", LearnerViewSet, basename="learner")
urlpatterns = [
    path("learners/overview", LearnerOverviewView.as_view(), name="learner-overview"),
    path("learners/me/guardians", MyGuardiansView.as_view(), name="my-guardians"),
    path("learners/<uuid:learner_id>/enroll", EnrollLearnerView.as_view(), name="learner-enroll"),
    path(
        "learners/me/guardians/<uuid:link_id>",
        MyGuardianDetailView.as_view(),
        name="my-guardian-detail",
    ),
    path(
        "learners/<uuid:learner_id>/guardians",
        LearnerGuardiansReadView.as_view(),
        name="learner-guardians-read",
    ),
    *router.urls,
]
