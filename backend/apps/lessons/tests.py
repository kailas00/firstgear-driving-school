from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.fleet.models import Vehicle
from apps.learners.models import Learner

from .models import Lesson, LessonReport, SkillRating


class LessonConstraintTests(TestCase):
    def setUp(self):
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
        )
        self.learner = Learner.objects.create(user=self.learner_user)
        self.vehicle = Vehicle.objects.create(
            name="Car Lesson Test",
            registration_number="MH12FG9901",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Maruti Suzuki Swift",
            is_dual_control=True,
            odometer_km=12000,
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

        rating = SkillRating(
            report=report,
            skill=SkillRating.Skill.STEERING,
            score=6,
        )
        with self.assertRaises(ValidationError):
            rating.full_clean()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SkillRating.objects.create(
                    report=report,
                    skill=SkillRating.Skill.STEERING,
                    score=6,
                )

    def test_skill_rating_unique_per_report_and_skill(self):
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
            written_by=self.instructor,
        )
        SkillRating.objects.create(
            report=report,
            skill=SkillRating.Skill.BRAKING,
            score=4,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SkillRating.objects.create(
                    report=report,
                    skill=SkillRating.Skill.BRAKING,
                    score=5,
                )
