from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User


class PhoneLoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="riya_kulkarni_1234",
            password="Strong-pass-2026!",
            role=User.Role.LEARNER,
            phone="+919000011111",
        )
        self.client = APIClient()

    def test_mobile_number_logs_in(self):
        res = self.client.post(
            "/api/auth/login",
            {"username": "90000 11111", "password": "Strong-pass-2026!"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.json()["username"], "riya_kulkarni_1234")

    def test_wrong_password_with_mobile_fails(self):
        res = self.client.post(
            "/api/auth/login",
            {"username": "9000011111", "password": "nope-nope-nope"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_username_still_works(self):
        res = self.client.post(
            "/api/auth/login",
            {"username": "riya_kulkarni_1234", "password": "Strong-pass-2026!"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
