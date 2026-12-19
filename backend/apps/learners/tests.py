from datetime import date

from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User

from .models import Learner, ParentLink


class LearnersApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            username="staff_m2",
            password="TestPassword!123",
            email="staff_m2@test.local",
            phone="+919911000001",
            role=User.Role.STAFF,
            first_name="Sneha",
            last_name="Joshi",
        )
        self.learner_user = User.objects.create_user(
            username="learner_m2",
            password="TestPassword!123",
            email="learner_m2@test.local",
            phone="+919911000003",
            role=User.Role.LEARNER,
            first_name="Aarav",
            last_name="Desai",
        )
        self.parent_user = User.objects.create_user(
            username="parent_m2",
            password="TestPassword!123",
            email="parent_m2@test.local",
            phone="+919911000004",
            role=User.Role.PARENT,
            first_name="Meera",
            last_name="Desai",
        )
        self.learner = Learner.objects.create(
            user=self.learner_user,
            date_of_birth=date(2004, 3, 14),
            pickup_address="Deccan Gymkhana, Pune",
            prefers_female_instructor=False,
        )

    def test_learners_endpoint_fields_and_read_only(self):
        self.client.force_authenticate(user=self.staff)
        res = self.client.get("/api/learners")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        items = res.json()["results"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["username"], "learner_m2")
        self.assertEqual(items[0]["full_name"], "Aarav Desai")
        self.assertEqual(items[0]["phone"], "+919911000003")
        self.assertEqual(
            set(items[0].keys()),
            {
                "id",
                "username",
                "full_name",
                "phone",
                "date_of_birth",
                "pickup_address",
                "prefers_female_instructor",
            },
        )

        post_res = self.client.post("/api/learners", {}, format="json")
        self.assertEqual(post_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        self.client.force_authenticate(user=self.learner_user)
        forbidden_res = self.client.get("/api/learners")
        self.assertEqual(forbidden_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_parent_link_rejected(self):
        ParentLink.objects.create(parent=self.parent_user, learner=self.learner)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ParentLink.objects.create(parent=self.parent_user, learner=self.learner)
