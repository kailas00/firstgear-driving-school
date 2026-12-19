from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User


class DemoModeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User.objects.create_user(
            username="owner", password="TestPass!12345", role=User.Role.OWNER, phone="+919900000001"
        )

    def test_off_by_default(self):
        self.assertEqual(self.client.get("/api/auth/demo").json(), {"enabled": False})
        res = self.client.post("/api/auth/demo/login", {"role": "OWNER"}, format="json")
        self.assertEqual(res.status_code, 404)

    @override_settings(DEMO_MODE=True)
    def test_login_as_role_when_enabled(self):
        self.assertEqual(self.client.get("/api/auth/demo").json(), {"enabled": True})
        res = self.client.post("/api/auth/demo/login", {"role": "OWNER"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 200)

    @override_settings(DEMO_MODE=True)
    def test_unknown_role_rejected(self):
        res = self.client.post("/api/auth/demo/login", {"role": "ADMIN"}, format="json")
        self.assertEqual(res.status_code, 400)
