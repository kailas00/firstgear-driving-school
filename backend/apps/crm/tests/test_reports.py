from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import AuditLog
from apps.courses.models import Course
from apps.crm.conversion import convert
from apps.crm.intake import intake
from apps.crm.models import Enquiry, TrialRequest, TrialWindow
from apps.crm.pipeline import change_status
from apps.crm.reports import crm_summary


class CrmReportsAndSeedTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.today = timezone.localdate()
        self.owner = User.objects.create_user(
            username="owner",
            password="TestPassword!123",
            email="owner@test.local",
            phone="+919977000001",
            role=User.Role.OWNER,
        )
        self.staff1 = User.objects.create_user(
            username="staff1",
            password="TestPassword!123",
            email="staff1@test.local",
            phone="+919977000002",
            role=User.Role.STAFF,
        )
        self.staff2 = User.objects.create_user(
            username="staff2",
            password="TestPassword!123",
            email="staff2@test.local",
            phone="+919977000003",
            role=User.Role.STAFF,
        )
        for code, name, vtype, mins in (
            (Course.Code.TWO_WHEELER, "Two-Wheeler", Course.VehicleType.SCOOTER, 30),
            (Course.Code.CAR_LEARNER, "Car Learner", Course.VehicleType.CAR, 45),
            (Course.Code.CAR_LICENCE, "Car + Licence", Course.VehicleType.CAR, 45),
            (Course.Code.REFRESHER, "Refresher", Course.VehicleType.CAR, 60),
        ):
            Course.objects.create(
                code=code,
                name=name,
                vehicle_type=vtype,
                price_paise=750000,
                pricing=Course.Pricing.PER_COURSE,
                lesson_count=10,
                lesson_minutes=mins,
                extra_lesson_price_paise=45000,
            )

    def test_summary_conversion_by_source(self):
        e1, _ = intake(phone="9876550001", name="Lead A", source=Enquiry.Source.GOOGLE)
        intake(phone="9876550002", name="Lead B", source=Enquiry.Source.GOOGLE)
        change_status(e1, Enquiry.Status.CONTACTED, actor=self.staff1)
        convert(e1, actor=self.staff1)

        summary = crm_summary(self.today, self.today)
        google = next(item for item in summary["by_source"] if item["source"] == "GOOGLE")
        self.assertEqual(google["enquiries"], 2)
        self.assertEqual(google["enrolled"], 1)
        self.assertEqual(google["conversion_pct"], 50.0)

    def test_summary_owner_only(self):
        self.client.force_authenticate(user=self.staff1)
        self.assertEqual(
            self.client.get("/api/crm/reports/summary").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(
            self.client.get("/api/crm/reports/summary").status_code,
            status.HTTP_200_OK,
        )

    def test_csv_export_owner_only_and_audited(self):
        intake(phone="9876550003", name="Export Lead", source=Enquiry.Source.CALL)
        self.client.force_authenticate(user=self.staff1)
        self.assertEqual(
            self.client.get("/api/crm/reports/enquiries.csv").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.owner)
        res = self.client.get("/api/crm/reports/enquiries.csv")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", res["Content-Type"])
        self.assertEqual(AuditLog.objects.filter(action="CRM_EXPORT").count(), 1)

    def test_seed_crm_idempotent(self):
        call_command("seed_crm")
        counts1 = (
            Enquiry.objects.count(),
            TrialWindow.objects.count(),
            TrialRequest.objects.count(),
        )
        call_command("seed_crm")
        counts2 = (
            Enquiry.objects.count(),
            TrialWindow.objects.count(),
            TrialRequest.objects.count(),
        )
        self.assertEqual(counts1, counts2)
        self.assertEqual(counts1[0], 15)
        self.assertEqual(counts1[2], 2)
