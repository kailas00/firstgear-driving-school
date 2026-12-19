from django.test import TestCase

from apps.accounts.models import User


class TeamOwnerProtectionTests(TestCase):
    def test_owner_cannot_change_another_owners_password_or_status(self):
        from rest_framework.test import APIClient

        a = User.objects.create_user(username="own_a", password="Original-Pass-123", role=User.Role.OWNER,
                                     phone="+919944100001")
        b = User.objects.create_user(username="own_b", password="Original-Pass-123", role=User.Role.OWNER,
                                     phone="+919944100002")
        c = APIClient()
        c.force_authenticate(user=a)
        res = c.patch(f"/api/team/{b.id}", {"password": "Taken-Over-Pass-999", "is_active": False}, format="json")
        self.assertEqual(res.status_code, 404)
        b.refresh_from_db()
        self.assertTrue(b.check_password("Original-Pass-123"))
        self.assertTrue(b.is_active)
