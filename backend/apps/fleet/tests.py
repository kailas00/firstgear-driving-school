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


class SmartBreakdownTests(TestCase):
    """A breakdown report moves lessons by itself; staff only see what can't be placed."""

    def setUp(self):
        from apps.accounts.models import InstructorProfile

        self.client = APIClient()
        self.inst = User.objects.create_user(
            username="sm_inst", password="StrongTestPass!123", phone="+919955200001",
            role=User.Role.INSTRUCTOR,
        )
        InstructorProfile.objects.create(user=self.inst, teaches_car=True)
        self.learner_user = User.objects.create_user(
            username="sm_lrn", password="StrongTestPass!123", phone="+919955200002",
            role=User.Role.LEARNER,
        )
        self.learner = Learner.objects.create(user=self.learner_user)
        self.car_a = Vehicle.objects.create(
            name="Car A", registration_number="MH12SM0001",
            vehicle_type=Vehicle.VehicleType.CAR, make_model="Swift",
        )
        self.car_b = Vehicle.objects.create(
            name="Car B", registration_number="MH12SM0002",
            vehicle_type=Vehicle.VehicleType.CAR, make_model="Swift",
        )

    def _lesson(self, start):
        return Lesson.objects.create(
            learner=self.learner, instructor=self.inst, vehicle=self.car_a,
            start=start, end=start + timedelta(hours=1), status=Lesson.Status.SCHEDULED,
        )

    def _report(self):
        self.client.force_authenticate(user=self.inst)
        return self.client.post(
            "/api/fleet/breakdowns",
            {"vehicle": str(self.car_a.id), "description": "Clutch gone"},
            format="multipart",
        )

    def test_later_lesson_keeps_its_time_in_another_car(self):
        tomorrow = timezone.localtime() + timedelta(days=1)
        start = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
        lesson = self._lesson(start)
        res = self._report()
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        lesson.refresh_from_db()
        self.assertEqual(lesson.vehicle_id, self.car_b.id)
        self.assertEqual(lesson.start, start)
        self.assertEqual(lesson.status, Lesson.Status.SCHEDULED)
        self.assertEqual(res.json()["affected_lessons"][0]["result"], "moved")

    def test_lesson_running_now_is_stopped(self):
        lesson = self._lesson(timezone.now() - timedelta(minutes=10))
        res = self._report()
        lesson.refresh_from_db()
        self.assertEqual(lesson.status, Lesson.Status.BREAKDOWN_AFFECTED)
        self.assertEqual(res.json()["affected_lessons"][0]["result"], "stopped")

    def test_no_free_car_means_learner_picks_a_new_time(self):
        self.car_b.delete()
        tomorrow = timezone.localtime() + timedelta(days=1)
        lesson = self._lesson(tomorrow.replace(hour=10, minute=0, second=0, microsecond=0))
        res = self._report()
        lesson.refresh_from_db()
        self.assertEqual(lesson.vehicle_id, self.car_a.id)
        self.assertEqual(res.json()["affected_lessons"][0]["result"], "needs_new_time")

    def test_fixed_car_can_be_booked_again(self):
        from apps.lessons.slots import find_slots
        from apps.recovery.models import Unavailability

        self.car_b.delete()
        self._lesson(timezone.now() + timedelta(hours=2))
        self._report()
        breakdown_id = self.car_a.breakdowns.get().id
        self.assertTrue(Unavailability.objects.filter(vehicle=self.car_a, active=True).exists())
        owner = User.objects.create_user(username="sm_own", password="x", role=User.Role.OWNER)
        self.client.force_authenticate(user=owner)
        self.client.post(f"/api/fleet/breakdowns/{breakdown_id}/resolve")
        self.assertFalse(Unavailability.objects.filter(vehicle=self.car_a, active=True).exists())
        day = timezone.localdate() + timedelta(days=1)
        self.assertTrue(find_slots(day, Vehicle.VehicleType.CAR))


class NeedsNewTimeTests(SmartBreakdownTests):
    """Lessons the system couldn't move: the learner picks a new time themselves."""

    def _stranded(self):
        self.car_b.delete()
        tomorrow = timezone.localtime() + timedelta(days=1)
        lesson = self._lesson(tomorrow.replace(hour=10, minute=0, second=0, microsecond=0))
        self._report()
        self.car_b = Vehicle.objects.create(  # a car is free again later
            name="Car C", registration_number="MH12SM0003",
            vehicle_type=Vehicle.VehicleType.CAR, make_model="Swift",
        )
        return lesson

    def test_learner_sees_own_lesson_with_times_and_moves_it(self):
        lesson = self._stranded()
        self.client.force_authenticate(user=self.learner_user)
        rows = self.client.get("/api/lessons/needs-new-time").json()
        self.assertEqual([r["id"] for r in rows], [str(lesson.id)])
        self.assertIsNone(rows[0]["learner_phone"])
        self.assertTrue(rows[0]["suggestions"])
        pick = rows[0]["suggestions"][0]["start"]
        res = self.client.post(f"/api/lessons/{lesson.id}/move", {"start": pick}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        lesson.refresh_from_db()
        self.assertEqual(lesson.vehicle_id, self.car_b.id)
        self.assertFalse(self.client.get("/api/lessons/needs-new-time").json())

    def test_other_learner_cannot_move_it(self):
        lesson = self._stranded()
        other = User.objects.create_user(username="sm_other", password="x", role=User.Role.LEARNER)
        Learner.objects.create(user=other)
        self.client.force_authenticate(user=other)
        self.assertEqual(self.client.get("/api/lessons/needs-new-time").json(), [])
        start = (lesson.start + timedelta(days=1)).isoformat()
        res = self.client.post(f"/api/lessons/{lesson.id}/move", {"start": start}, format="json")
        self.assertEqual(res.status_code, 403)

    def test_taken_or_odd_times_are_refused(self):
        lesson = self._stranded()
        self.client.force_authenticate(user=self.learner_user)
        half = (lesson.start + timedelta(days=1, minutes=30)).isoformat()
        self.assertEqual(
            self.client.post(f"/api/lessons/{lesson.id}/move", {"start": half}, format="json").status_code, 400
        )
        night = (lesson.start + timedelta(days=1)).replace(hour=23).isoformat()
        self.assertEqual(
            self.client.post(f"/api/lessons/{lesson.id}/move", {"start": night}, format="json").status_code, 409
        )


class MoveRulesTests(SmartBreakdownTests):
    def test_learner_cannot_move_a_lesson_that_still_has_its_car(self):
        tomorrow = timezone.localtime() + timedelta(days=1)
        lesson = self._lesson(tomorrow.replace(hour=10, minute=0, second=0, microsecond=0))
        self.client.force_authenticate(user=self.learner_user)
        start = (lesson.start + timedelta(hours=2)).isoformat()
        res = self.client.post(f"/api/lessons/{lesson.id}/move", {"start": start}, format="json")
        self.assertEqual(res.status_code, 409)


class BreakdownReporterTests(SmartBreakdownTests):
    def test_instructor_cannot_report_a_car_they_are_not_teaching_in(self):
        self.client.force_authenticate(user=self.inst)
        res = self.client.post(
            "/api/fleet/breakdowns",
            {"vehicle": str(self.car_b.id), "description": "Flat tyre"},
            format="json",
        )
        self.assertEqual(res.status_code, 403)
        self.car_b.refresh_from_db()
        self.assertEqual(self.car_b.status, Vehicle.Status.AVAILABLE)
