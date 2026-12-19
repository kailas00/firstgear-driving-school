from django.urls import path
from rest_framework.routers import DefaultRouter

from .public_views import (
    OpenWAInboundView,
    PublicCoursesView,
    PublicEnquiryView,
    PublicTrialSlotsView,
    WhatsAppInboundView,
)
from .views import (
    ContactViewSet,
    CrmExportCsvView,
    CrmSummaryReportView,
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
    path(
        "crm/public/courses",
        PublicCoursesView.as_view(),
        name="crm-public-courses",
    ),
    path(
        "crm/public/trial-slots",
        PublicTrialSlotsView.as_view(),
        name="crm-public-trial-slots",
    ),
    path(
        "crm/public/enquiry",
        PublicEnquiryView.as_view(),
        name="crm-public-enquiry",
    ),
    path(
        "crm/whatsapp/inbound",
        WhatsAppInboundView.as_view(),
        name="crm-whatsapp-inbound",
    ),
    path(
        "crm/webhooks/openwa",
        OpenWAInboundView.as_view(),
        name="crm-openwa-webhook",
    ),
    path(
        "crm/reports/summary",
        CrmSummaryReportView.as_view(),
        name="crm-report-summary",
    ),
    path(
        "crm/reports/enquiries.csv",
        CrmExportCsvView.as_view(),
        name="crm-report-export-csv",
    ),
    *router.urls,
]
