from datetime import timedelta
from unittest.mock import patch

from django.core import mail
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
from apps.notifications.models import Notice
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
            date_of_birth=timezone.localdate() - timedelta(days=17 * 365),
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

        for u in (self.learner_user, self.parent_user):
            u.email_verified = True
            u.save()
        r1 = send_due_reminders(now=now)
        r2 = send_due_reminders(now=now)

        self.assertEqual(r1["sent"], 1)
        self.assertEqual(r2["sent"], 0)
        self.assertEqual(r2["skipped"], 1)
        self.assertEqual(len(mail.outbox), 2)  # learner + parent, once each
        recipients = {m.to[0] for m in mail.outbox}
        self.assertEqual(recipients, {"rl@test.local", "rp@test.local"})
        self.assertTrue(ReminderSent.objects.filter(lesson=scheduled, kind="H24").exists())
        self.assertEqual(Notice.objects.filter(user=self.learner_user).count(), 1)
        self.assertEqual(Notice.objects.filter(user=self.parent_user).count(), 1)

    def test_person_without_email_gets_notice_and_job_does_not_crash(self):
        now = timezone.now()
        self.learner_user.email = ""
        self.learner_user.email_verified = False
        self.learner_user.save()
        lesson = Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now + timedelta(hours=24),
            end=now + timedelta(hours=24, minutes=45),
            status=Lesson.Status.SCHEDULED,
        )
        result = send_due_reminders(now=now)
        self.assertEqual(result["sent"], 1)
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(Notice.objects.filter(user=self.learner_user).count(), 1)
        self.assertTrue(ReminderSent.objects.filter(lesson=lesson).exists())

    def test_mail_server_down_does_not_crash_and_notice_is_kept(self):
        now = timezone.now()
        self.learner_user.email_verified = True
        self.learner_user.save()
        Lesson.objects.create(
            learner=self.learner,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now + timedelta(hours=24),
            end=now + timedelta(hours=24, minutes=45),
            status=Lesson.Status.SCHEDULED,
        )
        with patch("apps.notifications.senders.send_mail", side_effect=OSError("down")):
            result = send_due_reminders(now=now)
        self.assertEqual(result["sent"], 1)
        self.assertEqual(Notice.objects.filter(user=self.learner_user).count(), 1)

    def test_trial_visitor_with_email_gets_reminder_once(self):
        from apps.crm.intake import intake
        from apps.crm.models import Enquiry

        now = timezone.now()
        enquiry, _ = intake(phone="9876510001", name="Visitor", source=Enquiry.Source.WEBSITE)
        enquiry.contact.email = "visitor@example.com"
        enquiry.contact.save()
        Lesson.objects.create(
            enquiry=enquiry,
            kind=Lesson.Kind.TRIAL,
            instructor=self.instructor,
            vehicle=self.vehicle,
            start=now + timedelta(hours=24),
            end=now + timedelta(hours=24, minutes=45),
            status=Lesson.Status.SCHEDULED,
        )
        send_due_reminders(now=now)
        send_due_reminders(now=now)
        self.assertEqual([m.to[0] for m in mail.outbox], ["visitor@example.com"])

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
