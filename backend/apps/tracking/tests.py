from datetime import timedelta

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.fleet.models import Vehicle
from apps.learners.models import Learner
from apps.lessons.models import Lesson
from apps.tracking.models import LocationPing
from apps.tracking.services import estimate_eta_minutes


class EtaCalculationTests(SimpleTestCase):
    def test_eta_for_known_distance(self):
        # ~0.045 deg latitude is ~5.0 km -> at 25 km/h = 12 minutes
        eta = estimate_eta_minutes(18.5000, 73.8500, 18.5450, 73.8500)
        self.assertEqual(eta, 12)


class TrackingApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.inst1 = User.objects.create_user(
            username="trk_inst1",
            password="StrongTestPass!123",
            email="ti1@test.local",
            phone="+919922100001",
            role=User.Role.INSTRUCTOR,
        )
        self.inst2 = User.objects.create_user(
            username="trk_inst2",
            password="StrongTestPass!123",
            email="ti2@test.local",
            phone="+919922100002",
            role=User.Role.INSTRUCTOR,
        )
        self.lrn_user = User.objects.create_user(
            username="trk_lrn",
            password="StrongTestPass!123",
            email="tl@test.local",
            phone="+919922100003",
            role=User.Role.LEARNER,
        )
        self.other_parent = User.objects.create_user(
            username="trk_parent",
            password="StrongTestPass!123",
            email="tp@test.local",
            phone="+919922100004",
            role=User.Role.PARENT,
        )
        self.learner = Learner.objects.create(
            user=self.lrn_user,
            pickup_lat="18.545000",
            pickup_lng="73.850000",
        )
        self.vehicle = Vehicle.objects.create(
            name="Car Trk",
            registration_number="MH12TR0001",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Swift",
            is_dual_control=True,
        )
        now = timezone.now()
        self.lesson = Lesson.objects.create(
            learner=self.learner,
            instructor=self.inst1,
            vehicle=self.vehicle,
            start=now + timedelta(minutes=10),
            end=now + timedelta(minutes=55),
            status=Lesson.Status.SCHEDULED,
        )

    def test_wrong_instructor_403_and_rate_limit_429(self):
        self.client.force_authenticate(user=self.inst2)
        self.assertEqual(
            self.client.post(
                f"/api/tracking/lessons/{self.lesson.id}/ping",
                {"lat": "18.500000", "lng": "73.850000"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.inst1)
        r1 = self.client.post(
            f"/api/tracking/lessons/{self.lesson.id}/ping",
            {"lat": "18.500000", "lng": "73.850000"},
            format="json",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        r2 = self.client.post(
            f"/api/tracking/lessons/{self.lesson.id}/ping",
            {"lat": "18.501000", "lng": "73.850000"},
            format="json",
        )
        self.assertEqual(r2.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

        self.client.force_authenticate(user=self.other_parent)
        self.assertEqual(
            self.client.get(f"/api/tracking/lessons/{self.lesson.id}/latest").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_purge_pings_removes_old_only(self):
        old = LocationPing.objects.create(
            lesson=self.lesson,
            instructor=self.inst1,
            lat="18.500000",
            lng="73.850000",
            recorded_at=timezone.now() - timedelta(hours=30),
        )
        recent = LocationPing.objects.create(
            lesson=self.lesson,
            instructor=self.inst1,
            lat="18.501000",
            lng="73.850000",
            recorded_at=timezone.now(),
        )
        call_command("purge_pings")
        self.assertFalse(LocationPing.objects.filter(pk=old.pk).exists())
        self.assertTrue(LocationPing.objects.filter(pk=recent.pk).exists())
