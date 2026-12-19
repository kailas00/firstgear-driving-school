from datetime import date, timedelta
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.audit import record, sanitize_metadata
from apps.core.models import AuditLog
from apps.fleet.models import Vehicle
from apps.learners.models import Learner, ParentLink
from apps.lessons.models import Lesson
from apps.reminders.models import ReminderSent
from apps.reminders.services import send_due_reminders


class AuditSanitizeTests(SimpleTestCase):
    def test_audit_helper_strips_sensitive_keys(self):
        cleaned = sanitize_metadata(
            {
                "action_note": "ok",
                "password": "secret",
                "user_otp_code": "123456",
                "aadhaar_number": "123456789012",
                "api_secret": "shh",
                "session_token": "tok",
                "nested": {"keep": 1, "raw_password": "bad"},
            }
        )
        self.assertEqual(cleaned, {"action_note": "ok", "nested": {"keep": 1}})


class RemindersAndAuditApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            username="rem_owner",
            password="StrongTestPass!123",
            email="ro@test.local",
            phone="+919944100001",
            role=User.Role.OWNER,
        )
        self.staff = User.objects.create_user(
            username="rem_staff",
            password="StrongTestPass!123",
            email="rs@test.local",
            phone="+919944100002",
            role=User.Role.STAFF,
        )
        self.instructor = User.objects.create_user(
            username="rem_inst",
            password="StrongTestPass!123",
            email="ri@test.local",
            phone="+919944100003",
            role=User.Role.INSTRUCTOR,
            first_name="Priya",
        )
        self.learner_user = User.objects.create_user(
            username="rem_lrn",
            password="StrongTestPass!123",
            email="rl@test.local",
            phone="+919944100004",
            role=User.Role.LEARNER,
        )
        self.parent_user = User.objects.create_user(
            username="rem_par",
            password="StrongTestPass!123",
            email="rp@test.local",
            phone="+919944100005",
            role=User.Role.PARENT,
        )
        self.learner = Learner.objects.create(
            user=self.learner_user,
            date_of_birth=date.today() - timedelta(days=17 * 365),
        )
        ParentLink.objects.create(parent=self.parent_user, learner=self.learner)
        self.vehicle = Vehicle.objects.create(
            name="Car Rem",
            registration_number="MH12RM0001",
            vehicle_type=Vehicle.VehicleType.CAR,
            make_model="Swift",
            is_dual_control=True,
        )

    @override_settings(CRON_SECRET="rem-secret")
    def test_wrong_cron_secret_403(self):
        res = self.client.post("/api/cron/lesson-reminders", HTTP_X_CRON_SECRET="bad")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_h24_sends_once_skips_cancelled_and_notifies_parent(self):
        now = timezone.now()
        scheduled = Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now + timedelta(hours=24),
            end=now + timedelta(hours=24, minutes=45),
            status=Lesson.Status.SCHEDULED,
        )
        Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now + timedelta(hours=24),
            end=now + timedelta(hours=24, minutes=45),
            status=Lesson.Status.CANCELLED,
        )

        with patch("apps.reminders.services.get_sender") as mock_get_sender:
            r1 = send_due_reminders(now=now)
            r2 = send_due_reminders(now=now)

        self.assertEqual(r1["sent"], 1)
        self.assertEqual(r2["sent"], 0)
        self.assertEqual(r2["skipped"], 1)
        self.assertEqual(mock_get_sender.return_value.send.call_count, 2)  # learner + parent
        recipients = {c.args[0] for c in mock_get_sender.return_value.send.call_args_list}
        self.assertEqual(recipients, {self.learner_user.phone, self.parent_user.phone})
        self.assertTrue(ReminderSent.objects.filter(lesson=scheduled, kind="H24").exists())

    def test_sender_failure_continues_and_records_nothing(self):
        now = timezone.now()
        lesson = Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now + timedelta(hours=24),
            end=now + timedelta(hours=24, minutes=45),
            status=Lesson.Status.SCHEDULED,
        )
        with patch("apps.reminders.services.get_sender") as mock_get_sender:
            mock_get_sender.return_value.send.side_effect = RuntimeError("down")
            result = send_due_reminders(now=now)

        self.assertEqual(result["sent"], 0)
        self.assertEqual(result["failed"], 1)
        self.assertFalse(ReminderSent.objects.filter(lesson=lesson).exists())

    def test_audit_permissions_and_delete_blocked(self):
        entry = record(None, self.owner, "TEST_ACTION", self.learner, password="nope", ok=True)
        self.assertNotIn("password", entry.metadata)
        self.assertEqual(entry.metadata, {"ok": True})

        self.client.force_authenticate(user=self.staff)
        self.assertEqual(self.client.get("/api/audit").status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.get("/api/audit").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.delete(f"/api/audit/{entry.id}").status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(AuditLog.objects.filter(pk=entry.pk).count(), 1)
