from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.fleet.models import Vehicle
from apps.fleet.services import detect_breakdown_media, trace_fine_driver
from apps.learners.models import Learner
from apps.lessons.models import Lesson


class BreakdownMediaTests(SimpleTestCase):
    def test_jpg_that_is_pdf_rejected(self):
        self.assertIsNone(detect_breakdown_media(b"%PDF-1.4 fake image"))
        self.assertEqual(detect_breakdown_media(b"\xff\xd8\xff\xe0jpg")[0], "IMAGE")
        self.assertEqual(detect_breakdown_media(b"\x89PNG\r\n\x1a\n")[0], "IMAGE")
        self.assertEqual(detect_breakdown_media(b"\x00\x00\x00\x18ftypmp42")[0], "VIDEO")


class FleetOpsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.instructor = User.objects.create_user(
            username="ops_inst",
            password="StrongTestPass!123",
            email="oi@test.local",
            phone="+919955100001",
            role=User.Role.INSTRUCTOR,
        )
        self.learner_user = User.objects.create_user(
            username="ops_lrn",
            password="StrongTestPass!123",
            email="ol@test.local",
            phone="+919955100002",
            role=User.Role.LEARNER,
        )
        self.learner = Learner.objects.create(user=self.learner_user)
        self.vehicle = Vehicle.objects.create(
            name="Car Ops",
            registration_number="MH12OP0001",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Swift",
            is_dual_control=True,
        )

    def test_learner_cannot_report_breakdown(self):
        self.client.force_authenticate(user=self.learner_user)
        res = self.client.post(
            "/api/fleet/breakdowns",
            {"vehicle": str(self.vehicle.id), "description": "Flat tyre"},
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_breakdown_marks_unavailable_and_lists_affected_lessons(self):
        future_start = timezone.now() + timedelta(hours=3)
        Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=future_start,
            end=future_start + timedelta(minutes=45),
            status=Lesson.Status.SCHEDULED,
        )
        self.client.force_authenticate(user=self.instructor)
        fake_pdf = SimpleUploadedFile("bad.jpg", b"%PDF-1.4", content_type="image/jpeg")
        bad = self.client.post(
            "/api/fleet/breakdowns",
            {"vehicle": str(self.vehicle.id), "description": "Engine stall", "file": fake_pdf},
            format="multipart",
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        res = self.client.post(
            "/api/fleet/breakdowns",
            {"vehicle": str(self.vehicle.id), "description": "Engine stall"},
            format="multipart",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(res.json()["affected_lessons"]), 1)
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.status, Vehicle.Status.BROKEN_DOWN)

    def test_fine_traces_driver_or_none(self):
        start = timezone.now() - timedelta(hours=2)
        Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=start,
            end=start + timedelta(minutes=45),
            status=Lesson.Status.COMPLETED,
        )
        driver, learner, summary = trace_fine_driver(self.vehicle, start + timedelta(minutes=10))
        self.assertEqual(driver.id, self.instructor.id)
        self.assertEqual(learner.id, self.learner.id)
        self.assertIn("Driver at the time:", summary)

        d2, l2, s2 = trace_fine_driver(self.vehicle, start + timedelta(hours=1))
        self.assertIsNone(d2)
        self.assertIsNone(l2)
        self.assertEqual(s2, "No lesson at that time")
