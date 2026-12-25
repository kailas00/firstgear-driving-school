from datetime import time, timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import InstructorProfile, User
from apps.crm.intake import intake
from apps.crm.models import Enquiry, TrialRequest, TrialWindow
from apps.crm.trials import InvalidAssignment, SlotTaken, confirm, request_trial
from apps.fleet.models import Vehicle
from apps.lessons.models import Lesson


class TrialConfirmTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.today = timezone.localdate()
        self.staff = User.objects.create_user(
            username="staff_tc",
            password="TestPassword!123",
            email="staff_tc@test.local",
            phone="+919955000001",
            role=User.Role.STAFF,
        )
        self.inst1 = User.objects.create_user(
            username="inst1_tc",
            password="TestPassword!123",
            email="inst1_tc@test.local",
            phone="+919955000002",
            role=User.Role.INSTRUCTOR,
        )
        InstructorProfile.objects.create(user=self.inst1, teaches_car=True)
        self.inst2 = User.objects.create_user(
            username="inst2_tc",
            password="TestPassword!123",
            email="inst2_tc@test.local",
            phone="+919955000003",
            role=User.Role.INSTRUCTOR,
        )
        InstructorProfile.objects.create(user=self.inst2, teaches_car=True)
        self.car = Vehicle.objects.create(
            name="Car TC",
            registration_number="MH12TC0001",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Swift",
            is_dual_control=True,
        )
        self.scooter = Vehicle.objects.create(
            name="Scooter TC",
            registration_number="MH12TC0002",
            vehicle_type=Vehicle.VehicleType.SCOOTER,
            make_model="Activa",
            is_dual_control=False,
        )
        self.window_today = TrialWindow.objects.create(
            date=self.today,
            start_time=time(10, 0),
            vehicle_type=TrialWindow.VehicleType.CAR,
            capacity=2,
        )
        self.window_tomorrow = TrialWindow.objects.create(
            date=self.today + timedelta(days=1),
            start_time=time(10, 0),
            vehicle_type=TrialWindow.VehicleType.CAR,
            capacity=2,
        )

    def test_confirm_creates_trial_lesson_and_sends(self):
        e, _ = intake(phone="9876520001", name="Trial Confirm", source=Enquiry.Source.WEBSITE)
        e.contact.email = "visitor@example.com"
        e.contact.save()
        req = request_trial(e, self.window_today, self.today, actor=self.staff, today=self.today)

        with patch("apps.crm.trials.notify_contact") as mock_send:
            with self.captureOnCommitCallbacks(execute=True):
                lesson = confirm(req, instructor=self.inst1, vehicle=self.car, actor=self.staff)

        self.assertEqual(lesson.kind, Lesson.Kind.TRIAL)
        self.assertEqual(lesson.enquiry_id, e.id)
        req.refresh_from_db()
        e.refresh_from_db()
        self.assertEqual(req.status, TrialRequest.Status.CONFIRMED)
        self.assertEqual(e.status, Enquiry.Status.TRIAL_BOOKED)
        mock_send.assert_called_once()

    def test_confirm_same_vehicle_same_time_is_slot_taken(self):
        e1, _ = intake(phone="9876520011", name="Clash One", source=Enquiry.Source.CALL)
        e2, _ = intake(phone="9876520012", name="Clash Two", source=Enquiry.Source.CALL)
        r1 = request_trial(e1, self.window_today, self.today, actor=self.staff, today=self.today)
        r2 = request_trial(e2, self.window_today, self.today, actor=self.staff, today=self.today)
        confirm(r1, instructor=self.inst1, vehicle=self.car, actor=self.staff)
        with self.assertRaises(SlotTaken):
            confirm(r2, instructor=self.inst2, vehicle=self.car, actor=self.staff)
        r2.refresh_from_db()
        self.assertEqual(r2.status, TrialRequest.Status.REQUESTED)

    def test_confirm_endpoint_returns_409_when_slot_taken(self):
        e1, _ = intake(phone="9876520013", name="Api One", source=Enquiry.Source.CALL)
        e2, _ = intake(phone="9876520014", name="Api Two", source=Enquiry.Source.CALL)
        r1 = request_trial(e1, self.window_today, self.today, actor=self.staff, today=self.today)
        r2 = request_trial(e2, self.window_today, self.today, actor=self.staff, today=self.today)
        confirm(r1, instructor=self.inst1, vehicle=self.car, actor=self.staff)
        self.client.force_authenticate(user=self.staff)
        res = self.client.post(
            f"/api/crm/trial-requests/{r2.id}/confirm",
            {"instructor_id": str(self.inst2.id), "vehicle_id": str(self.car.id)},
            format="json",
        )
        self.assertEqual(res.status_code, 409)
        self.assertIn("already has a lesson", res.json()["detail"])

    def test_confirm_rejects_wrong_vehicle_type(self):
        e, _ = intake(phone="9876520002", name="Wrong Vehicle", source=Enquiry.Source.WEBSITE)
        req = request_trial(e, self.window_today, self.today, actor=self.staff, today=self.today)
        with self.assertRaises(InvalidAssignment):
            confirm(req, instructor=self.inst1, vehicle=self.scooter, actor=self.staff)

    def test_my_trials_only_own(self):
        e1, _ = intake(phone="9876520003", name="Lead One", source=Enquiry.Source.CALL)
        e2, _ = intake(phone="9876520004", name="Lead Two", source=Enquiry.Source.CALL)
        r1 = request_trial(e1, self.window_today, self.today, actor=self.staff, today=self.today)
        r2 = request_trial(e2, self.window_today, self.today, actor=self.staff, today=self.today)
        second_car = Vehicle.objects.create(
            name="Car TC 2",
            registration_number="MH12TC0003",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Swift",
            is_dual_control=True,
        )
        confirm(r1, instructor=self.inst1, vehicle=self.car, actor=self.staff)
        confirm(r2, instructor=self.inst2, vehicle=second_car, actor=self.staff)

        self.client.force_authenticate(user=self.inst1)
        data = self.client.get("/api/crm/my-trials").json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["learner_name"], "Lead One")

    def test_phone_hidden_unless_today(self):
        e_today, _ = intake(phone="9876520005", name="Today Lead", source=Enquiry.Source.CALL)
        e_tmrw, _ = intake(phone="9876520006", name="Tomorrow Lead", source=Enquiry.Source.CALL)
        rt = request_trial(e_today, self.window_today, self.today, actor=self.staff, today=self.today)
        rm = request_trial(
            e_tmrw,
            self.window_tomorrow,
            self.today + timedelta(days=1),
            actor=self.staff,
            today=self.today,
        )
        confirm(rt, instructor=self.inst1, vehicle=self.car, actor=self.staff)
        confirm(rm, instructor=self.inst1, vehicle=self.car, actor=self.staff)

        self.client.force_authenticate(user=self.inst1)
        data = self.client.get("/api/crm/my-trials").json()
        by_name = {item["learner_name"]: item for item in data}
        self.assertEqual(by_name["Today Lead"]["phone"], "+919876520005")
        self.assertIsNone(by_name["Tomorrow Lead"]["phone"])

    def test_mark_done_by_other_instructor_403(self):
        e, _ = intake(phone="9876520007", name="Verdict Lead", source=Enquiry.Source.CALL)
        req = request_trial(e, self.window_today, self.today, actor=self.staff, today=self.today)
        lesson = confirm(req, instructor=self.inst1, vehicle=self.car, actor=self.staff)

        self.client.force_authenticate(user=self.inst2)
        res = self.client.post(
            f"/api/crm/my-trials/{lesson.id}/done",
            {"verdict": "READY_TO_ENROL", "note": "Great"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
