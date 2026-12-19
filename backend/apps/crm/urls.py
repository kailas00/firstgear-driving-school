from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import ContactViewSet, DutyView, EnquiryViewSet, FollowUpViewSet

router = DefaultRouter(trailing_slash=False)
router.register("enquiries", EnquiryViewSet, basename="enquiry")
router.register("crm/contacts", ContactViewSet, basename="crm-contact")
router.register("crm/followups", FollowUpViewSet, basename="crm-followup")

urlpatterns = [
    path("crm/duty", DutyView.as_view(), name="crm-duty"),
    *router.urls,
]
