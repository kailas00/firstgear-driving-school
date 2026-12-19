from datetime import date, timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.learners.models import Learner
from apps.licensing.models import LicenceRecord
from apps.licensing.rules import (
    LicenceRuleError,
    add_months_clamped,
    deadline_status,
    ll_expires_on,
    test_eligible_from,
    validate_test_booking,
)


class _DummyRecord:
    def __init__(self, issued, expires=None, learner=None):
        self.ll_issued_on = issued
        self.ll_expires_on = expires
        self.learner = learner


class LicenceRuleTests(SimpleTestCase):
    def test_six_month_expiry_clamps_month_ends(self):
        self.assertEqual(add_months_clamped(date(2026, 8, 31), 6), date(2027, 2, 28))
        self.assertEqual(add_months_clamped(date(2027, 8, 31), 6), date(2028, 2, 29))

    def test_thirty_day_wait_boundary(self):
        rec = _DummyRecord(issued=date(2026, 1, 1))
        self.assertEqual(test_eligible_from(rec), date(2026, 1, 31))
        with self.assertRaises(LicenceRuleError):
            with patch("apps.billing.services.fees_cleared", return_value=True):
                validate_test_booking(rec, date(2026, 1, 30))  # day 29
        with patch("apps.billing.services.fees_cleared", return_value=True):
            validate_test_booking(rec, date(2026, 1, 31))  # day 30

    def test_expiring_soon_at_exactly_30_days(self):
        rec = _DummyRecord(issued=date(2026, 1, 1), expires=date(2026, 7, 1))
        self.assertEqual(deadline_status(rec, date(2026, 6, 1)), "EXPIRING_SOON")
        self.assertEqual(deadline_status(rec, date(2026, 5, 31)), "ELIGIBLE")
        self.assertEqual(deadline_status(rec, date(2026, 7, 2)), "EXPIRED")

    def test_booking_refused_when_fees_not_cleared(self):
        rec = _DummyRecord(issued=date(2026, 1, 1), expires=date(2026, 7, 1))
        with patch("apps.billing.services.fees_cleared", return_value=False):
            with self.assertRaises(LicenceRuleError) as ctx:
                validate_test_booking(rec, date(2026, 3, 1))
        self.assertIn("Clear pending fees", str(ctx.exception))


class LicenceCronTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="ll_lrn",
            password="StrongTestPass!123",
            email="ll@test.local",
            phone="+919966100001",
            role=User.Role.LEARNER,
        )
        self.learner = Learner.objects.create(user=self.user)
        today = date.today()
        self.rec = LicenceRecord.objects.create(
            learner=self.learner,
            stage=LicenceRecord.Stage.LL_ISSUED,
            ll_issued_on=today - timedelta(days=150),
            ll_expires_on=today + timedelta(days=30),
        )

    @override_settings(CRON_SECRET="cron-secret-123")
    def test_cron_rejects_wrong_secret_and_sends_once_per_day(self):
        bad = self.client.post("/api/cron/licence-alerts", HTTP_X_CRON_SECRET="wrong")
        self.assertEqual(bad.status_code, status.HTTP_403_FORBIDDEN)

        with patch("apps.licensing.views.send_quietly") as mock_send:
            r1 = self.client.post("/api/cron/licence-alerts", HTTP_X_CRON_SECRET="cron-secret-123")
            r2 = self.client.post("/api/cron/licence-alerts", HTTP_X_CRON_SECRET="cron-secret-123")
        self.assertEqual(r1.status_code, status.HTTP_200_OK)
        self.assertEqual(r1.json()["sent"], 1)
        self.assertEqual(r2.json()["sent"], 0)
        self.assertEqual(mock_send.call_count, 1)
        self.assertEqual(ll_expires_on(self.rec), self.rec.ll_expires_on)
