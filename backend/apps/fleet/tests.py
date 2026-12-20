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


class FuelEstimateTests(TestCase):
    def setUp(self):
        from apps.fleet.fuel import AVG_LESSON_KMH  # noqa: F401

        self.client = APIClient()
        self.owner = User.objects.create_user(
            username="fuel_owner", password="StrongTestPass!123", phone="+919955300001",
            role=User.Role.OWNER,
        )
        self.staff = User.objects.create_user(
            username="fuel_staff", password="StrongTestPass!123", phone="+919955300002",
            role=User.Role.STAFF,
        )
        self.inst = User.objects.create_user(
            username="fuel_inst", password="StrongTestPass!123", phone="+919955300003",
            role=User.Role.INSTRUCTOR,
        )
        self.learner_user = User.objects.create_user(
            username="fuel_lrn", password="StrongTestPass!123", phone="+919955300004",
            role=User.Role.LEARNER,
        )
        self.learner = Learner.objects.create(user=self.learner_user)
        self.car = Vehicle.objects.create(
            name="Fuel Car", registration_number="MH12FU0001",
            vehicle_type=Vehicle.VehicleType.CAR, make_model="Maruti Suzuki Swift Dzire",
        )

    def test_mileage_lookup_by_make_model(self):
        from apps.fleet.fuel import typical_mileage_kmpl

        self.assertEqual(typical_mileage_kmpl("Maruti Suzuki Swift Dzire"), 17)
        self.assertEqual(typical_mileage_kmpl("maruti suzuki SWIFT"), 16)
        self.assertEqual(typical_mileage_kmpl("Maruti Suzuki Wagon R"), 17)
        self.assertEqual(typical_mileage_kmpl("Hyundai Grand i10 Nios"), 16)
        self.assertEqual(typical_mileage_kmpl("Honda Activa 6G", "SCOOTER"), 45)
        self.assertEqual(typical_mileage_kmpl("Unknown Car"), 15)
        self.assertEqual(typical_mileage_kmpl("Mystery", "SCOOTER"), 45)

    def test_estimate_math(self):
        from apps.fleet.fuel import estimate_fuel

        est = estimate_fuel(self.car, 120)  # 2 hours
        self.assertEqual(est["est_km"], 36.0)
        self.assertAlmostEqual(est["est_litres"], 2.12, places=2)
        self.assertEqual(est["est_cost_paise"], 22235)  # about Rs 222

    def test_own_mileage_wins(self):
        from decimal import Decimal

        from apps.fleet.fuel import estimate_fuel

        self.car.mileage_kmpl = Decimal("18.0")
        self.assertEqual(estimate_fuel(self.car, 120)["est_litres"], 2.0)

    def _lesson(self, status_, days_ago=1, hours=2):
        start = timezone.now() - timedelta(days=days_ago, hours=5)
        return Lesson.objects.create(
            learner=self.learner, instructor=self.inst, vehicle=self.car,
            start=start, end=start + timedelta(hours=hours), status=status_,
        )

    def test_api_permissions(self):
        self.client.force_authenticate(user=self.learner_user)
        self.assertEqual(self.client.get("/api/reports/fuel-estimate").status_code, 403)
        self.client.force_authenticate(user=self.inst)
        self.assertEqual(self.client.get("/api/reports/fuel-estimate").status_code, 403)

    def test_owner_and_staff_get_numbers_and_only_done_lessons_count(self):
        self._lesson(Lesson.Status.COMPLETED)
        self._lesson(Lesson.Status.CANCELLED, days_ago=2)
        self._lesson(Lesson.Status.COMPLETED, days_ago=60)  # outside default window
        for user in (self.owner, self.staff):
            self.client.force_authenticate(user=user)
            res = self.client.get("/api/reports/fuel-estimate")
            self.assertEqual(res.status_code, 200)
            row = next(v for v in res.data["vehicles"] if v["registration"] == "MH12FU0001")
            self.assertEqual(row["hours"], 2.0)
            self.assertEqual(row["est_cost_paise"], 22235)
            self.assertEqual(res.data["totals"]["est_cost_paise"], 22235)

    def test_insights_summary_has_fuel_for_owner(self):
        self._lesson(Lesson.Status.ATTENDED)
        self.client.force_authenticate(user=self.owner)
        res = self.client.get("/api/insights/summary")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["fuel_estimate_30d_paise"], 22235)
        self.assertEqual(res.data["fuel_by_vehicle"][0]["registration"], "MH12FU0001")


class FuelLogApiTests(TestCase):
    def setUp(self):
        from apps.fleet.models import FuelLog

        self.FuelLog = FuelLog
        mk = lambda n, role, ph: User.objects.create_user(  # noqa: E731
            username=n, password="StrongTestPass!123", email=f"{n}@test.local", phone=ph, role=role
        )
        self.owner = mk("fl_owner", User.Role.OWNER, "+919955200001")
        self.staff = mk("fl_staff", User.Role.STAFF, "+919955200002")
        self.inst = mk("fl_inst", User.Role.INSTRUCTOR, "+919955200003")
        self.inst2 = mk("fl_inst2", User.Role.INSTRUCTOR, "+919955200004")
        self.learner = mk("fl_lrn", User.Role.LEARNER, "+919955200005")
        self.car = Vehicle.objects.create(
            name="Fuel Car", registration_number="MH12FL0001", vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Swift", is_dual_control=True,
        )
        self.client = APIClient()

    def _body(self, **kw):
        body = {
            "vehicle": str(self.car.id),
            "filled_on": timezone.localdate().isoformat(),
            "litres": "10.5",
            "cost_paise": 105000,
        }
        body.update(kw)
        return body

    def _lesson(self, instructor, days=-1):
        learner_user = User.objects.create_user(
            username=f"fl_l{User.objects.count()}", password="StrongTestPass!123",
            email=f"x{User.objects.count()}@test.local", phone=f"+9199553{User.objects.count():05d}",
            role=User.Role.LEARNER,
        )
        start = timezone.now() + timedelta(days=days)
        return Lesson.objects.create(
            learner=Learner.objects.create(user=learner_user), instructor=instructor,
            vehicle=self.car, start=start, end=start + timedelta(hours=1),
        )

    def test_staff_creates_and_audit_logged(self):
        from apps.core.models import AuditLog

        self.client.force_authenticate(user=self.staff)
        res = self.client.post("/api/fleet/fuel-logs", self._body(), format="json")
        self.assertEqual(res.status_code, 201, res.content)
        log = self.FuelLog.objects.get()
        self.assertEqual(log.filled_by, self.staff)
        self.assertTrue(AuditLog.objects.filter(action="FUEL_LOG_CREATED").exists())

    def test_validation(self):
        self.client.force_authenticate(user=self.owner)
        future = (timezone.localdate() + timedelta(days=1)).isoformat()
        for bad in (
            {"filled_on": future},
            {"litres": "0"},
            {"litres": "201"},
            {"cost_paise": 0},
            {"cost_paise": 5_000_001},
        ):
            res = self.client.post("/api/fleet/fuel-logs", self._body(**bad), format="json")
            self.assertEqual(res.status_code, 400, bad)
        self.assertEqual(self.FuelLog.objects.count(), 0)

    def test_learner_forbidden(self):
        self.client.force_authenticate(user=self.learner)
        self.assertEqual(self.client.post("/api/fleet/fuel-logs", self._body(), format="json").status_code, 403)
        self.assertEqual(self.client.get("/api/fleet/fuel-logs").status_code, 403)

    def test_instructor_needs_recent_lesson(self):
        self.client.force_authenticate(user=self.inst)
        res = self.client.post("/api/fleet/fuel-logs", self._body(), format="json")
        self.assertEqual(res.status_code, 403)
        self._lesson(self.inst2)  # someone else's lesson does not count
        self.assertEqual(self.client.post("/api/fleet/fuel-logs", self._body(), format="json").status_code, 403)
        self._lesson(self.inst, days=-2)
        res = self.client.post("/api/fleet/fuel-logs", self._body(), format="json")
        self.assertEqual(res.status_code, 201, res.content)

    def test_instructor_sees_only_own_entries(self):
        self.FuelLog.objects.create(vehicle=self.car, filled_on=timezone.localdate(), litres=5, cost_paise=50000, filled_by=self.staff)
        self.FuelLog.objects.create(vehicle=self.car, filled_on=timezone.localdate(), litres=6, cost_paise=60000, filled_by=self.inst)
        self.client.force_authenticate(user=self.inst)
        self.assertEqual(len(self.client.get("/api/fleet/fuel-logs").json()), 1)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(len(self.client.get(f"/api/fleet/fuel-logs?vehicle={self.car.id}").json()), 2)

    def test_only_owner_deletes(self):
        log = self.FuelLog.objects.create(vehicle=self.car, filled_on=timezone.localdate(), litres=5, cost_paise=50000, filled_by=self.inst)
        for u in (self.staff, self.inst):
            self.client.force_authenticate(user=u)
            self.assertEqual(self.client.delete(f"/api/fleet/fuel-logs/{log.id}").status_code, 403)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.delete(f"/api/fleet/fuel-logs/{log.id}").status_code, 204)
        self.assertEqual(self.FuelLog.objects.count(), 0)

    def test_fuel_estimate_uses_recorded(self):
        today = timezone.localdate()
        self.client.force_authenticate(user=self.owner)
        data = self.client.get("/api/reports/fuel-estimate").json()
        self.assertEqual(data["totals"]["total_source"], "estimate")
        self.FuelLog.objects.create(vehicle=self.car, filled_on=today, litres=5, cost_paise=50000)
        data = self.client.get("/api/reports/fuel-estimate").json()
        row = next(v for v in data["vehicles"] if v["vehicle_id"] == str(self.car.id))
        self.assertEqual((row["source"], row["actual_paise"], row["actual_entries"]), ("recorded", 50000, 1))
        self.assertEqual(data["totals"]["total_source"], "recorded")
        self.assertEqual(data["totals"]["actual_paise"], 50000)
        Vehicle.objects.create(name="Other", registration_number="MH12FL0002", vehicle_type=Vehicle.VehicleType.CAR, make_model="Alto")
        data = self.client.get("/api/reports/fuel-estimate").json()
        self.assertEqual(data["totals"]["total_source"], "mixed")
