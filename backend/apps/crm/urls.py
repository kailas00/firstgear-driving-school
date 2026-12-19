from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    ContactViewSet,
    DutyView,
    EnquiryViewSet,
    FollowUpViewSet,
    MyTrialDoneView,
    MyTrialsView,
    TrialRequestViewSet,
    TrialWindowViewSet,
)

router = DefaultRouter(trailing_slash=False)
router.register("enquiries", EnquiryViewSet, basename="enquiry")
router.register("crm/contacts", ContactViewSet, basename="crm-contact")
router.register("crm/followups", FollowUpViewSet, basename="crm-followup")
router.register("crm/trial-windows", TrialWindowViewSet, basename="crm-trial-window")
router.register("crm/trial-requests", TrialRequestViewSet, basename="crm-trial-request")

urlpatterns = [
    path("crm/duty", DutyView.as_view(), name="crm-duty"),
    path("crm/my-trials", MyTrialsView.as_view(), name="crm-my-trials"),
    path(
        "crm/my-trials/<uuid:lesson_id>/done",
        MyTrialDoneView.as_view(),
        name="crm-my-trial-done",
    ),
    *router.urls,
]
