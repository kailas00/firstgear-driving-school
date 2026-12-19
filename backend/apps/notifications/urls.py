from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import MarkNoticesReadView, MyNoticesView

router = DefaultRouter(trailing_slash=False)
urlpatterns = [
    path("notices/me", MyNoticesView.as_view(), name="notices-me"),
    path("notices/read", MarkNoticesReadView.as_view(), name="notices-read"),
    *router.urls,
]
