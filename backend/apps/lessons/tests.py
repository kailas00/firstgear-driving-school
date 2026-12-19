from datetime import date, timedelta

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
    EXTRA_LESSON_FEE_PAISE,
    BookingError,
    SlotTaken,
    book_lesson,
    cancel_lesson,
)
from apps.lessons.slots import lesson_duration_minutes, lesson_hours

from .models import Lesson, LessonReport, SkillRating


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
            start_date=date.today(),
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
        base = timezone.now() + timedelta(days=1)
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
        soon = timezone.now() + timedelta(hours=1)
        lesson = book_lesson(
            self.learner,
            soon,
            Vehicle.VehicleType.CAR,
            instructor=self.instructor,
            vehicle=self.vehicle,
            enrollment=self.enrollment,
        )
        cancel_lesson(lesson)
        lesson.refresh_from_db()
        self.assertEqual(lesson.status, Lesson.Status.LATE_CANCELLED)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.lessons_used, 1)

        later = timezone.now() + timedelta(days=2)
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
        extra = book_lesson(
            self.learner,
            later,
            Vehicle.VehicleType.CAR,
            instructor=self.instructor,
            vehicle=self.vehicle,
            kind=Lesson.Kind.EXTRA,
            enrollment=self.enrollment,
        )
        self.assertEqual(extra.extra_fee_paise, EXTRA_LESSON_FEE_PAISE)

    def test_double_booking_raises_slot_taken_and_permissions(self):
        when = timezone.now() + timedelta(days=1)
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
