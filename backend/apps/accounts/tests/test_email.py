import re
from unittest import mock

from django.core import mail, signing
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts import emailing
from apps.accounts.models import User

PW = "Strong-pass-2026!"


@override_settings(
    FRONTEND_URL="https://app.example.test",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
)
class EmailPreferenceTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="riya", password=PW, role=User.Role.LEARNER, email="riya@example.com"
        )
        self.client = APIClient()
        self.client.force_login(self.user)

    def patch(self, body):
        return self.client.patch("/api/auth/me/preferences", body, format="json")

    def token_from_outbox(self):
        link = re.search(r"https://app\.example\.test/verify-email\?token=(\S+)", mail.outbox[-1].body)
        return link.group(1)

    def test_me_has_email_fields(self):
        data = self.client.get("/api/auth/me").json()
        self.assertEqual(data["email"], "riya@example.com")
        self.assertTrue(data["email_reminders"])
        self.assertFalse(data["email_verified"])

    def test_preferences_requires_login(self):
        self.assertIn(APIClient().patch("/api/auth/me/preferences", {}, format="json").status_code, (401, 403))

    def test_toggle_reminders_only(self):
        res = self.patch({"email_reminders": False})
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.json()["email_reminders"])
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(self.patch({"email_reminders": "no"}).status_code, 400)

    def test_change_email_lowercases_resets_verified_and_sends_mail(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=True)
        res = self.patch({"email": "  New.Riya@Example.com "})
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()["email"], "new.riya@example.com")
        self.assertFalse(res.json()["email_verified"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["new.riya@example.com"])
        self.assertEqual(mail.outbox[0].subject, "Confirm your email for FirstGear")

    def test_same_email_does_not_reset_or_resend(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=True)
        res = self.patch({"email": "RIYA@example.com"})
        self.assertTrue(res.json()["email_verified"])
        self.assertEqual(len(mail.outbox), 0)

    def test_duplicate_email_refused_case_insensitively(self):
        User.objects.create_user(username="other", password=PW, email="taken@example.com")
        res = self.patch({"email": "TAKEN@example.com"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("detail", res.json())

    def test_invalid_email_refused(self):
        self.assertEqual(self.patch({"email": "not-an-email"}).status_code, 400)

    def test_clear_email(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=True)
        res = self.patch({"email": ""})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["email"], "")
        self.assertFalse(res.json()["email_verified"])
        self.assertEqual(len(mail.outbox), 0)

    def test_resend_needs_email_and_unverified(self):
        User.objects.filter(pk=self.user.pk).update(email="")
        self.assertEqual(self.client.post("/api/auth/email/resend").status_code, 400)
        User.objects.filter(pk=self.user.pk).update(email="riya@example.com", email_verified=True)
        self.assertEqual(self.client.post("/api/auth/email/resend").status_code, 400)

    def test_resend_rate_limited_after_three(self):
        for _ in range(3):
            self.assertEqual(self.client.post("/api/auth/email/resend").status_code, 200)
        res = self.client.post("/api/auth/email/resend")
        self.assertEqual(res.status_code, 429)
        self.assertEqual(len(mail.outbox), 3)

    def test_verify_good_token_needs_no_login(self):
        self.client.post("/api/auth/email/resend")
        res = APIClient().post("/api/auth/email/verify", {"token": self.token_from_outbox()}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)

    def test_verify_expired_token(self):
        token = emailing.make_verify_token(self.user)
        with mock.patch("django.core.signing.time.time", return_value=__import__("time").time() + 4 * 24 * 3600):
            res = APIClient().post("/api/auth/email/verify", {"token": token}, format="json")
        self.assertEqual(res.status_code, 400)
        self.user.refresh_from_db()
        self.assertFalse(self.user.email_verified)

    def test_verify_token_for_old_email_refused_after_change(self):
        old_token = emailing.make_verify_token(self.user)
        self.patch({"email": "changed@example.com"})
        res = APIClient().post("/api/auth/email/verify", {"token": old_token}, format="json")
        self.assertEqual(res.status_code, 400)
        self.user.refresh_from_db()
        self.assertFalse(self.user.email_verified)

    def test_verify_garbage_and_missing_token(self):
        for body in ({"token": "garbage"}, {}, {"token": 5}):
            self.assertEqual(APIClient().post("/api/auth/email/verify", body, format="json").status_code, 400)

    def test_register_with_email_sends_verification(self):
        res = APIClient().post(
            "/api/auth/register",
            {"full_name": "Sam Roy", "username": "sam_roy", "password": "Strong-pass-2026!", "email": "Sam@Example.com"},
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.assertFalse(res.json()["email_verified"])
        self.assertEqual(mail.outbox[-1].to, ["sam@example.com"])

    def test_register_without_email_sends_nothing(self):
        res = APIClient().post(
            "/api/auth/register",
            {"full_name": "Sam Roy", "username": "sam_roy", "password": "Strong-pass-2026!"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(mail.outbox), 0)


@override_settings(
    GOOGLE_CLIENT_ID="test-client.apps.googleusercontent.com",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class GoogleVerifiedTests(TestCase):
    def post(self, **info):
        resp = mock.Mock(status_code=200)
        resp.json.return_value = {"aud": "test-client.apps.googleusercontent.com", "email_verified": "true", **info}
        with mock.patch("requests.get", return_value=resp):
            return self.client.post("/api/auth/google/login", {"credential": "t"}, content_type="application/json")

    def test_new_google_user_is_verified(self):
        res = self.post(email="g.user@gmail.com", name="G User")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["email_verified"])
        self.assertTrue(User.objects.get(email="g.user@gmail.com").email_verified)

    def test_existing_learner_becomes_verified(self):
        u = User.objects.create_user(username="old", password=PW, role=User.Role.LEARNER, email="Old@Gmail.com")
        res = self.post(email="old@gmail.com")
        self.assertEqual(res.status_code, 200)
        u.refresh_from_db()
        self.assertTrue(u.email_verified)
        self.assertEqual(u.email, "old@gmail.com")


class PasswordResetByEmailTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="pw", password=PW, role=User.Role.LEARNER, email="pw@example.com", email_verified=True
        )

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_reset_flow_and_link_is_single_use(self):
        c = APIClient()
        self.assertEqual(c.post("/api/auth/password-reset/start", {"email": "PW@example.com"}, format="json").status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        token = re.search(r"token=(\S+)", mail.outbox[0].body).group(1)
        new = "Brand-new-pass-77!"
        res = c.post("/api/auth/password-reset/confirm", {"token": token, "new_password": new}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new))
        again = c.post("/api/auth/password-reset/confirm", {"token": token, "new_password": "Another-pass-88!"}, format="json")
        self.assertEqual(again.status_code, 400)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_unknown_or_unverified_email_gets_same_answer_and_no_mail(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=False)
        c = APIClient()
        a = c.post("/api/auth/password-reset/start", {"email": "pw@example.com"}, format="json")
        b = c.post("/api/auth/password-reset/start", {"email": "nobody@example.com"}, format="json")
        self.assertEqual(a.json(), b.json())
        self.assertEqual(len(mail.outbox), 0)

    def test_garbage_token(self):
        res = APIClient().post("/api/auth/password-reset/confirm", {"token": "x", "new_password": "Brand-new-pass-77!"}, format="json")
        self.assertEqual(res.status_code, 400)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class EmailVisibilityTests(TestCase):
    def setUp(self):
        from apps.learners.models import Learner

        self.learner_user = User.objects.create_user(
            username="lrn", password=PW, role=User.Role.LEARNER, email="lrn@example.com"
        )
        self.learner = Learner.objects.create(user=self.learner_user, profile_complete=True)
        self.other = User.objects.create_user(
            username="lrn2", password=PW, role=User.Role.LEARNER, email="secret2@example.com"
        )
        self.other_learner = Learner.objects.create(user=self.other, profile_complete=True)
        self.staff = User.objects.create_user(username="stf", password=PW, role=User.Role.STAFF)

    def overview(self, viewer, learner):
        c = APIClient()
        c.force_login(viewer)
        return c.get(f"/api/privacy/learners/{learner.id}/overview")

    def test_staff_overview_includes_email(self):
        res = self.overview(self.staff, self.learner)
        self.assertEqual(res.status_code, 200, res.content)
        profile = res.json()["profile"]
        self.assertEqual(profile["email"], "lrn@example.com")
        self.assertIn("email_reminders", profile)
        self.assertIn("email_verified", profile)

    def test_learner_own_overview_has_no_email_and_cannot_read_others(self):
        res = self.overview(self.learner_user, self.learner)
        self.assertNotIn("email", res.json()["profile"])
        other = self.other_learner
        self.assertEqual(self.overview(self.learner_user, other).status_code, 403)
        self.assertNotIn("secret2@example.com", self.overview(self.learner_user, other).content.decode())

    def test_learner_cannot_open_team_list(self):
        c = APIClient()
        c.force_login(self.learner_user)
        res = c.get("/api/team")
        self.assertIn(res.status_code, (403, 401))
        self.assertNotIn("secret2@example.com", res.content.decode())
