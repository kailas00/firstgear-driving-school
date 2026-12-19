import re
from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import OtpChallenge, User
from apps.accounts.otp import issue_code

STAFF_NO_PHONE_MSG = "Ask the owner to add your phone number."
VERIFY_FAIL_MSG = "Invalid or expired code."


def _extract_code(body: str) -> str:
    match = re.search(r"\b(\d{6})\b", body)
    assert match is not None, f"No 6-digit code in: {body!r}"
    return match.group(1)


@override_settings(STAFF_WHATSAPP_2FA=True)
class Staff2FaTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=False)
        self.password = "StrongTestPass!123"
        self.staff = User.objects.create_user(
            username="staff_2fa",
            password=self.password,
            email="staff_2fa@test.local",
            phone="+919876543220",
            role=User.Role.STAFF,
        )
        self.staff_no_phone = User.objects.create_user(
            username="staff_nophone",
            password=self.password,
            email="staff_nophone@test.local",
            phone=None,
            role=User.Role.STAFF,
        )
        self.learner = User.objects.create_user(
            username="learner_2fa",
            password=self.password,
            email="learner_2fa@test.local",
            phone="+919876543221",
            role=User.Role.LEARNER,
        )

    @patch("apps.accounts.otp.get_sender")
    def test_staff_password_then_code_signs_in(self, mock_get_sender):
        res = self.client.post(
            "/api/auth/login",
            {"username": self.staff.username, "password": self.password},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.json()["otp_required"])
        self.assertEqual(res.json()["phone_hint"], "+91 \u2022\u2022\u2022\u2022\u2022\u20223220")
        self.assertEqual(self.client.get("/api/auth/me").status_code, status.HTTP_403_FORBIDDEN)

        code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        v = self.client.post(
            "/api/auth/otp/verify-2fa",
            {"code": code},
            format="json",
        )
        self.assertEqual(v.status_code, status.HTTP_200_OK)
        self.assertEqual(v.json()["username"], self.staff.username)
        self.assertEqual(self.client.get("/api/auth/me").status_code, status.HTTP_200_OK)

    @override_settings(STAFF_WHATSAPP_2FA=False)
    def test_switch_off_keeps_plain_password_login(self):
        res = self.client.post(
            "/api/auth/login",
            {"username": self.staff.username, "password": self.password},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["username"], self.staff.username)
        self.assertEqual(self.client.get("/api/auth/me").status_code, status.HTTP_200_OK)

    def test_learner_unaffected_by_switch(self):
        res = self.client.post(
            "/api/auth/login",
            {"username": self.learner.username, "password": self.password},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["username"], self.learner.username)

    def test_staff_without_phone_refused(self):
        res = self.client.post(
            "/api/auth/login",
            {"username": self.staff_no_phone.username, "password": self.password},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.json(), {"detail": STAFF_NO_PHONE_MSG})
        self.assertEqual(self.client.get("/api/auth/me").status_code, status.HTTP_403_FORBIDDEN)

    def test_verify_2fa_without_pending_400(self):
        res = self.client.post(
            "/api/auth/otp/verify-2fa",
            {"code": "123456"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.json(), {"detail": VERIFY_FAIL_MSG})

    @patch("apps.accounts.otp.get_sender")
    def test_pending_older_than_five_minutes_refused(self, mock_get_sender):
        self.client.post(
            "/api/auth/login",
            {"username": self.staff.username, "password": self.password},
            format="json",
        )
        code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        future = timezone.now() + timedelta(minutes=6)
        with patch("django.utils.timezone.now", return_value=future):
            res = self.client.post(
                "/api/auth/otp/verify-2fa",
                {"code": code},
                format="json",
            )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.json(), {"detail": VERIFY_FAIL_MSG})

    @patch("apps.accounts.otp.get_sender")
    def test_login_code_not_accepted_for_2fa(self, mock_get_sender):
        self.client.post(
            "/api/auth/login",
            {"username": self.staff.username, "password": self.password},
            format="json",
        )
        # Issue a separate LOGIN-purpose code for the same user
        issue_code(self.staff, OtpChallenge.Purpose.LOGIN)
        login_code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        res = self.client.post(
            "/api/auth/otp/verify-2fa",
            {"code": login_code},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.json(), {"detail": VERIFY_FAIL_MSG})
