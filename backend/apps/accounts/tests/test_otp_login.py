import re
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.notifications.senders import SendError

REQUEST_OK_MSG = "If this number is registered, we've sent a code."
VERIFY_FAIL_MSG = "Invalid or expired code."
SENDER_DOWN_MSG = "WhatsApp is unavailable right now. Please sign in with your password."


def _extract_code(body: str) -> str:
    match = re.search(r"\b(\d{6})\b", body)
    assert match is not None, f"No 6-digit code in: {body!r}"
    return match.group(1)


class OtpLoginApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=False)
        self.password = "StrongTestPass!123"
        self.learner = User.objects.create_user(
            username="wa_learner",
            password=self.password,
            email="wa_learner@test.local",
            phone="+919876543210",
            role=User.Role.LEARNER,
        )
        self.staff = User.objects.create_user(
            username="wa_staff",
            password=self.password,
            email="wa_staff@test.local",
            phone="+919876543211",
            role=User.Role.STAFF,
        )
        self.owner = User.objects.create_user(
            username="wa_owner",
            password=self.password,
            email="wa_owner@test.local",
            phone="+919876543212",
            role=User.Role.OWNER,
        )
        self.inactive = User.objects.create_user(
            username="wa_inactive",
            password=self.password,
            email="wa_inactive@test.local",
            phone="+919876543213",
            role=User.Role.LEARNER,
            is_active=False,
        )

    @patch("apps.accounts.otp.get_sender")
    def test_learner_gets_code_and_signs_in(self, mock_get_sender):
        req_res = self.client.post(
            "/api/auth/otp/request",
            {"phone": "+919876543210"},
            format="json",
        )
        self.assertEqual(req_res.status_code, status.HTTP_200_OK)
        self.assertEqual(req_res.json(), {"detail": REQUEST_OK_MSG})
        code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])

        verify_res = self.client.post(
            "/api/auth/otp/verify",
            {"phone": "+919876543210", "code": code},
            format="json",
        )
        self.assertEqual(verify_res.status_code, status.HTTP_200_OK)
        self.assertEqual(verify_res.json()["username"], self.learner.username)

        me_res = self.client.get("/api/auth/me")
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.json()["username"], self.learner.username)

    @patch("apps.accounts.otp.get_sender")
    def test_unknown_number_same_answer_and_nothing_sent(self, mock_get_sender):
        known = self.client.post(
            "/api/auth/otp/request",
            {"phone": "+919876543210"},
            format="json",
        )
        mock_get_sender.return_value.send.reset_mock()
        unknown = self.client.post(
            "/api/auth/otp/request",
            {"phone": "+919876599999"},
            format="json",
        )
        self.assertEqual(known.status_code, unknown.status_code)
        self.assertEqual(known.json(), unknown.json())
        mock_get_sender.return_value.send.assert_not_called()

    @patch("apps.accounts.otp.get_sender")
    def test_staff_and_owner_get_no_code(self, mock_get_sender):
        for phone in (self.staff.phone, self.owner.phone):
            res = self.client.post(
                "/api/auth/otp/request",
                {"phone": phone},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            self.assertEqual(res.json(), {"detail": REQUEST_OK_MSG})
        mock_get_sender.return_value.send.assert_not_called()

    @patch("apps.accounts.otp.get_sender")
    def test_phone_formats_match(self, mock_get_sender):
        for raw in ("98765 43210", "+91 98765-43210", "09876543210"):
            cache.clear()
            mock_get_sender.return_value.send.reset_mock()
            res = self.client.post(
                "/api/auth/otp/request",
                {"phone": raw},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            mock_get_sender.return_value.send.assert_called_once()

    @patch("apps.accounts.otp.get_sender")
    def test_inactive_user_gets_nothing(self, mock_get_sender):
        res = self.client.post(
            "/api/auth/otp/request",
            {"phone": self.inactive.phone},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json(), {"detail": REQUEST_OK_MSG})
        mock_get_sender.return_value.send.assert_not_called()

        verify = self.client.post(
            "/api/auth/otp/verify",
            {"phone": self.inactive.phone, "code": "123456"},
            format="json",
        )
        self.assertEqual(verify.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(verify.json(), {"detail": VERIFY_FAIL_MSG})

    @patch("apps.accounts.otp.get_sender")
    def test_sender_down_returns_503_and_password_still_works(self, mock_get_sender):
        mock_get_sender.return_value.send.side_effect = SendError("down")
        res = self.client.post(
            "/api/auth/otp/request",
            {"phone": self.learner.phone},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(res.json(), {"detail": SENDER_DOWN_MSG})

        pw_res = self.client.post(
            "/api/auth/login",
            {"username": self.learner.username, "password": self.password},
            format="json",
        )
        self.assertEqual(pw_res.status_code, status.HTTP_200_OK)

    @patch("apps.accounts.otp.get_sender")
    def test_fourth_request_in_15_minutes_is_429(self, mock_get_sender):
        for i in range(3):
            res = self.client.post(
                "/api/auth/otp/request",
                {"phone": self.learner.phone},
                format="json",
                REMOTE_ADDR=f"203.0.113.5{i}",
            )
            self.assertEqual(res.status_code, status.HTTP_200_OK)

        r4 = self.client.post(
            "/api/auth/otp/request",
            {"phone": self.learner.phone},
            format="json",
            REMOTE_ADDR="203.0.113.59",
        )
        self.assertEqual(r4.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    @patch("apps.accounts.otp.get_sender")
    def test_wrong_code_400_with_copy(self, mock_get_sender):
        self.client.post(
            "/api/auth/otp/request",
            {"phone": self.learner.phone},
            format="json",
        )
        code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        wrong = "000000" if code != "000000" else "999999"
        res = self.client.post(
            "/api/auth/otp/verify",
            {"phone": self.learner.phone, "code": wrong},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.json(), {"detail": VERIFY_FAIL_MSG})
