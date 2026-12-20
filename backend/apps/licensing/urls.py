from django.urls import path

from .views import (
    BookTestAttemptView,
    LicenceAlertsCronView,
    LicenceDeadlinesView,
    TestAttemptResultView,
)

urlpatterns = [
    path("licensing/deadlines", LicenceDeadlinesView.as_view(), name="licensing-deadlines"),
    path("licensing/test-attempts", BookTestAttemptView.as_view(), name="licensing-test-attempts"),
    path("licensing/test-attempts/<uuid:attempt_id>/result", TestAttemptResultView.as_view(), name="licensing-test-result"),
    path("cron/licence-alerts", LicenceAlertsCronView.as_view(), name="cron-licence-alerts"),
]
