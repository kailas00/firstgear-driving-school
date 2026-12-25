from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import InstructorProfile, User
from apps.courses.models import Course
from apps.crm.intake import intake
from apps.crm.models import Enquiry
from apps.fleet.models import Vehicle
from apps.learners.models import Enrollment, Learner
from apps.lessons.booking import (
    BookingError,
    SlotTaken,
    book_lesson,
    learner_progress,
    cancel_lesson,
)
from apps.lessons.slots import lesson_duration_minutes, lesson_hours

from .models import Lesson, LessonReport, SkillRating


def at_ten(days):
    """10 am some days from now, so the tests pass at any time of day."""
    return timezone.localtime(timezone.now() + timedelta(days=days)).replace(hour=10, minute=0, second=0, microsecond=0)


class LessonDurationTests(SimpleTestCase):
    def test_sessions_are_whole_hours(self):
        self.assertEqual(lesson_duration_minutes(Vehicle.VehicleType.CAR), 60)
        self.assertEqual(lesson_duration_minutes(Vehicle.VehicleType.SCOOTER), 60)
        start = timezone.now()
        self.assertEqual(lesson_hours(start, start + timedelta(minutes=45)), 1)
        self.assertEqual(lesson_hours(start, start + timedelta(hours=2)), 2)


class LessonConstraintTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.learner_user = User.objects.create_user(
            username="learner_lsn",
            password="TestPassword!123",
            email="learner_lsn@test.local",
            phone="+919933000001",
            role=User.Role.LEARNER,
        )
        self.instructor = User.objects.create_user(
            username="instructor_lsn",
            password="TestPassword!123",
            email="instructor_lsn@test.local",
            phone="+919933000002",
            role=User.Role.INSTRUCTOR,
            gender=User.Gender.MALE,
        )
        self.other_instructor = User.objects.create_user(
            username="instructor_lsn2",
            password="TestPassword!123",
            email="instructor_lsn2@test.local",
            phone="+919933000003",
            role=User.Role.INSTRUCTOR,
            gender=User.Gender.FEMALE,
        )
        InstructorProfile.objects.create(
            user=self.instructor,
            shift=InstructorProfile.Shift.BOTH,
            teaches_car=True,
            teaches_scooter=True,
        )
        InstructorProfile.objects.create(
            user=self.other_instructor,
            shift=InstructorProfile.Shift.BOTH,
            teaches_car=True,
            teaches_scooter=True,
        )
        self.parent_other = User.objects.create_user(
            username="parent_unlinked",
            password="TestPassword!123",
            email="pu@test.local",
            phone="+919933000004",
            role=User.Role.PARENT,
        )
        self.learner = Learner.objects.create(user=self.learner_user)
        self.course = Course.objects.create(
            code=Course.Code.CAR_LEARNER,
            name="Car Learner",
            vehicle_type=Course.VehicleType.CAR,
            price_paise=750000,
            pricing=Course.Pricing.PER_COURSE,
            lesson_count=1,
            lesson_minutes=45,
            extra_lesson_price_paise=45000,
        )
        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course,
            lessons_total=1,
            start_date=timezone.localdate(),
            price_paise=750000,
        )
        self.vehicle = Vehicle.objects.create(
            name="Car Lesson Test",
            registration_number="MH12FG9901",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Maruti Suzuki Swift",
            is_dual_control=True,
            odometer_km=12000,
        )
        self.vehicle2 = Vehicle.objects.create(
            name="Car Lesson Test 2",
            registration_number="MH12FG9902",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Hyundai i20",
            is_dual_control=True,
            odometer_km=8000,
        )

    def test_lesson_end_before_start_rejected_by_db(self):
        now = timezone.now()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Lesson.objects.create(
                    learner=self.learner,
                    instructor=self.instructor,
                    vehicle=self.vehicle,
                    start=now,
                    end=now - timedelta(minutes=30),
                )

    def test_skill_rating_score_of_6_rejected(self):
        now = timezone.now()
        lesson = Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now,
            end=now + timedelta(minutes=45),
        )
        report = LessonReport.objects.create(
            lesson=lesson,
            notes="Good progress",
            written_by=self.instructor,
        )
        rating = SkillRating(report=report, skill=SkillRating.Skill.STEERING, score=6)
        with self.assertRaises(ValidationError):
            rating.full_clean()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SkillRating.objects.create(report=report, skill=SkillRating.Skill.STEERING, score=6)

    def test_skill_rating_unique_per_report_and_skill(self):
        now = timezone.now()
        lesson = Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now,
            end=now + timedelta(minutes=45),
        )
        report = LessonReport.objects.create(lesson=lesson, written_by=self.instructor)
        SkillRating.objects.create(report=report, skill=SkillRating.Skill.BRAKING, score=4)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SkillRating.objects.create(report=report, skill=SkillRating.Skill.BRAKING, score=5)

    def test_lesson_needs_learner_or_enquiry(self):
        now = timezone.now()
        enquiry, _ = intake(phone="9876500999", name="Trial Person", source=Enquiry.Source.CALL)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Lesson.objects.create(
                    instructor=self.instructor,
                    vehicle=self.vehicle,
                    start=now,
                    end=now + timedelta(minutes=45),
                    kind=Lesson.Kind.TRIAL,
                )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Lesson.objects.create(
                    learner=self.learner,
                    enquiry=enquiry,
                    instructor=self.instructor,
                    vehicle=self.vehicle,
                    start=now,
                    end=now + timedelta(minutes=45),
                    kind=Lesson.Kind.TRIAL,
                )
        trial = Lesson.objects.create(
            enquiry=enquiry,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now,
            end=now + timedelta(minutes=45),
            kind=Lesson.Kind.TRIAL,
        )
        self.assertEqual(trial.enquiry_id, enquiry.id)
        self.assertIsNone(trial.learner_id)

    def test_overlap_constraints_and_back_to_back_allowed(self):
        base = at_ten(1)
        first = Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=base,
            end=base + timedelta(minutes=45),
            status=Lesson.Status.SCHEDULED,
        )
        # Overlapping instructor -> IntegrityError
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Lesson.objects.create(
                    learner=self.learner,
                    instructor=self.instructor,
                    vehicle=self.vehicle2,
                    start=base + timedelta(minutes=15),
                    end=base + timedelta(minutes=60),
                    status=Lesson.Status.SCHEDULED,
                )
        # Overlapping vehicle -> IntegrityError
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Lesson.objects.create(
                    learner=self.learner,
                    instructor=self.other_instructor,
                    vehicle=self.vehicle,
                    start=base + timedelta(minutes=15),
                    end=base + timedelta(minutes=60),
                    status=Lesson.Status.SCHEDULED,
                )
        # Back-to-back allowed
        Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=base + timedelta(minutes=45),
            end=base + timedelta(minutes=90),
            status=Lesson.Status.SCHEDULED,
        )
        # Cancelled lesson does not block
        first.status = Lesson.Status.CANCELLED
        first.save(update_fields=["status"])
        Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=base,
            end=base + timedelta(minutes=45),
            status=Lesson.Status.SCHEDULED,
        )

    def test_late_cancel_counts_and_extra_requires_fee(self):
        soon = at_ten(1)
        lesson = book_lesson(
            self.learner,
            soon,
            Vehicle.VehicleType.CAR,
            instructor=self.instructor,
            vehicle=self.vehicle,
            enrollment=self.enrollment,
        )
        cancel_lesson(lesson, now=soon - timedelta(hours=1))
        lesson.refresh_from_db()
        self.assertEqual(lesson.status, Lesson.Status.LATE_CANCELLED)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.lessons_used, 1)

        later = at_ten(2)
        with self.assertRaises(BookingError):
            book_lesson(
                self.learner,
                later,
                Vehicle.VehicleType.CAR,
                instructor=self.instructor,
                vehicle=self.vehicle,
                kind=Lesson.Kind.REGULAR,
                enrollment=self.enrollment,
            )
        progress = learner_progress(self.learner)["courses"][0]
        self.assertEqual((progress["used"], progress["booked"], progress["left"]), (1, 0, 0))
        # The school sets the price of an extra hour on the course.
        Course.objects.filter(pk=self.enrollment.course_id).update(extra_lesson_price_paise=52000)
        self.enrollment.refresh_from_db()
        extra = book_lesson(
            self.learner,
            later,
            Vehicle.VehicleType.CAR,
            instructor=self.instructor,
            vehicle=self.vehicle,
            kind=Lesson.Kind.EXTRA,
            enrollment=self.enrollment,
        )
        self.assertEqual(extra.extra_fee_paise, 52000)

    def test_double_booking_raises_slot_taken_and_permissions(self):
        when = at_ten(1)
        lesson = book_lesson(
            self.learner,
            when,
            Vehicle.VehicleType.CAR,
            instructor=self.instructor,
            vehicle=self.vehicle,
            kind=Lesson.Kind.EXTRA,
            enrollment=self.enrollment,
        )
        with self.assertRaises(SlotTaken):
            book_lesson(
                self.learner,
                when,
                Vehicle.VehicleType.CAR,
                instructor=self.instructor,
                vehicle=self.vehicle2,
                kind=Lesson.Kind.EXTRA,
                enrollment=self.enrollment,
            )

        self.client.force_authenticate(user=self.other_instructor)
        self.assertEqual(
            self.client.post(f"/api/lessons/{lesson.id}/report", {"notes": "x"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.parent_other)
        self.assertEqual(
            self.client.get(f"/api/learners/{self.learner.id}/progress").status_code,
            status.HTTP_403_FORBIDDEN,
        )


class HourBookingTests(LessonConstraintTests):
    """Sessions are booked from one hour to another and use that many course hours."""

    def _next_hour(self, days=1, hour=9):
        tz = timezone.get_current_timezone()
        d = timezone.localdate() + timedelta(days=days)
        return timezone.make_aware(timezone.datetime(d.year, d.month, d.day, hour, 0), tz)

    def test_two_hour_session_uses_two_hours(self):
        self.enrollment.lessons_total = 5
        self.enrollment.save()
        lesson = book_lesson(self.learner, self._next_hour(), Vehicle.VehicleType.CAR, hours=2)
        self.assertEqual(lesson.end - lesson.start, timedelta(hours=2))

    def test_cannot_book_more_hours_than_left(self):
        self.enrollment.lessons_total = 2
        self.enrollment.save()
        book_lesson(self.learner, self._next_hour(hour=7), Vehicle.VehicleType.CAR, hours=1)
        with self.assertRaisesMessage(BookingError, "Only 1 course hour left"):
            book_lesson(self.learner, self._next_hour(hour=10), Vehicle.VehicleType.CAR, hours=2)

    def test_api_rejects_start_off_the_hour(self):
        self.client.force_authenticate(self.learner_user)
        start = self._next_hour() + timedelta(minutes=30)
        res = self.client.post(
            "/api/lessons", {"start": start.isoformat(), "vehicle_type": "CAR", "hours": 1}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_slots_are_on_the_hour(self):
        from apps.lessons.slots import find_slots

        slots = find_slots(timezone.localdate() + timedelta(days=1), "CAR", hours=2)
        self.assertTrue(slots)
        for s in slots:
            start = timezone.localtime(timezone.datetime.fromisoformat(s["start"]))
            self.assertEqual(start.minute, 0)


class SmartBookingTests(TestCase):
    """Fair instructor choice and a waitlist that fills itself."""

    def setUp(self):
        from apps.accounts.models import InstructorProfile
        from apps.fleet.models import Vehicle as V

        self.V = V
        self.busy = User.objects.create_user(username="a_busy", password="x", role=User.Role.INSTRUCTOR,
                                             phone="+919966100001")
        self.idle = User.objects.create_user(username="b_idle", password="x", role=User.Role.INSTRUCTOR,
                                             phone="+919966100002")
        for u in (self.busy, self.idle):
            InstructorProfile.objects.create(user=u, teaches_car=True)
        self.car1 = V.objects.create(name="C1", registration_number="MH12WL0001",
                                     vehicle_type=V.VehicleType.CAR, make_model="Swift")
        self.car2 = V.objects.create(name="C2", registration_number="MH12WL0002",
                                     vehicle_type=V.VehicleType.CAR, make_model="Swift")
        self.day = timezone.localdate() + timedelta(days=2)
        tz = timezone.get_current_timezone()
        self.at = lambda h: timezone.make_aware(datetime.combine(self.day, time(h)), tz)
        self.l1 = self._learner("wl1")
        self.l2 = self._learner("wl2")

    def _learner(self, name):
        n = len(name) + sum(map(ord, name))
        u = User.objects.create_user(username=name, password="x", role=User.Role.LEARNER,
                                     phone=f"+91997710{n:04d}")
        return Learner.objects.create(user=u)

    def test_least_busy_instructor_gets_the_booking(self):
        Lesson.objects.create(learner=self.l1, instructor=self.busy, vehicle=self.car1,
                              start=self.at(7), end=self.at(9), status=Lesson.Status.SCHEDULED,
                              kind=Lesson.Kind.TRIAL)
        lesson = book_lesson(self.l2, self.at(10), self.V.VehicleType.CAR, kind=Lesson.Kind.TRIAL)
        self.assertEqual(lesson.instructor_id, self.idle.id)

    def test_cancelled_time_goes_to_first_learner_waiting(self):
        from apps.lessons.models import WaitlistEntry
        from apps.lessons.waitlist import fill_from_waitlist

        self.car2.delete()
        self.idle.delete()
        # Fill the only car all day.
        taken = []
        for h in range(6, 20):
            taken.append(Lesson.objects.create(
                learner=self.l1, instructor=self.busy, vehicle=self.car1, start=self.at(h),
                end=self.at(h + 1) if h < 19 else self.at(19) + timedelta(hours=1),
                status=Lesson.Status.SCHEDULED, kind=Lesson.Kind.TRIAL))
        course = Course.objects.create(
            code=Course.Code.CAR_LEARNER, name="Car", vehicle_type=Course.VehicleType.CAR,
            price_paise=100, pricing=Course.Pricing.PER_COURSE, lesson_count=10, lesson_minutes=60, extra_lesson_price_paise=45000,
        )
        Enrollment.objects.create(learner=self.l2, course=course, lessons_total=10,
                                  start_date=timezone.localdate(), price_paise=100)
        entry = WaitlistEntry.objects.create(learner=self.l2, on_date=self.day, from_hour=9, to_hour=13)
        self.assertEqual(fill_from_waitlist(self.day), [])
        taken[4].status = Lesson.Status.CANCELLED  # 10 am frees up
        taken[4].save()
        booked = fill_from_waitlist(self.day)
        self.assertEqual(len(booked), 1)
        self.assertEqual(booked[0].start, self.at(10))
        entry.refresh_from_db()
        self.assertEqual(entry.status, WaitlistEntry.Status.BOOKED)


class WaitlistApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.u = User.objects.create_user(username="wa1", password="x", role=User.Role.LEARNER,
                                          phone="+919977200001")
        learner = Learner.objects.create(user=self.u)
        course = Course.objects.create(
            code=Course.Code.CAR_LEARNER, name="Car", vehicle_type=Course.VehicleType.CAR,
            price_paise=100, pricing=Course.Pricing.PER_COURSE, lesson_count=10, lesson_minutes=60,
            extra_lesson_price_paise=45000,
        )
        Enrollment.objects.create(learner=learner, course=course, lessons_total=10,
                                  start_date=timezone.localdate(), price_paise=100)
        self.day = (timezone.localdate() + timedelta(days=3)).isoformat()

    def test_join_see_place_and_leave(self):
        self.client.force_authenticate(user=self.u)
        res = self.client.post("/api/lessons/waitlist", {"on_date": self.day, "hours": 2,
                                                        "from_hour": 9, "to_hour": 13}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.json()["place"], 1)
        again = self.client.post("/api/lessons/waitlist", {"on_date": self.day}, format="json")
        self.assertEqual(again.status_code, 409)
        self.assertEqual(len(self.client.get("/api/lessons/waitlist").json()), 1)
        self.assertEqual(self.client.delete(f"/api/lessons/waitlist/{res.json()['id']}").status_code, 204)
        self.assertEqual(self.client.get("/api/lessons/waitlist").json(), [])

    def test_bad_times_and_other_people_refused(self):
        self.client.force_authenticate(user=self.u)
        bad = self.client.post("/api/lessons/waitlist", {"on_date": self.day, "hours": 3,
                                                        "from_hour": 18, "to_hour": 20}, format="json")
        self.assertEqual(bad.status_code, 400)
        mine = self.client.post("/api/lessons/waitlist", {"on_date": self.day}, format="json").json()
        other = User.objects.create_user(username="wa2", password="x", role=User.Role.LEARNER,
                                         phone="+919977200002")
        self.client.force_authenticate(user=other)
        self.assertEqual(self.client.delete(f"/api/lessons/waitlist/{mine['id']}").status_code, 404)


class NoShowAndBookingNoticeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            username="ns_staff", password="x", role=User.Role.STAFF, phone="+919977300001"
        )
        self.inst1 = User.objects.create_user(
            username="ns_inst1", password="x", role=User.Role.INSTRUCTOR, phone="+919977300002"
        )
        InstructorProfile.objects.create(user=self.inst1, teaches_car=True)
        self.inst2 = User.objects.create_user(
            username="ns_inst2", password="x", role=User.Role.INSTRUCTOR, phone="+919977300003"
        )
        InstructorProfile.objects.create(user=self.inst2, teaches_car=True)
        self.learner_user = User.objects.create_user(
            username="ns_learner", password="x", role=User.Role.LEARNER, phone="+919977300004"
        )
        self.learner = Learner.objects.create(user=self.learner_user)
        self.course = Course.objects.create(
            code=Course.Code.CAR_LEARNER,
            name="Car",
            vehicle_type=Course.VehicleType.CAR,
            price_paise=100,
            pricing=Course.Pricing.PER_COURSE,
            lesson_count=5,
            lesson_minutes=60,
            extra_lesson_price_paise=45000,
        )
        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course,
            lessons_total=5,
            start_date=timezone.localdate(),
            price_paise=100,
        )
        self.vehicle = Vehicle.objects.create(
            name="Swift NS",
            registration_number="MH12NS0001",
            vehicle_type=Course.VehicleType.CAR,
            make_model="Maruti Suzuki Swift",
            is_dual_control=True,
            odometer_km=10000,
        )
        day = timezone.localdate() + timedelta(days=2)
        self.start1 = timezone.make_aware(datetime.combine(day, time(9, 0)))
        self.start2 = timezone.make_aware(datetime.combine(day, time(11, 0)))

    def _book(self):
        with self.captureOnCommitCallbacks(execute=True):
            return book_lesson(
                learner=self.learner,
                start=self.start1,
                vehicle_type=Vehicle.VehicleType.CAR,
                enrollment=self.enrollment,
                instructor=self.inst1,
                vehicle=self.vehicle,
            )

    def test_booking_emails_verified_learner_and_adds_notice(self):
        from django.core import mail

        from apps.notifications.models import Notice

        self.learner_user.email = "learner@example.com"
        self.learner_user.email_verified = True
        self.learner_user.email_reminders = True
        self.learner_user.save()
        self._book()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["learner@example.com"])
        self.assertEqual(mail.outbox[0].subject, "Your lesson is booked")
        self.assertIn("Lesson booked for", mail.outbox[0].body)
        self.assertEqual(Notice.objects.filter(user=self.learner_user).count(), 1)

    def test_booking_without_usable_email_still_leaves_notice_only(self):
        from django.core import mail

        from apps.notifications.models import Notice

        for email, verified, reminders in (
            ("learner@example.com", True, False),
            ("learner@example.com", False, True),
            ("", True, True),
        ):
            Notice.objects.all().delete()
            mail.outbox.clear()
            self.learner_user.email = email
            self.learner_user.email_verified = verified
            self.learner_user.email_reminders = reminders
            self.learner_user.save()
            Lesson.objects.filter(learner=self.learner).delete()
            self._book()
            self.assertEqual(len(mail.outbox), 0)
            self.assertEqual(Notice.objects.filter(user=self.learner_user).count(), 1)

    def test_mail_server_failure_never_breaks_booking(self):
        from unittest.mock import patch

        self.learner_user.email = "learner@example.com"
        self.learner_user.email_verified = True
        self.learner_user.save()
        with patch("apps.notifications.senders.send_mail", side_effect=OSError("smtp down")):
            lesson = self._book()
        self.assertEqual(lesson.status, Lesson.Status.SCHEDULED)

    def test_no_show_permissions_forfeit_and_double_call(self):
        lesson1 = book_lesson(
            learner=self.learner,
            start=self.start1,
            vehicle_type=Vehicle.VehicleType.CAR,
            enrollment=self.enrollment,
            instructor=self.inst1,
            vehicle=self.vehicle,
        )
        lesson2 = book_lesson(
            learner=self.learner,
            start=self.start2,
            vehicle_type=Vehicle.VehicleType.CAR,
            enrollment=self.enrollment,
            instructor=self.inst1,
            vehicle=self.vehicle,
        )

        # A future lesson cannot be marked yet
        self.client.force_authenticate(user=self.staff)
        early = self.client.post(f"/api/lessons/{lesson1.id}/no-show")
        self.assertEqual(early.status_code, status.HTTP_400_BAD_REQUEST)
        # Move both lessons into the past so they can be marked
        for l in (lesson1, lesson2):
            Lesson.objects.filter(pk=l.pk).update(
                start=l.start - timedelta(days=3), end=l.end - timedelta(days=3)
            )

        # Unrelated instructor cannot mark no-show
        self.client.force_authenticate(user=self.inst2)
        res = self.client.post(f"/api/lessons/{lesson1.id}/no-show")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # Assigned instructor can mark no-show and forfeit credit
        self.client.force_authenticate(user=self.inst1)
        res = self.client.post(f"/api/lessons/{lesson1.id}/no-show")
        self.assertEqual(res.status_code, status.HTTP_200_OK, res.content)
        self.assertEqual(res.json()["status"], Lesson.Status.NO_SHOW)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.lessons_used, 1)

        # Marking again returns 400
        again = self.client.post(f"/api/lessons/{lesson1.id}/no-show")
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

        # Staff can mark no-show on any scheduled lesson
        self.client.force_authenticate(user=self.staff)
        res2 = self.client.post(f"/api/lessons/{lesson2.id}/no-show")
        self.assertEqual(res2.status_code, status.HTTP_200_OK, res2.content)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.lessons_used, 2)
