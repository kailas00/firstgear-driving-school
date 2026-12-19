from django.urls import path

from .views import (
    BookTestAttemptView,
    LicenceAlertsCronView,
    LicenceDeadlinesView,
)

urlpatterns = [
    path("licensing/deadlines", LicenceDeadlinesView.as_view(), name="licensing-deadlines"),
    path("licensing/test-attempts", BookTestAttemptView.as_view(), name="licensing-test-attempts"),
    path("cron/licence-alerts", LicenceAlertsCronView.as_view(), name="cron-licence-alerts"),
]
