"""Scheduling scenarios: the rules a real school needs, each checked end to end.

Three groups:
* rules     - one situation, one expected answer
* races     - two people pressing the button at the same moment
* simulation - hundreds of random actions, then every rule is checked again
"""

import random
import threading
from datetime import datetime, time, timedelta

from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import InstructorProfile, User
from apps.courses.models import Course
from apps.fleet.models import Vehicle
from apps.learners.models import Enrollment, Learner
from apps.recovery.engine import create_unavailability, generate_recovery_plan
from apps.recovery.models import Unavailability
from apps.recovery.smart import auto_apply

from .booking import BookingError, SlotTaken, book_lesson, cancel_lesson
from .credits import balance, grant_for_enrollment
from .models import Lesson
from .reschedule import MoveError, move_lesson, needs_new_time
from .slots import find_slots

CAR, SCOOTER = Vehicle.VehicleType.CAR, Vehicle.VehicleType.SCOOTER
Shift = InstructorProfile.Shift


class School:
    """Small builder for a driving school."""

    def __init__(self):
        self.n = 0
        self.day = timezone.localdate() + timedelta(days=3)
        self.courses = {}

    def _next(self):
        self.n += 1
        return self.n

    def at(self, hour, day=None):
        return timezone.make_aware(
            datetime.combine(day or self.day, time(hour)), timezone.get_current_timezone()
        )

    def instructor(self, shift=Shift.BOTH, gender=User.Gender.MALE, car=True, scooter=False):
        n = self._next()
        user = User.objects.create_user(
            username=f"i{n:03d}", password="x", role=User.Role.INSTRUCTOR, phone=f"+9190000{n:05d}", gender=gender
        )
        InstructorProfile.objects.create(user=user, teaches_car=car, teaches_scooter=scooter, shift=shift)
        return user

    def vehicle(self, vtype=CAR):
        n = self._next()
        return Vehicle.objects.create(
            name=f"V{n:03d}", registration_number=f"MH12SC{n:04d}", vehicle_type=vtype, make_model="Swift"
        )

    def course(self, vtype=CAR):
        if vtype not in self.courses:
            code = Course.Code.CAR_LEARNER if vtype == CAR else Course.Code.TWO_WHEELER
            self.courses[vtype] = Course.objects.create(
                code=code, name=f"{vtype} course", vehicle_type=vtype, price_paise=100000,
                pricing=Course.Pricing.PER_COURSE, lesson_count=10, lesson_minutes=60,
                extra_lesson_price_paise=45000,
            )
        return self.courses[vtype]

    def learner(self, hours=10, vtype=CAR, female=False):
        n = self._next()
        user = User.objects.create_user(
            username=f"l{n:03d}", password="x", role=User.Role.LEARNER, phone=f"+9180000{n:05d}"
        )
        learner = Learner.objects.create(user=user, prefers_female_instructor=female)
        enrollment = Enrollment.objects.create(
            learner=learner, course=self.course(vtype), lessons_total=hours,
            start_date=timezone.localdate(), price_paise=100000,
        )
        grant_for_enrollment(enrollment)
        return learner

    def block(self, start, end, vehicle=None, instructor=None, reason=Unavailability.Reason.MAINTENANCE):
        kind = Unavailability.ResourceType.VEHICLE if vehicle else Unavailability.ResourceType.INSTRUCTOR
        return create_unavailability(
            resource_type=kind, start=start, end=end, reason=reason, vehicle=vehicle, instructor=instructor
        )


class BookingRuleTests(TestCase):
    def setUp(self):
        self.s = School()
        self.api = APIClient()

    def test_learner_cannot_be_in_two_lessons_at_once(self):
        s = self.s
        s.instructor(), s.instructor(), s.vehicle(), s.vehicle()
        learner = s.learner()
        book_lesson(learner, s.at(9), CAR, hours=2)
        with self.assertRaises(SlotTaken):
            book_lesson(learner, s.at(10), CAR)

    def test_second_course_is_used_when_the_newest_has_no_hours_left(self):
        s = self.s
        s.instructor(), s.vehicle()
        learner = s.learner(hours=5)
        newest = Enrollment.objects.create(
            learner=learner, course=s.course(), lessons_total=1, start_date=timezone.localdate(), price_paise=100000
        )
        grant_for_enrollment(newest)
        self.assertEqual(book_lesson(learner, s.at(9), CAR).enrollment, newest)
        self.assertNotEqual(book_lesson(learner, s.at(10), CAR).enrollment, newest)

    def test_chosen_instructor_must_be_on_shift(self):
        s = self.s
        morning = s.instructor(shift=Shift.MORNING)
        s.vehicle()
        with self.assertRaises((BookingError, SlotTaken)):
            book_lesson(s.learner(), s.at(15), CAR, instructor=morning)

    def test_auto_pick_respects_shift(self):
        s = self.s
        s.instructor(shift=Shift.MORNING)
        evening = s.instructor(shift=Shift.EVENING)
        s.vehicle()
        self.assertEqual(book_lesson(s.learner(), s.at(15), CAR).instructor, evening)

    def test_chosen_instructor_on_leave_is_refused(self):
        s = self.s
        inst = s.instructor()
        s.vehicle()
        s.block(s.at(6), s.at(20), instructor=inst, reason=Unavailability.Reason.LEAVE)
        with self.assertRaises((BookingError, SlotTaken)):
            book_lesson(s.learner(), s.at(9), CAR, instructor=inst)

    def test_car_booked_for_service_is_refused(self):
        s = self.s
        s.instructor()
        car = s.vehicle()
        s.block(s.at(9), s.at(12), vehicle=car)
        with self.assertRaises((BookingError, SlotTaken)):
            book_lesson(s.learner(), s.at(10), CAR, vehicle=car)
        with self.assertRaises((BookingError, SlotTaken)):
            book_lesson(s.learner(), s.at(10), CAR)
        self.assertEqual(book_lesson(s.learner(), s.at(12), CAR).vehicle, car)

    def test_car_in_service_today_is_bookable_another_day(self):
        s = self.s
        s.instructor()
        car = s.vehicle()
        now = timezone.now()
        s.block(now - timedelta(hours=1), now + timedelta(hours=1), vehicle=car)
        self.assertTrue(find_slots(s.day, CAR))
        self.assertEqual(book_lesson(s.learner(), s.at(9), CAR).vehicle, car)

    def test_wrong_vehicle_type_or_instructor_skill_is_refused(self):
        s = self.s
        car_only = s.instructor()
        s.instructor(car=False, scooter=True)
        s.vehicle()
        scooter = s.vehicle(SCOOTER)
        with self.assertRaises(BookingError):
            book_lesson(s.learner(), s.at(9), CAR, vehicle=scooter)
        with self.assertRaises(BookingError):
            book_lesson(s.learner(vtype=SCOOTER), s.at(9), SCOOTER, instructor=car_only)

    def test_course_hours_only_buy_that_vehicle_type(self):
        s = self.s
        s.instructor(), s.vehicle()
        with self.assertRaises(BookingError):
            book_lesson(s.learner(vtype=SCOOTER), s.at(9), CAR)

    def test_nothing_outside_opening_hours(self):
        s = self.s
        s.instructor(), s.vehicle()
        for hour, hours in ((5, 1), (20, 1), (18, 4), (22, 1)):
            with self.subTest(hour=hour), self.assertRaises((BookingError, SlotTaken)):
                book_lesson(s.learner(), s.at(hour), CAR, hours=hours)

    def test_female_instructor_choice_is_kept(self):
        s = self.s
        s.instructor()
        her = s.instructor(gender=User.Gender.FEMALE)
        s.vehicle(), s.vehicle()
        self.assertEqual(book_lesson(s.learner(female=True), s.at(9), CAR).instructor, her)
        with self.assertRaises((BookingError, SlotTaken)):
            book_lesson(s.learner(female=True), s.at(9), CAR)

    def test_learner_cannot_ask_for_a_free_lesson_kind(self):
        s = self.s
        s.instructor(), s.vehicle()
        learner = s.learner(hours=1)
        self.api.force_authenticate(learner.user)
        for kind in ("TRIAL", "REFRESHER", "TEST_DAY"):
            res = self.api.post(
                "/api/lessons",
                {"start": s.at(9).isoformat(), "vehicle_type": "CAR", "hours": 4, "kind": kind},
                format="json",
            )
            self.assertIn(res.status_code, (400, 403), kind)
        self.assertEqual(Lesson.objects.count(), 0)

    def test_every_offered_slot_can_really_be_booked(self):
        s = self.s
        s.instructor(shift=Shift.MORNING), s.instructor(shift=Shift.EVENING, gender=User.Gender.FEMALE)
        cars = [s.vehicle(), s.vehicle()]
        s.block(s.at(8), s.at(11), vehicle=cars[0])
        book_lesson(s.learner(), s.at(9), CAR, hours=2)
        for female in (False, True):
            for hours in (1, 2, 4):
                for slot in find_slots(s.day, CAR, hours=hours, learner=s.learner(female=female)):
                    lesson = book_lesson(
                        s.learner(female=female), datetime.fromisoformat(slot["start"]), CAR, hours=hours
                    )
                    lesson.delete()

    def test_move_respects_learner_clash_and_shift(self):
        s = self.s
        s.instructor(shift=Shift.MORNING), s.vehicle()
        learner = s.learner()
        first = book_lesson(learner, s.at(8), CAR)
        book_lesson(learner, s.at(10), CAR)
        for hour in (10, 15):
            with self.assertRaises(MoveError):
                move_lesson(first, s.at(hour))
        self.assertEqual(move_lesson(first, s.at(11)).start, s.at(11))

    def test_a_lesson_can_move_by_one_hour_over_itself(self):
        s = self.s
        s.instructor(), s.vehicle()
        lesson = book_lesson(s.learner(), s.at(9), CAR, hours=2)
        self.assertEqual(move_lesson(lesson, s.at(10)).start, s.at(10))


class RecoveryScenarioTests(TestCase):
    def setUp(self):
        self.s = School()

    def _break(self, car, start=6, end=20):
        return self.s.block(
            self.s.at(start), self.s.at(end), vehicle=car, reason=Unavailability.Reason.BREAKDOWN
        )[1]

    def test_keeps_time_and_instructor_when_only_the_car_fails(self):
        s = self.s
        # Many colleagues listed first: the usual instructor must still win.
        for _ in range(8):
            s.instructor()
        usual = s.instructor()
        cars = [s.vehicle() for _ in range(3)]
        lesson = book_lesson(s.learner(), s.at(9), CAR, instructor=usual, vehicle=cars[0])
        auto_apply(self._break(cars[0]), None)
        lesson.refresh_from_db()
        self.assertEqual((lesson.start, lesson.instructor), (s.at(9), usual))
        self.assertNotEqual(lesson.vehicle, cars[0])

    def test_options_never_break_shift_or_closing_time(self):
        s = self.s
        morning = s.instructor(shift=Shift.MORNING)
        cars = [s.vehicle(), s.vehicle()]
        book_lesson(s.learner(), s.at(12), CAR, instructor=morning, vehicle=cars[0])
        plan = self._break(cars[0])
        self.assertTrue(plan.options.exists())
        for opt in plan.options.all():
            self.assertLessEqual(timezone.localtime(opt.new_end).hour, 13)

    def test_only_spare_car_goes_to_one_learner(self):
        s = self.s
        a, b = s.instructor(), s.instructor()
        cars = [s.vehicle(), s.vehicle(), s.vehicle()]
        l1 = book_lesson(s.learner(), s.at(9), CAR, instructor=a, vehicle=cars[0])
        l2 = book_lesson(s.learner(), s.at(9), CAR, instructor=b, vehicle=cars[1])
        p1 = self._break(cars[0])
        auto_apply(p1, None)
        result = auto_apply(self._break(cars[1]), None)
        l1.refresh_from_db(), l2.refresh_from_db()
        self.assertEqual(l1.vehicle, cars[2])
        self.assertEqual([x.id for x in result["needs_new_time"]], [l2.id])

    def test_scarce_female_instructor_is_kept_for_who_needs_her(self):
        s = self.s
        her = s.instructor(gender=User.Gender.FEMALE)
        him = s.instructor()
        away = s.instructor(gender=User.Gender.FEMALE)
        cars = [s.vehicle() for _ in range(4)]
        flexible = s.learner()
        needs_her = s.learner(female=True)
        first = book_lesson(flexible, s.at(9), CAR, instructor=away, vehicle=cars[0])
        # Same instructor falls ill for two lessons in a row; at 10 only one woman is free.
        second = book_lesson(needs_her, s.at(10), CAR, instructor=away, vehicle=cars[0])
        plan = s.block(s.at(6), s.at(20), instructor=away, reason=Unavailability.Reason.SICK)[1]
        result = auto_apply(plan, None)
        first.refresh_from_db(), second.refresh_from_db()
        self.assertEqual(second.instructor, her)
        self.assertIn(first.instructor, (her, him))
        self.assertEqual(result["needs_new_time"], [])

    def test_learner_with_a_test_soon_gets_the_spare_car(self):
        from apps.licensing.models import LicenceRecord

        s = self.s
        a, b = s.instructor(), s.instructor()
        cars = [s.vehicle(), s.vehicle()]
        relaxed, urgent = s.learner(), s.learner()
        LicenceRecord.objects.create(learner=urgent, dl_test_date=s.day + timedelta(days=1))
        early = book_lesson(relaxed, s.at(9), CAR, instructor=a, vehicle=cars[0], hours=2)
        late = book_lesson(urgent, s.at(11), CAR, instructor=b, vehicle=cars[0])
        # The spare car is only free from 10 to 12.
        s.block(s.at(6), s.at(10), vehicle=cars[1])
        s.block(s.at(12), s.at(20) + timedelta(days=5), vehicle=cars[1])
        plan = self._break(cars[0], end=20)
        first_choice = {o.lesson_id: o.new_start for o in plan.options.filter(rank=1)}
        self.assertEqual(first_choice[late.id], s.at(11))
        self.assertNotEqual(first_choice.get(early.id), s.at(9))

    def test_two_choices_for_the_same_car_change_nothing(self):
        from apps.recovery.engine import approve_plan
        from apps.recovery.models import RecoveryOption

        s = self.s
        a, b = s.instructor(), s.instructor()
        cars = [s.vehicle() for _ in range(3)]
        one = book_lesson(s.learner(), s.at(9), CAR, instructor=a, vehicle=cars[0])
        two = book_lesson(s.learner(), s.at(10), CAR, instructor=b, vehicle=cars[0])
        plan = self._break(cars[0])
        plan.options.all().delete()
        picks = {
            str(x.id): str(RecoveryOption.objects.create(
                plan=plan, lesson=x, rank=1, new_start=s.at(12), new_end=s.at(13),
                new_vehicle=cars[1], new_instructor=t, score=1, reasons=[]).id)
            for x, t in ((one, a), (two, b))
        }
        ok, stale = approve_plan(plan, picks, a)
        one.refresh_from_db(), two.refresh_from_db()
        self.assertFalse(ok)
        self.assertEqual(len(stale), 1)
        self.assertEqual((one.start, two.start), (s.at(9), s.at(10)))

    def test_whole_fleet_down_leaves_every_lesson_for_a_new_time(self):
        s = self.s
        s.instructor()
        car = s.vehicle()
        lesson = book_lesson(s.learner(), s.at(9), CAR)
        _, plan = s.block(
            s.at(6), s.at(20) + timedelta(days=30), vehicle=car, reason=Unavailability.Reason.BREAKDOWN
        )
        self.assertEqual(plan.options.count(), 0)
        self.assertEqual(auto_apply(plan, None)["needs_new_time"], [lesson])

    def test_planning_a_busy_day_stays_fast(self):
        s = self.s
        for _ in range(10):
            s.instructor()
        cars = [s.vehicle() for _ in range(12)]
        for hour in range(6, 20):
            for i in range(6):
                book_lesson(s.learner(), s.at(hour), CAR, vehicle=cars[i])
        unavail = Unavailability.objects.create(
            resource_type=Unavailability.ResourceType.VEHICLE, vehicle=cars[0],
            start=s.at(6), end=s.at(20), reason=Unavailability.Reason.BREAKDOWN,
        )
        with self.assertNumQueries(FuzzyMax(150)):
            plan = generate_recovery_plan(unavail)
        self.assertEqual(plan.options.values("lesson").distinct().count(), 14)


class FuzzyMax(int):
    """assertNumQueries with an upper limit instead of an exact number."""

    def __eq__(self, other):
        return other <= int(self)

    __hash__ = int.__hash__


class RaceTests(TransactionTestCase):
    """Real threads against the real database."""

    def _together(self, *jobs):
        barrier, results = threading.Barrier(len(jobs)), []

        def run(job):
            try:
                barrier.wait(timeout=10)
                results.append(job())
            except Exception as exc:  # noqa: BLE001 - the result is what we check
                results.append(exc)
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=(j,)) for j in jobs]
        [t.start() for t in threads]
        [t.join(timeout=60) for t in threads]
        return results

    def test_two_learners_one_car(self):
        s = School()
        s.instructor(), s.instructor(), s.vehicle()
        a, b = s.learner(), s.learner()
        out = self._together(
            lambda: book_lesson(a, s.at(9), CAR), lambda: book_lesson(b, s.at(9), CAR)
        )
        self.assertEqual(sum(isinstance(x, Lesson) for x in out), 1, out)
        self.assertEqual(sum(isinstance(x, SlotTaken) for x in out), 1, out)

    def test_last_course_hour_is_spent_once(self):
        s = School()
        s.instructor(), s.instructor(), s.vehicle(), s.vehicle()
        learner = s.learner(hours=1)
        out = self._together(
            lambda: book_lesson(learner, s.at(9), CAR), lambda: book_lesson(learner, s.at(11), CAR)
        )
        self.assertEqual(sum(isinstance(x, Lesson) for x in out), 1, out)
        self.assertEqual(Lesson.objects.filter(status="SCHEDULED").count(), 1)

    def test_double_click_books_once(self):
        s = School()
        s.instructor(), s.instructor(), s.vehicle(), s.vehicle()
        learner = s.learner()
        out = self._together(
            lambda: book_lesson(learner, s.at(9), CAR), lambda: book_lesson(learner, s.at(9), CAR)
        )
        self.assertEqual(sum(isinstance(x, Lesson) for x in out), 1, out)

    def test_cancel_pressed_twice_returns_hours_once(self):
        s = School()
        s.instructor(), s.vehicle()
        learner = s.learner(hours=5)
        lesson = book_lesson(learner, s.at(9), CAR, hours=2)
        self._together(
            lambda: cancel_lesson(Lesson.objects.get(pk=lesson.pk)),
            lambda: cancel_lesson(Lesson.objects.get(pk=lesson.pk)),
        )
        self.assertEqual(balance(learner.enrollments.get())["available"], 5)


class SimulationTests(TestCase):
    """Random weeks at the school. Whatever happens, the timetable must stay valid."""

    ACTIONS = 220

    def _check(self, s, learners):
        rows = list(Lesson.objects.filter(status="SCHEDULED").select_related("learner", "vehicle", "instructor"))
        blocks = list(Unavailability.objects.filter(active=True))
        waiting = {x.id for x in needs_new_time()}
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if a.start < b.end and a.end > b.start:
                    self.assertNotEqual(a.vehicle_id, b.vehicle_id, "car in two lessons")
                    self.assertNotEqual(a.instructor_id, b.instructor_id, "instructor in two lessons")
                    self.assertNotEqual(a.learner_id, b.learner_id, "learner in two lessons")
            prof = a.instructor.instructor_profile
            lo, hi = timezone.localtime(a.start).hour, timezone.localtime(a.end).hour
            self.assertTrue(6 <= lo < hi <= 20, "outside opening hours")
            if prof.shift == Shift.MORNING:
                self.assertLessEqual(hi, 13, "outside shift")
            if prof.shift == Shift.EVENING:
                self.assertGreaterEqual(lo, 13, "outside shift")
            if a.learner.prefers_female_instructor:
                self.assertEqual(a.instructor.gender, User.Gender.FEMALE)
            for u in blocks:
                if (u.vehicle_id == a.vehicle_id or u.instructor_id == a.instructor_id) and (
                    a.start < u.end and a.end > u.start
                ):
                    self.assertIn(a.id, waiting, "blocked lesson nobody is told about")
        for learner in learners:
            enr = learner.enrollments.get()
            held = sum(
                (x.end - x.start).total_seconds() / 3600
                for x in learner.lessons.filter(status__in=["SCHEDULED", "LATE_CANCELLED"])
            )
            self.assertEqual(balance(enr)["available"], enr.lessons_total - held, "hours do not add up")

    def _run(self, seed):
        rng = random.Random(seed)
        s = School()
        for i in range(5):
            s.instructor(
                shift=rng.choice([Shift.MORNING, Shift.EVENING, Shift.BOTH]),
                gender=User.Gender.FEMALE if i % 2 else User.Gender.MALE,
            )
        cars = [s.vehicle() for _ in range(4)]
        teachers = list(User.objects.filter(role=User.Role.INSTRUCTOR))
        learners = [s.learner(hours=12, female=rng.random() < 0.3) for _ in range(12)]
        done = {"book": 0, "cancel": 0, "move": 0, "block": 0, "refused": 0}
        for _ in range(self.ACTIONS):
            day = s.day + timedelta(days=rng.randrange(4))
            hour = rng.randrange(4, 22)
            roll = rng.random()
            live = list(Lesson.objects.filter(status="SCHEDULED"))
            try:
                if roll < 0.68 or not live:
                    book_lesson(
                        rng.choice(learners), s.at(hour, day), CAR, hours=rng.randint(1, 3),
                        instructor=rng.choice(teachers) if rng.random() < 0.3 else None,
                        vehicle=rng.choice(cars) if rng.random() < 0.3 else None,
                    )
                    done["book"] += 1
                elif roll < 0.80:
                    cancel_lesson(rng.choice(live))
                    done["cancel"] += 1
                elif roll < 0.93:
                    move_lesson(rng.choice(live), s.at(hour, day))
                    done["move"] += 1
                else:
                    lo = rng.randrange(6, 17)
                    who = {"vehicle": rng.choice(cars)} if rng.random() < 0.6 else {"instructor": rng.choice(teachers)}
                    auto_apply(s.block(s.at(lo, day), s.at(lo + 3, day), **who)[1], None)
                    done["block"] += 1
            except (BookingError, SlotTaken, MoveError):
                done["refused"] += 1
        self._check(s, learners)
        self.assertGreater(done["book"], 20)
        self.assertGreater(done["move"], 0)
        self.assertGreater(done["block"], 3)

    def test_random_weeks(self):
        for seed in range(12):
            with self.subTest(seed=seed):
                sid = transaction.savepoint()
                try:
                    self._run(seed)
                finally:
                    transaction.savepoint_rollback(sid)
