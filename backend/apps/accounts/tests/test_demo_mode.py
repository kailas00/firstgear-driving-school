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


class SecurityFollowUpTests(TestCase):
    def test_invited_placeholder_parent_gives_way_to_real_signup(self):
        from apps.accounts.models import User
        from apps.accounts.signup import _is_placeholder_parent, _phone_taken

        p = User.objects.create(username="inv_parent", phone="+919999900011", role=User.Role.PARENT)
        p.set_unusable_password()
        p.save()
        self.assertTrue(_is_placeholder_parent("+919999900011"))
        self.assertFalse(_phone_taken("+919999900011"))

    def test_used_parent_account_is_not_taken_over(self):
        from apps.accounts.models import User
        from apps.accounts.signup import _phone_taken
        from django.utils import timezone

        p = User.objects.create(
            username="real_parent", phone="+919999900012", role=User.Role.PARENT, last_login=timezone.now()
        )
        p.set_unusable_password()
        p.save()
        self.assertTrue(_phone_taken("+919999900012"))

    def test_parent_and_instructor_cannot_cancel_lessons(self):
        import uuid

        from rest_framework.test import APIClient

        for role in (User.Role.PARENT, User.Role.INSTRUCTOR):
            u = User.objects.create_user(username=f"c_{role}", password="x-Strong-pass-1", role=role)
            c = APIClient()
            c.force_login(u)
            r = c.post(f"/api/lessons/{uuid.uuid4()}/cancel")
            self.assertEqual(r.status_code, 403, role)
