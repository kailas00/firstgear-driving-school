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
