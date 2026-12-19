from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import RangeOperators
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Func, Q, Value

from apps.core.models import BaseModel


class Lesson(BaseModel):
    class Kind(models.TextChoices):
        TRIAL = "TRIAL", "Trial"
        REGULAR = "REGULAR", "Regular"
        EXTRA = "EXTRA", "Extra"
        REFRESHER = "REFRESHER", "Refresher"
        TEST_DAY = "TEST_DAY", "Test Day"

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"
        LATE_CANCELLED = "LATE_CANCELLED", "Late Cancelled"
        NO_SHOW = "NO_SHOW", "No Show"

    learner = models.ForeignKey(
        "learners.Learner",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="lessons",
    )
    enquiry = models.ForeignKey(
        "crm.Enquiry",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="trial_lessons",
    )
    enrollment = models.ForeignKey(
        "learners.Enrollment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lessons",
    )
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="instructor_lessons",
        limit_choices_to={"role": "INSTRUCTOR"},
    )
    vehicle = models.ForeignKey(
        "fleet.Vehicle",
        on_delete=models.PROTECT,
        related_name="lessons",
    )
    start = models.DateTimeField()
    end = models.DateTimeField()
    kind = models.CharField(
        max_length=20,
        choices=Kind.choices,
        default=Kind.REGULAR,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )
    extra_fee_paise = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    pickup_required = models.BooleanField(default=False)
    pickup_address = models.TextField(blank=True)

    class Meta:
        ordering = ["-start"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end__gt=F("start")),
                name="lesson_end_after_start",
            ),
            models.CheckConstraint(
                condition=(
                    (Q(learner__isnull=False) & Q(enquiry__isnull=True))
                    | (Q(learner__isnull=True) & Q(enquiry__isnull=False))
                ),
                name="lesson_learner_xor_enquiry",
            ),
            ExclusionConstraint(
                name="exclude_overlapping_instructor_lessons",
                expressions=[
                    ("instructor", RangeOperators.EQUAL),
                    (
                        Func(F("start"), F("end"), Value("[)"), function="tstzrange"),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=Q(status="SCHEDULED"),
            ),
            ExclusionConstraint(
                name="exclude_overlapping_vehicle_lessons",
                expressions=[
                    ("vehicle", RangeOperators.EQUAL),
                    (
                        Func(F("start"), F("end"), Value("[)"), function="tstzrange"),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=Q(status="SCHEDULED"),
            ),
        ]

    def __str__(self):
        subject = self.learner or self.enquiry
        return f"{subject} with {self.instructor} ({self.start:%Y-%m-%d %H:%M})"


class LessonReport(BaseModel):
    lesson = models.OneToOneField(
        Lesson,
        on_delete=models.CASCADE,
        related_name="report",
    )
    notes = models.TextField(blank=True)
    written_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="lesson_reports",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Report for {self.lesson}"


class SkillRating(BaseModel):
    class Skill(models.TextChoices):
        STEERING = "STEERING", "Steering"
        CLUTCH_CONTROL = "CLUTCH_CONTROL", "Clutch Control"
        GEAR_CHANGE = "GEAR_CHANGE", "Gear Change"
        BRAKING = "BRAKING", "Braking"
        MIRRORS_SIGNALS = "MIRRORS_SIGNALS", "Mirrors & Signals"
        LANE_DISCIPLINE = "LANE_DISCIPLINE", "Lane Discipline"
        REVERSE_PARKING = "REVERSE_PARKING", "Reverse Parking"
        PARALLEL_PARKING = "PARALLEL_PARKING", "Parallel Parking"
        HILL_START = "HILL_START", "Hill Start"
        ROUNDABOUTS = "ROUNDABOUTS", "Roundabouts"
        TRAFFIC_RULES = "TRAFFIC_RULES", "Traffic Rules"

    report = models.ForeignKey(
        LessonReport,
        on_delete=models.CASCADE,
        related_name="ratings",
    )
    skill = models.CharField(max_length=32, choices=Skill.choices)
    score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    class Meta:
        ordering = ["skill"]
        constraints = [
            models.CheckConstraint(
                condition=Q(score__gte=1) & Q(score__lte=5),
                name="skill_rating_score_1_to_5",
            ),
            models.UniqueConstraint(
                fields=["report", "skill"],
                name="uniq_report_skill",
            ),
        ]

    def __str__(self):
        return f"{self.skill}: {self.score}/5"
