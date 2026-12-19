from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import AuditLogViewSet, health_view

router = DefaultRouter(trailing_slash=False)
router.register("audit", AuditLogViewSet, basename="audit")

urlpatterns = [
    path("health", health_view, name="health"),
    *router.urls,
]
