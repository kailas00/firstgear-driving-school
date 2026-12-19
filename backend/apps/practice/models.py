from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class PracticeSession(BaseModel):
    learner = models.ForeignKey(
        "learners.Learner",
        on_delete=models.CASCADE,
        related_name="practice_sessions",
    )
    question_ids = models.JSONField(default=list)
    started_at = models.DateTimeField(default=timezone.now)
    submitted_at = models.DateTimeField(null=True, blank=True)
    attempt = models.OneToOneField(
        "licensing.MockTestAttempt",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="practice_session",
    )

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"PracticeSession({self.learner_id}, submitted={bool(self.submitted_at)})"


class MockAnswer(BaseModel):
    attempt = models.ForeignKey(
        "licensing.MockTestAttempt",
        on_delete=models.CASCADE,
        related_name="answers",
    )
    question = models.ForeignKey(
        "licensing.MockQuestion",
        on_delete=models.PROTECT,
        related_name="mock_answers",
    )
    chosen_index = models.PositiveSmallIntegerField(null=True, blank=True)
    correct = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["attempt", "question"],
                name="uniq_attempt_question_answer",
            ),
        ]

    def __str__(self):
        return f"Answer({self.attempt_id}, q={self.question_id}, correct={self.correct})"
