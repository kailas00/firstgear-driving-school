from django.urls import path
from rest_framework.routers import DefaultRouter

from . import signup_views, team_views, views

router = DefaultRouter(trailing_slash=False)
router.register("instructors", views.InstructorViewSet, basename="instructor")

urlpatterns = [
    path("team", team_views.TeamListCreateView.as_view(), name="team-list-create"),
    path("team/<uuid:user_id>", team_views.TeamMemberDetailView.as_view(), name="team-detail"),
    path("auth/csrf", views.csrf_view, name="auth-csrf"),
    path("auth/login", views.login_view, name="auth-login"),
    path("auth/register", views.register_view, name="auth-register"),
    path("auth/password-reset/start", views.password_reset_start_view, name="auth-password-reset-start"),
    path("auth/password-reset/confirm", views.password_reset_confirm_view, name="auth-password-reset-confirm"),
    path("auth/me/preferences", views.preferences_view, name="auth-me-preferences"),
    path("auth/email/resend", views.email_resend_view, name="auth-email-resend"),
    path("auth/email/verify", views.email_verify_view, name="auth-email-verify"),
    path("auth/demo", views.demo_status_view, name="auth-demo-status"),
    path("auth/demo/login", views.demo_login_view, name="auth-demo-login"),
    path("auth/google", views.google_status_view, name="auth-google-status"),
    path("auth/google/login", views.google_login_view, name="auth-google-login"),
    path("auth/logout", views.logout_view, name="auth-logout"),
    path("auth/me", views.me_view, name="auth-me"),
    path(
        "public/instructors",
        signup_views.PublicInstructorListView.as_view(),
        name="public-instructors",
    ),
    *router.urls,
]
