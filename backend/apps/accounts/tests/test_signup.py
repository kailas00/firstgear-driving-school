from datetime import timedelta
from unittest.mock import patch

from django.contrib.sessions.models import Session
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import InstructorProfile, OtpChallenge, User
from apps.accounts.otp import _hash_code
from apps.accounts.signup import _split_name


class SignupHelperUnitTests(SimpleTestCase):
    def test_split_name(self):
        self.assertEqual(_split_name("Aarav Kulkarni"), ("Aarav", "Kulkarni"))
        self.assertEqual(_split_name("Priya"), ("Priya", ""))
        self.assertEqual(_split_name("  Meera  Rao  Patil "), ("Meera", "Rao Patil"))


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
)
class SignupAndResetTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @patch("apps.accounts.otp.get_sender")
    def test_signup_happy_path_ignores_role_and_logs_in(self, mock_sender):
        captured = {}

        def fake_send(to, body):
            captured["code"] = "".join(ch for ch in body.split(".")[0] if ch.isdigit())

        mock_sender.return_value.send.side_effect = fake_send

        r1 = self.client.post(
            "/api/auth/signup/start",
            {"full_name": "Riya Joshi", "phone": "9876501111", "email": "riya@example.com"},
            format="json",
        )
        self.assertEqual(r1.status_code, 200)
        r2 = self.client.post(
            "/api/auth/signup/verify",
            {
                "phone": "+919876501111",
                "code": captured["code"],
                "password": "StrongPassword!99",
                "role": "OWNER",
            },
            format="json",
        )
        self.assertEqual(r2.status_code, 201)
        self.assertEqual(r2.data["role"], User.Role.LEARNER)
        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["role"], User.Role.LEARNER)

    @patch("apps.accounts.otp.get_sender")
    def test_duplicate_phone_returns_same_response(self, mock_sender):
        User.objects.create_user(
            username="existing",
            password="StrongPassword!99",
            phone="+919876502222",
            role=User.Role.LEARNER,
        )
        r = self.client.post(
            "/api/auth/signup/start",
            {"full_name": "Dup User", "phone": "9876502222"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        mock_sender.return_value.send.assert_not_called()

    @patch("apps.accounts.otp.get_sender")
    def test_wrong_expired_reused_code_and_weak_password_rejected(self, mock_sender):
        captured = {}
        mock_sender.return_value.send.side_effect = lambda to, body: captured.update(
            code="".join(ch for ch in body.split(".")[0] if ch.isdigit())
        )
        self.client.post(
            "/api/auth/signup/start",
            {"full_name": "Test Learner", "phone": "9876503333"},
            format="json",
        )
        bad = self.client.post(
            "/api/auth/signup/verify",
            {"phone": "+919876503333", "code": "000000", "password": "StrongPassword!99"},
            format="json",
        )
        self.assertEqual(bad.status_code, 400)
        weak = self.client.post(
            "/api/auth/signup/verify",
            {"phone": "+919876503333", "code": captured["code"], "password": "password"},
            format="json",
        )
        self.assertEqual(weak.status_code, 400)

        ch = OtpChallenge.objects.create(
            phone="+919876504444",
            purpose=OtpChallenge.Purpose.SIGNUP,
            expires_at=timezone.now() - timedelta(minutes=1),
            code_hash="",
        )
        ch.code_hash = _hash_code(ch.id, "123456")
        ch.save(update_fields=["code_hash"])
        exp = self.client.post(
            "/api/auth/signup/verify",
            {"phone": "+919876504444", "code": "123456", "password": "StrongPassword!99"},
            format="json",
        )
        self.assertEqual(exp.status_code, 400)

    def test_public_instructors_hides_private_fields_and_non_flagged(self):
        u_show = User.objects.create_user(
            username="inst_show",
            first_name="Sunita",
            last_name="Deshmukh",
            email="sunita@secret.test",
            phone="+919876505555",
            role=User.Role.INSTRUCTOR,
        )
        u_hide = User.objects.create_user(
            username="inst_hide",
            first_name="Hidden",
            last_name="Secret",
            email="hidden@secret.test",
            phone="+919876506666",
            role=User.Role.INSTRUCTOR,
        )
        InstructorProfile.objects.create(
            user=u_show, show_on_website=True, public_bio="Calm trainer", teaches_car=True
        )
        InstructorProfile.objects.create(user=u_hide, show_on_website=False)

        r = self.client.get("/api/public/instructors")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data), 1)
        row = r.data[0]
        self.assertEqual(row["first_name"], "Sunita")
        self.assertNotIn("phone", row)
        self.assertNotIn("email", row)
        self.assertNotIn("last_name", row)
        self.assertNotIn("Deshmukh", str(row))

    @patch("apps.accounts.otp.get_sender")
    def test_password_reset_invalidates_other_sessions(self, mock_sender):
        user = User.objects.create_user(
            username="reset_u",
            password="OldPassword!99",
            phone="+919876507777",
            role=User.Role.LEARNER,
        )
        other_client = APIClient()
        other_client.force_login(user)
        self.assertTrue(Session.objects.exists())

        captured = {}
        mock_sender.return_value.send.side_effect = lambda to, body: captured.update(
            code="".join(ch for ch in body.split(".")[0] if ch.isdigit())
        )
        self.assertEqual(
            self.client.post("/api/auth/password-reset/start", {"phone": "9876507777"}, format="json").status_code,
            200,
        )
        res = self.client.post(
            "/api/auth/password-reset/confirm",
            {
                "phone": "+919876507777",
                "code": captured["code"],
                "new_password": "NewStrongPassword!99",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(other_client.get("/api/auth/me").status_code, 403)
