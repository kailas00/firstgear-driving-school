from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import CourseViewSet, PublicCourseListView

router = DefaultRouter(trailing_slash=False)
router.register("courses", CourseViewSet, basename="course")
urlpatterns = [
    path("crm/public/courses", PublicCourseListView.as_view(), name="public-courses"),
    *router.urls,
]
