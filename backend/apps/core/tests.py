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


from django.test import TestCase


from django.test import RequestFactory, SimpleTestCase, override_settings

from apps.core.cron import cron_authorized


class CronAuthorizedTests(SimpleTestCase):
    def setUp(self):
        self.rf = RequestFactory()

    @override_settings(CRON_SECRET="s3cret")
    def test_accepts_header_and_bearer(self):
        self.assertTrue(cron_authorized(self.rf.get("/", HTTP_X_CRON_SECRET="s3cret")))
        self.assertTrue(cron_authorized(self.rf.get("/", HTTP_AUTHORIZATION="Bearer s3cret")))

    @override_settings(CRON_SECRET="s3cret")
    def test_rejects_wrong_or_missing(self):
        self.assertFalse(cron_authorized(self.rf.get("/", HTTP_X_CRON_SECRET="nope")))
        self.assertFalse(cron_authorized(self.rf.get("/")))
        self.assertFalse(cron_authorized(self.rf.get("/", HTTP_X_CRON_SECRET="s3crét")))
        self.assertFalse(cron_authorized(self.rf.get("/?key=s3cret")))

    @override_settings(CRON_SECRET="")
    def test_empty_secret_never_authorizes(self):
        self.assertFalse(cron_authorized(self.rf.get("/", HTTP_X_CRON_SECRET="")))
        self.assertFalse(cron_authorized(self.rf.get("/", HTTP_AUTHORIZATION="Bearer ")))
