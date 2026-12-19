from rest_framework.routers import DefaultRouter

from .views import LearnerViewSet

router = DefaultRouter(trailing_slash=False)
router.register("learners", LearnerViewSet, basename="learner")
urlpatterns = router.urls
