from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class LicenceRecord(BaseModel):
    # TODO(core): 30-day wait and 6-month expiry rules
    class Stage(models.TextChoices):
        DOCS_PENDING = "DOCS_PENDING", "Docs Pending"
        DOCS_COLLECTED = "DOCS_COLLECTED", "Docs Collected"
        LL_APPLIED = "LL_APPLIED", "LL Applied"
        LL_ISSUED = "LL_ISSUED", "LL Issued"
        TEST_BOOKED = "TEST_BOOKED", "Test Booked"
        PASSED = "PASSED", "Passed"
        FAILED = "FAILED", "Failed"

    learner = models.OneToOneField(
        "learners.Learner",
        on_delete=models.CASCADE,
        related_name="licence_record",
    )
    stage = models.CharField(
        max_length=20,
        choices=Stage.choices,
        default=Stage.DOCS_PENDING,
    )
    ll_number = models.CharField(max_length=32, blank=True)
    ll_issued_on = models.DateField(null=True, blank=True)
    ll_expires_on = models.DateField(null=True, blank=True)
    dl_test_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["learner__user__username"]

    def __str__(self):
        return f"{self.learner} - {self.stage}"


class TestAttempt(BaseModel):
    class Result(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PASSED = "PASSED", "Passed"
        FAILED = "FAILED", "Failed"

    licence = models.ForeignKey(
        LicenceRecord,
        on_delete=models.CASCADE,
        related_name="test_attempts",
    )
    test_date = models.DateField()
    vehicle = models.ForeignKey(
        "fleet.Vehicle",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="test_attempts",
    )
    result = models.CharField(
        max_length=20,
        choices=Result.choices,
        default=Result.PENDING,
    )
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["-test_date", "-created_at"]

    def __str__(self):
        return f"{self.licence.learner} test on {self.test_date} ({self.result})"


class MockQuestion(BaseModel):
    class Category(models.TextChoices):
        SIGNS = "SIGNS", "Signs"
        RULES = "RULES", "Rules"
        SAFETY = "SAFETY", "Safety"

    text = models.TextField()
    options = models.JSONField(default=list)
    correct_index = models.PositiveSmallIntegerField()
    category = models.CharField(max_length=20, choices=Category.choices)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category", "created_at"]

    def __str__(self):
        return f"[{self.category}] {self.text[:60]}"


class MockTestAttempt(BaseModel):
    learner = models.ForeignKey(
        "learners.Learner",
        on_delete=models.CASCADE,
        related_name="mock_test_attempts",
    )
    score = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    taken_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-taken_at"]

    def __str__(self):
        return f"{self.learner} - {self.score}/{self.total}"
