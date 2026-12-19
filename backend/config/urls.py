"""URL configuration for FirstGear backend."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.core.urls")),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.courses.urls")),
    path("api/", include("apps.notifications.urls")),
    path("api/", include("apps.learners.urls")),
    path("api/", include("apps.fleet.urls")),
    path("api/", include("apps.lessons.urls")),
    path("api/", include("apps.licensing.urls")),
    path("api/", include("apps.billing.urls")),
    path("api/", include("apps.vault.urls")),
    path("api/", include("apps.crm.urls")),
    path("api/", include("apps.reminders.urls")),
    path("api/", include("apps.insights.urls")),
    path("api/", include("apps.tracking.urls")),
    path("api/", include("apps.practice.urls")),
    path("api/", include("apps.privacy.urls")),
    path("api/", include("apps.recovery.urls")),
    path("api/", include("apps.reports.urls")),
]
