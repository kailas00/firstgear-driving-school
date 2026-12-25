from datetime import date, timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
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
        today = timezone.localdate()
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

        with patch("apps.licensing.views.notify_user") as mock_send:
            r1 = self.client.post("/api/cron/licence-alerts", HTTP_X_CRON_SECRET="cron-secret-123")
            r2 = self.client.post("/api/cron/licence-alerts", HTTP_X_CRON_SECRET="cron-secret-123")
        self.assertEqual(r1.status_code, status.HTTP_200_OK)
        self.assertEqual(r1.json()["sent"], 1)
        self.assertEqual(r2.json()["sent"], 0)
        self.assertEqual(mock_send.call_count, 1)
        self.assertEqual(ll_expires_on(self.rec), self.rec.ll_expires_on)


class TestResultRecordingTests(TestCase):
    def setUp(self):
        from apps.core.models import AuditLog
        from apps.licensing.models import TestAttempt

        self.AuditLog = AuditLog
        self.TestAttempt = TestAttempt
        self.client = APIClient()
        mk = lambda name, role, n: User.objects.create_user(
            username=name,
            password="StrongTestPass!123",
            email=f"{name}@test.local",
            phone=f"+91996620{n:04d}",
            role=role,
        )
        self.staff = mk("res_staff", User.Role.STAFF, 1)
        self.owner = mk("res_owner", User.Role.OWNER, 2)
        self.learner_user = mk("res_lrn", User.Role.LEARNER, 3)
        learner = Learner.objects.create(user=self.learner_user)
        self.rec = LicenceRecord.objects.create(
            learner=learner, stage=LicenceRecord.Stage.TEST_BOOKED
        )
        today = timezone.localdate()
        self.past = TestAttempt.objects.create(licence=self.rec, test_date=today - timedelta(days=1))
        self.future = TestAttempt.objects.create(licence=self.rec, test_date=today + timedelta(days=3))

    def _post(self, attempt, result="PASSED"):
        return self.client.post(
            f"/api/licensing/test-attempts/{attempt.id}/result", {"result": result}, format="json"
        )

    def test_staff_records_result_and_audit(self):
        self.client.force_authenticate(user=self.staff)
        res = self._post(self.past)
        self.assertEqual(res.status_code, 200)
        self.past.refresh_from_db()
        self.rec.refresh_from_db()
        self.assertEqual(self.past.result, "PASSED")
        self.assertEqual(self.rec.stage, LicenceRecord.Stage.PASSED)
        self.assertTrue(self.AuditLog.objects.filter(action="TEST_RESULT_RECORDED").exists())

    def test_future_attempt_rejected(self):
        self.client.force_authenticate(user=self.staff)
        self.assertEqual(self._post(self.future).status_code, 400)

    def test_only_owner_can_change_recorded_result(self):
        self.client.force_authenticate(user=self.staff)
        self.assertEqual(self._post(self.past, "FAILED").status_code, 200)
        self.assertEqual(self._post(self.past, "PASSED").status_code, 403)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self._post(self.past, "PASSED").status_code, 200)

    def test_learner_forbidden_and_invalid_result(self):
        self.client.force_authenticate(user=self.learner_user)
        self.assertEqual(self._post(self.past).status_code, 403)
        self.client.force_authenticate(user=self.staff)
        self.assertEqual(self._post(self.past, "PENDING").status_code, 400)

    def test_deadlines_expose_latest_attempt(self):
        self.client.force_authenticate(user=self.staff)
        data = self.client.get("/api/licensing/deadlines").json()
        items = [i for col in data.values() for i in col]
        self.assertEqual(items[0]["latest_attempt"]["id"], str(self.future.id))
