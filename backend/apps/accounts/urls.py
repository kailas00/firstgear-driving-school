from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter(trailing_slash=False)
router.register("instructors", views.InstructorViewSet, basename="instructor")

urlpatterns = [
    path("auth/csrf", views.csrf_view, name="auth-csrf"),
    path("auth/login", views.login_view, name="auth-login"),
    path("auth/otp/request", views.otp_request_view, name="auth-otp-request"),
    path("auth/otp/verify", views.otp_verify_view, name="auth-otp-verify"),
    path("auth/otp/verify-2fa", views.otp_verify_2fa_view, name="auth-otp-verify-2fa"),
    path("auth/logout", views.logout_view, name="auth-logout"),
    path("auth/me", views.me_view, name="auth-me"),
    *router.urls,
]
