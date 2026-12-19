from types import SimpleNamespace

from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.core.audit import verify_cron_secret


class CronSecretTests(SimpleTestCase):
    @override_settings(CRON_SECRET="super-secret-cron")
    def test_verify_cron_secret_header_and_query_fallback(self):
        rf = RequestFactory()

        ok_header = rf.post("/api/cron/lesson-reminders", HTTP_X_CRON_SECRET="super-secret-cron")
        ok_header.query_params = {}
        self.assertTrue(verify_cron_secret(ok_header))

        bad_header = rf.post("/api/cron/lesson-reminders", HTTP_X_CRON_SECRET="wrong")
        bad_header.query_params = {}
        self.assertFalse(verify_cron_secret(bad_header))

        ok_query = rf.post("/api/cron/lesson-reminders?key=super-secret-cron")
        ok_query.query_params = {"key": "super-secret-cron"}
        self.assertTrue(verify_cron_secret(ok_query))

        missing = SimpleNamespace(headers={}, query_params={})
        self.assertFalse(verify_cron_secret(missing))


class HealthCheckTests(TestCase):
    def test_health_reports_db_ok(self):
        res = APIClient().get("/api/health")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json(), {"status": "ok", "db": "ok"})
