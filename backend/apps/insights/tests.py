from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.crm.intake import intake
from apps.crm.models import Enquiry
from apps.learners.models import Learner
from apps.licensing.models import LicenceRecord, TestAttempt


class InsightsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            username="ins_owner",
            password="StrongTestPass!123",
            email="io@test.local",
            phone="+919933100001",
            role=User.Role.OWNER,
        )
        self.staff = User.objects.create_user(
            username="ins_staff",
            password="StrongTestPass!123",
            email="is@test.local",
            phone="+919933100002",
            role=User.Role.STAFF,
        )

    def test_summary_is_403_for_staff(self):
        self.client.force_authenticate(user=self.staff)
        self.assertEqual(
            self.client.get("/api/insights/summary").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_pass_rate_uses_first_attempt_and_conversion_uses_date_range(self):
        lrn_user = User.objects.create_user(
            username="ins_lrn",
            password="StrongTestPass!123",
            email="il@test.local",
            phone="+919933100003",
            role=User.Role.LEARNER,
        )
        learner = Learner.objects.create(user=lrn_user)
        lic = LicenceRecord.objects.create(learner=learner, stage=LicenceRecord.Stage.PASSED)
        TestAttempt.objects.create(
            licence=lic,
            test_date=timezone.localdate() - timedelta(days=10),
            result=TestAttempt.Result.FAILED,
        )
        TestAttempt.objects.create(
            licence=lic,
            test_date=timezone.localdate() - timedelta(days=1),
            result=TestAttempt.Result.PASSED,
        )

        old_e, _ = intake(phone="9876590001", name="Old", source=Enquiry.Source.CALL)
        Enquiry.objects.filter(pk=old_e.pk).update(created_at=timezone.now() - timedelta(days=60))
        intake(phone="9876590002", name="Recent", source=Enquiry.Source.GOOGLE)

        self.client.force_authenticate(user=self.owner)
        today = timezone.localdate()
        res = self.client.get(
            f"/api/insights/summary?from={(today - timedelta(days=5)).isoformat()}&to={today.isoformat()}"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()
        self.assertEqual(data["first_try_pass_rate"]["value"], 0.0)
        self.assertEqual(data["conversion"]["value"], 1)
