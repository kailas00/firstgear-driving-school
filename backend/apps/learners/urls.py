from rest_framework.routers import DefaultRouter

from .views import EnquiryViewSet, LearnerViewSet

router = DefaultRouter(trailing_slash=False)
router.register("enquiries", EnquiryViewSet, basename="enquiry")
router.register("learners", LearnerViewSet, basename="learner")
urlpatterns = router.urls
