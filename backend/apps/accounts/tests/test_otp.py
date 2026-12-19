import re
from datetime import timedelta
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.accounts.models import OtpChallenge, User
from apps.accounts.otp import MAX_ATTEMPTS, OTP_TTL, issue_code, phone_hint, verify_code


def _extract_code(body: str) -> str:
    match = re.search(r"\b(\d{6})\b", body)
    assert match is not None, f"No 6-digit code in: {body!r}"
    return match.group(1)


class PhoneHintTests(SimpleTestCase):
    def test_phone_hint(self):
        self.assertEqual(phone_hint("+919876543210"), "+91 \u2022\u2022\u2022\u2022\u2022\u20223210")


class OtpServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="otp_learner",
            password="StrongTestPass!123",
            email="otp@test.local",
            phone="+919876543210",
            role=User.Role.LEARNER,
        )

    @patch("apps.accounts.otp.get_sender")
    def test_issue_sends_six_digit_code_and_stores_only_hash(self, mock_get_sender):
        issue_code(self.user, OtpChallenge.Purpose.LOGIN)
        mock_get_sender.return_value.send.assert_called_once()
        sent_to, sent_body = mock_get_sender.return_value.send.call_args.args
        self.assertEqual(sent_to, self.user.phone)
        code = _extract_code(sent_body)
        challenge = OtpChallenge.objects.get(user=self.user)
        self.assertNotIn(code, challenge.code_hash)
        self.assertEqual(len(challenge.code_hash), 64)

    @patch("apps.accounts.otp.get_sender")
    def test_verify_correct_code_once(self, mock_get_sender):
        issue_code(self.user, OtpChallenge.Purpose.LOGIN)
        code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        self.assertTrue(verify_code(self.user, OtpChallenge.Purpose.LOGIN, code))
        self.assertFalse(verify_code(self.user, OtpChallenge.Purpose.LOGIN, code))

    @patch("apps.accounts.otp.get_sender")
    def test_wrong_code_counts_attempts_and_locks_after_five(self, mock_get_sender):
        issue_code(self.user, OtpChallenge.Purpose.LOGIN)
        code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        wrong = "000000" if code != "000000" else "999999"
        for _ in range(MAX_ATTEMPTS):
            self.assertFalse(verify_code(self.user, OtpChallenge.Purpose.LOGIN, wrong))
        self.assertFalse(verify_code(self.user, OtpChallenge.Purpose.LOGIN, code))

    @patch("apps.accounts.otp.get_sender")
    def test_expired_code_refused(self, mock_get_sender):
        issue_code(self.user, OtpChallenge.Purpose.LOGIN)
        code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        OtpChallenge.objects.filter(user=self.user).update(
            expires_at=timezone.now() - OTP_TTL - timedelta(seconds=1)
        )
        self.assertFalse(verify_code(self.user, OtpChallenge.Purpose.LOGIN, code))

    @patch("apps.accounts.otp.get_sender")
    def test_resend_invalidates_old_code(self, mock_get_sender):
        issue_code(self.user, OtpChallenge.Purpose.LOGIN)
        old_code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        issue_code(self.user, OtpChallenge.Purpose.LOGIN)
        new_code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        self.assertFalse(verify_code(self.user, OtpChallenge.Purpose.LOGIN, old_code))
        self.assertTrue(verify_code(self.user, OtpChallenge.Purpose.LOGIN, new_code))

    @patch("apps.accounts.otp.get_sender")
    def test_purposes_do_not_mix(self, mock_get_sender):
        issue_code(self.user, OtpChallenge.Purpose.LOGIN)
        code = _extract_code(mock_get_sender.return_value.send.call_args.args[1])
        self.assertFalse(verify_code(self.user, OtpChallenge.Purpose.STAFF_2FA, code))
