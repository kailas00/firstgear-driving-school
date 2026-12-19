from datetime import time, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.crm.intake import intake
from apps.crm.models import Enquiry, TrialRequest, TrialWindow
from apps.crm.trials import OutsideHorizon, TrialFull, available_slots, decline, request_trial


class TrialWindowAndRequestTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.today = timezone.localdate()
        self.owner = User.objects.create_user(
            username="owner_tr",
            password="TestPassword!123",
            email="owner_tr@test.local",
            phone="+919944000001",
            role=User.Role.OWNER,
        )
        self.staff = User.objects.create_user(
            username="staff_tr",
            password="TestPassword!123",
            email="staff_tr@test.local",
            phone="+919944000002",
            role=User.Role.STAFF,
        )
        self.window = TrialWindow.objects.create(
            date=self.today + timedelta(days=1),
            start_time=time(7, 0),
            vehicle_type=TrialWindow.VehicleType.CAR,
            capacity=1,
            is_active=True,
        )

    def test_last_seat_and_release(self):
        target_date = self.today + timedelta(days=1)
        e1, _ = intake(phone="9876510001", name="Lead 1", source=Enquiry.Source.WEBSITE)
        e2, _ = intake(phone="9876510002", name="Lead 2", source=Enquiry.Source.WEBSITE)
        e3, _ = intake(phone="9876510003", name="Lead 3", source=Enquiry.Source.WEBSITE)

        req1 = request_trial(e1, self.window, target_date, actor=self.staff, today=self.today)
        self.assertEqual(req1.status, TrialRequest.Status.REQUESTED)

        with self.assertRaises(TrialFull):
            request_trial(e2, self.window, target_date, actor=self.staff, today=self.today)

        decline(req1, actor=self.staff, reason="Rescheduling")
        req3 = request_trial(e3, self.window, target_date, actor=self.staff, today=self.today)
        self.assertEqual(req3.status, TrialRequest.Status.REQUESTED)

    def test_outside_horizon(self):
        weekday_window = TrialWindow.objects.create(
            weekday=(self.today + timedelta(days=7)).weekday(),
            start_time=time(17, 0),
            vehicle_type=TrialWindow.VehicleType.CAR,
            capacity=2,
            is_active=True,
        )
        e, _ = intake(phone="9876510004", name="Lead Horizon", source=Enquiry.Source.CALL)
        with self.assertRaises(OutsideHorizon):
            request_trial(
                e,
                weekday_window,
                self.today + timedelta(days=7),
                actor=self.staff,
                today=self.today,
            )

    def test_available_slots_weekday_and_date(self):
        TrialWindow.objects.create(
            weekday=self.today.weekday(),
            start_time=time(9, 0),
            vehicle_type=TrialWindow.VehicleType.CAR,
            capacity=2,
            is_active=True,
        )
        slots = available_slots(TrialWindow.VehicleType.CAR, today=self.today)
        dates = {(s["date"], s["start_time"]) for s in slots}
        self.assertIn((self.today.isoformat(), "09:00"), dates)
        self.assertIn(((self.today + timedelta(days=1)).isoformat(), "07:00"), dates)

    def test_trial_windows_write_owner_only(self):
        payload = {
            "weekday": 1,
            "start_time": "11:00:00",
            "vehicle_type": "SCOOTER",
            "capacity": 2,
            "is_active": True,
        }
        self.client.force_authenticate(user=self.staff)
        self.assertEqual(
            self.client.get("/api/crm/trial-windows").status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.post("/api/crm/trial-windows", payload, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(
            self.client.post("/api/crm/trial-windows", payload, format="json").status_code,
            status.HTTP_201_CREATED,
        )
