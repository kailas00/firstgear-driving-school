from datetime import timedelta

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.learners.models import Learner
from apps.licensing.models import MockQuestion
from apps.practice.services import (
    PracticeError,
    compute_readiness_value,
    grade_session,
    start_session,
)


class ReadinessMathTests(SimpleTestCase):
    def test_readiness_combines_50_50_and_fallback(self):
        val, note = compute_readiness_value(80.0, 4.0)  # 4/5 = 80%
        self.assertEqual(val, 80.0)
        self.assertEqual(note, "")

        val2, note2 = compute_readiness_value(70.0, None)
        self.assertEqual(val2, 70.0)
        self.assertEqual(note2, "No lesson ratings yet")


class PracticeApiTests(TestCase):
    def setUp(self):
        call_command("seed_questions")
        self.client = APIClient()
        self.lrn1_user = User.objects.create_user(
            username="pr_lrn1",
            password="StrongTestPass!123",
            email="pl1@test.local",
            phone="+919911100001",
            role=User.Role.LEARNER,
        )
        self.lrn2_user = User.objects.create_user(
            username="pr_lrn2",
            password="StrongTestPass!123",
            email="pl2@test.local",
            phone="+919911100002",
            role=User.Role.LEARNER,
        )
        self.unlinked_parent = User.objects.create_user(
            username="pr_par",
            password="StrongTestPass!123",
            email="pp@test.local",
            phone="+919911100003",
            role=User.Role.PARENT,
        )
        self.lrn1 = Learner.objects.create(user=self.lrn1_user)
        Learner.objects.create(user=self.lrn2_user)

    def test_start_hides_correct_index_and_submit_rules(self):
        self.client.force_authenticate(user=self.lrn1_user)
        res = self.client.post("/api/practice/tests")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        data = res.json()
        self.assertEqual(len(data["questions"]), 15)
        for q in data["questions"]:
            self.assertNotIn("correct_index", q)

        session_id = data["session_id"]
        answers = [
            {
                "question_id": q["id"],
                "chosen_index": MockQuestion.objects.get(pk=q["id"]).correct_index,
            }
            for q in data["questions"]
        ]
        # Other learner cannot submit
        self.client.force_authenticate(user=self.lrn2_user)
        self.assertEqual(
            self.client.post(
                f"/api/practice/tests/{session_id}/submit",
                {"answers": answers},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Owner submits -> 100% pass
        self.client.force_authenticate(user=self.lrn1_user)
        sub = self.client.post(
            f"/api/practice/tests/{session_id}/submit",
            {"answers": answers},
            format="json",
        )
        self.assertEqual(sub.status_code, status.HTTP_200_OK)
        self.assertEqual(sub.json()["score"], 15)
        self.assertTrue(sub.json()["passed"])

        # Double submit refused
        self.assertEqual(
            self.client.post(
                f"/api/practice/tests/{session_id}/submit",
                {"answers": answers},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_timeout_and_foreign_question_refused(self):
        session, qs = start_session(self.lrn1, now=timezone.now() - timedelta(minutes=12))
        with self.assertRaises(PracticeError):
            grade_session(session, [])

        s2, _ = start_session(self.lrn1)
        foreign = MockQuestion.objects.exclude(id__in=s2.question_ids).first()
        with self.assertRaises(PracticeError):
            grade_session(s2, [{"question_id": str(foreign.id), "chosen_index": 0}])

    def test_readiness_permissions_and_seed_idempotent(self):
        self.client.force_authenticate(user=self.unlinked_parent)
        self.assertEqual(
            self.client.get(f"/api/practice/readiness/{self.lrn1.id}").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        count1 = MockQuestion.objects.count()
        call_command("seed_questions")
        self.assertEqual(MockQuestion.objects.count(), count1)
        self.assertGreaterEqual(count1, 30)
