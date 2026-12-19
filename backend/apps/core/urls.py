from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import health_view

router = DefaultRouter(trailing_slash=False)

urlpatterns = [
    path("health", health_view, name="health"),
    *router.urls,
]
