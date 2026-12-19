from datetime import date

from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.courses.models import Course

from .models import Enquiry, Learner, ParentLink


class LearnersAndEnquiriesApiTests(TestCase):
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
        self.owner = User.objects.create_user(
            username="owner_m2",
            password="TestPassword!123",
            email="owner_m2@test.local",
            phone="+919911000002",
            role=User.Role.OWNER,
            first_name="Rajesh",
            last_name="Kulkarni",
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
        self.course = Course.objects.create(
            code=Course.Code.CAR_LICENCE,
            name="Car + Licence",
            vehicle_type=Course.VehicleType.CAR,
            price_paise=1050000,
            pricing=Course.Pricing.PER_COURSE,
            lesson_count=20,
            lesson_minutes=45,
            extra_lesson_price_paise=45000,
        )

    def test_learner_gets_403_on_enquiries(self):
        self.client.force_authenticate(user=self.learner_user)
        res = self.client.get("/api/enquiries")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        post_res = self.client.post(
            "/api/enquiries",
            {
                "name": "Test Lead",
                "phone": "+919911000099",
                "source": Enquiry.Source.CALL,
            },
            format="json",
        )
        self.assertEqual(post_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_list_and_create_enquiry(self):
        self.client.force_authenticate(user=self.staff)
        list_res = self.client.get("/api/enquiries")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)

        create_res = self.client.post(
            "/api/enquiries",
            {
                "name": "Priya Kulkarni",
                "phone": "+919911000050",
                "source": Enquiry.Source.WHATSAPP,
                "course_interest": str(self.course.id),
                "has_learner_licence": False,
                "preferred_time": "Morning 7-9 AM",
                "pickup_address": "Baner, Pune",
                "status": Enquiry.Status.NEW,
                "notes": "Wants weekend demo",
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        data = create_res.json()
        self.assertEqual(data["course_interest"], str(self.course.id))
        self.assertEqual(data["course_interest_name"], "Car + Licence")
        self.assertEqual(
            set(data.keys()),
            {
                "id",
                "name",
                "phone",
                "source",
                "course_interest",
                "course_interest_name",
                "has_learner_licence",
                "preferred_time",
                "pickup_address",
                "status",
                "notes",
                "created_at",
            },
        )

    def test_enquiry_allows_null_course_interest(self):
        self.client.force_authenticate(user=self.staff)
        res = self.client.post(
            "/api/enquiries",
            {
                "name": "Walk-in Lead",
                "phone": "+919911000051",
                "source": Enquiry.Source.WALK_IN,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        data = res.json()
        self.assertIsNone(data["course_interest"])
        self.assertIsNone(data["course_interest_name"])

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
