from datetime import timedelta

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import AuditLog
from apps.learners.models import Learner, ParentLink
from apps.privacy.backends import LockoutAwareModelBackend, lock_key_for_username


class PrivacyAndLockoutTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.password = "StrongTestPass!123"
        self.owner = User.objects.create_user(
            username="priv_owner",
            password=self.password,
            email="po@test.local",
            phone="+919900100001",
            role=User.Role.OWNER,
        )
        self.staff = User.objects.create_user(
            username="priv_staff",
            password=self.password,
            email="ps@test.local",
            phone="+919900100002",
            role=User.Role.STAFF,
        )
        self.mechanic = User.objects.create_user(
            username="priv_mech",
            password=self.password,
            email="pm@test.local",
            phone="+919900100003",
            role=User.Role.MECHANIC,
        )
        self.inst = User.objects.create_user(
            username="priv_inst",
            password=self.password,
            email="pi@test.local",
            phone="+919900100004",
            role=User.Role.INSTRUCTOR,
        )
        self.lrn_user = User.objects.create_user(
            username="priv_lrn",
            password=self.password,
            email="pl@test.local",
            phone="+919876543210",
            role=User.Role.LEARNER,
            first_name="Ananya",
        )
        self.learner = Learner.objects.create(user=self.lrn_user)
        self.linked_parent = User.objects.create_user(
            username="priv_par_ok",
            password=self.password,
            email="ppo@test.local",
            phone="+919900100005",
            role=User.Role.PARENT,
        )
        self.unlinked_parent = User.objects.create_user(
            username="priv_par_bad",
            password=self.password,
            email="ppb@test.local",
            phone="+919900100006",
            role=User.Role.PARENT,
        )
        ParentLink.objects.create(parent=self.linked_parent, learner=self.learner)

    def test_overview_permissions_and_query_budget(self):
        self.client.force_authenticate(user=self.staff)
        with self.assertNumQueries(10):
            res = self.client.get(f"/api/privacy/learners/{self.learner.id}/overview")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.linked_parent)
        self.assertEqual(
            self.client.get(f"/api/privacy/learners/{self.learner.id}/overview").status_code,
            status.HTTP_200_OK,
        )

        for blocked in (self.unlinked_parent, self.inst, self.mechanic):
            self.client.force_authenticate(user=blocked)
            self.assertEqual(
                self.client.get(f"/api/privacy/learners/{self.learner.id}/overview").status_code,
                status.HTTP_403_FORBIDDEN,
            )

    def test_search_normalizes_phone(self):
        self.client.force_authenticate(user=self.staff)
        res = self.client.get("/api/privacy/learners/search?q=98765%2043210")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()), 1)
        self.assertEqual(res.json()[0]["phone"], "+919876543210")

    def test_export_strips_secrets_audits_and_rate_limits(self):
        self.client.force_authenticate(user=self.owner)
        for _ in range(3):
            res = self.client.get(f"/api/privacy/learners/{self.learner.id}/export")
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            self.assertNotIn(b"wrapped_key", res.content)
            self.assertNotIn(b"nonce", res.content)
        self.assertEqual(AuditLog.objects.filter(action="DATA_EXPORT").count(), 3)
        r4 = self.client.get(f"/api/privacy/learners/{self.learner.id}/export")
        self.assertEqual(r4.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_login_lockout_and_reset(self):
        backend = LockoutAwareModelBackend()
        for _ in range(5):
            user_login_failed.send(
                sender=self.__class__,
                credentials={"username": self.lrn_user.username},
                request=None,
            )
        self.assertTrue(AuditLog.objects.filter(action="LOGIN_LOCKED").exists())
        self.assertIsNone(
            backend.authenticate(None, username=self.lrn_user.username, password=self.password)
        )

        # Simulate lock expiry after 15 minutes
        cache.delete(lock_key_for_username(self.lrn_user.username))
        authed = backend.authenticate(
            None,
            username=self.lrn_user.username,
            password=self.password,
        )
        self.assertIsNotNone(authed)
        user_logged_in.send(sender=self.__class__, request=None, user=authed)
        self.assertIsNotNone(
            backend.authenticate(None, username=self.lrn_user.username, password=self.password)
        )
