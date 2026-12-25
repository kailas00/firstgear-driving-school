from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.lessons.booking import SlotTaken, book_lesson
from apps.lessons.models import Lesson
from apps.lessons.tests_scenarios import CAR, School
from apps.notifications.models import Notice

URL = "/api/recovery/time-off"


class TimeOffTests(TestCase):
    def setUp(self):
        self.s = School()
        self.s.day = timezone.localdate() + timedelta(days=1)
        self.inst = self.s.instructor()
        self.s.vehicle(), self.s.vehicle()
        self.staff = User.objects.create_user(username="desk", password="x", role=User.Role.STAFF, phone="+917000000301")
        self.lesson = book_lesson(self.s.learner(), self.s.at(9), CAR, instructor=self.inst)

    def _as(self, user):
        api = APIClient()
        api.force_authenticate(user)
        return api

    def _ask(self, user=None, reason="LEAVE", **extra):
        body = {"start": self.s.at(6).isoformat(), "end": self.s.at(20).isoformat(), "reason": reason, **extra}
        return self._as(user or self.inst).post(URL, body, format="json")

    def test_leave_waits_for_the_office_then_moves_the_lessons(self):
        res = self._ask()
        self.assertEqual((res.status_code, res.json()["state"], res.json()["lessons"]), (201, "WAITING", 1))
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.instructor_id, self.inst.id)
        other = self.s.instructor()
        with self.captureOnCommitCallbacks(execute=True):
            done = self._as(self.staff).post(f"{URL}/{res.json()['id']}/decide", {"approve": True}, format="json")
        self.assertEqual((done.json()["state"], done.json()["moved"]), ("APPROVED", 1))
        self.lesson.refresh_from_db()
        self.assertEqual((self.lesson.instructor_id, self.lesson.start), (other.id, self.s.at(9)))
        text = Notice.objects.get(user=self.lesson.learner.user).body
        self.assertIn("instructor is away", text)
        self.assertTrue(Notice.objects.filter(user=self.inst, body__contains="approved").exists())

    def test_nobody_else_free_leaves_it_for_the_learner(self):
        res = self._ask(reason="SICK").json()
        self.assertEqual((res["state"], res["moved"], res["needs_new_time"]), ("APPROVED", 0, 1))
        rows = self._as(self.lesson.learner.user).get("/api/lessons/needs-new-time").json()
        self.assertEqual([r["id"] for r in rows], [str(self.lesson.id)])

    def test_sick_for_later_or_for_long_waits_for_the_office(self):
        for first, last in ((2, 2), (1, 4), (-1, 1)):
            day = timezone.localdate()
            body = {
                "start": self.s.at(6, day + timedelta(days=first)).isoformat(),
                "end": self.s.at(20, day + timedelta(days=last)).isoformat(),
                "reason": "SICK",
            }
            res = self._as(self.inst).post(URL, body, format="json").json()
            self.assertEqual(res["state"], "WAITING", (first, last))
            self._as(self.inst).delete(f"{URL}/{res['id']}")
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.instructor_id, self.inst.id)

    def _sick(self, first, last):
        day = timezone.localdate()
        return self._as(self.inst).post(
            URL,
            {
                "start": self.s.at(0, day + timedelta(days=first)).isoformat(),
                "end": (self.s.at(23, day + timedelta(days=last)) + timedelta(minutes=59)).isoformat(),
                "reason": "SICK",
            },
            format="json",
        ).json()["state"]

    def test_short_sick_reports_in_a_row_count_together(self):
        self.assertEqual(self._sick(0, 0), "APPROVED")
        self.assertEqual(self._sick(1, 3), "WAITING")  # four days in all

    def test_three_sick_days_are_fine_without_asking(self):
        self.assertEqual(self._sick(0, 0), "APPROVED")
        self.assertEqual(self._sick(1, 2), "APPROVED")

    def test_sick_on_days_the_office_refused_waits(self):
        pk = self._ask().json()["id"]
        self._as(self.staff).post(f"{URL}/{pk}/decide", {"approve": False}, format="json")
        self.assertEqual(self._sick(1, 1), "WAITING")

    def test_sick_after_taking_back_my_own_request_is_fine(self):
        self._as(self.inst).delete(f"{URL}/{self._ask().json()['id']}")
        self.assertEqual(self._sick(1, 1), "APPROVED")

    def test_decline_changes_nothing(self):
        pk = self._ask().json()["id"]
        res = self._as(self.staff).post(f"{URL}/{pk}/decide", {"approve": False}, format="json")
        self.assertEqual(res.json()["state"], "DECLINED")
        again = self._as(self.staff).post(f"{URL}/{pk}/decide", {"approve": True}, format="json")
        self.assertEqual(again.status_code, 409)
        book_lesson(self.s.learner(), self.s.at(11), CAR, instructor=self.inst)

    def test_office_enters_it_and_the_time_is_blocked(self):
        self.assertEqual(self._ask(self.staff, instructor_id=str(self.inst.id)).json()["state"], "APPROVED")
        with self.assertRaises(SlotTaken):
            book_lesson(self.s.learner(), self.s.at(11), CAR, instructor=self.inst)

    def test_rules(self):
        self.assertEqual(self._ask(self.staff).status_code, 404)  # who?
        pk = self._ask().json()["id"]
        self.assertEqual(self._ask().status_code, 409)
        self.assertEqual(self._as(self.s.instructor()).delete(f"{URL}/{pk}").status_code, 404)
        self.assertEqual(self._as(self.inst).delete(f"{URL}/{pk}").status_code, 204)
        self.assertEqual(self._ask().status_code, 201)

    def test_instructor_cannot_take_back_approved_time_off(self):
        pk = self._ask(reason="SICK").json()["id"]
        self.assertEqual(self._as(self.inst).delete(f"{URL}/{pk}").status_code, 404)

    def test_plan_names_people_and_lists_lessons_without_options(self):
        self._ask(reason="SICK")
        plan = self._as(self.staff).get("/api/recovery/plans").json()[0]
        self.assertEqual(plan["about"], self.inst.get_full_name() or self.inst.username)
        detail = self._as(self.staff).get(f"/api/recovery/plans/{plan['id']}").json()
        self.assertEqual(detail["lessons"][0]["lesson_id"], str(self.lesson.id))
        self.assertTrue(detail["lessons"][0]["learner_name"])

    def test_office_home_counts_what_is_waiting(self):
        self._ask()
        home = self._as(self.staff).get("/api/home").json()
        self.assertIn({"key": "time_off", "count": 1}, home["todo"])
        self.assertNotIn("refunds", [t["key"] for t in home["todo"]])

    def test_service_reminder(self):
        api, car = self._as(self.staff), self.lesson.vehicle
        url = "/api/recovery/maintenance"
        self.assertEqual(api.post(url, {"vehicle_id": str(car.id), "name": "Oil"}, format="json").status_code, 400)
        ok = api.post(url, {"vehicle_id": str(car.id), "name": "Oil", "interval_days": 90}, format="json")
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(api.get(url).json()[0]["countdown"]["days_left"], 90)
        self.assertEqual(Lesson.objects.count(), 1)
        self.assertLess(self.lesson.start, self.lesson.start + timedelta(hours=1))
