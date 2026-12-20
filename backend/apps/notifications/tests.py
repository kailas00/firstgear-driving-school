from unittest.mock import patch

from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.notifications.models import NotificationLog, Notice
from apps.notifications.senders import notify_contact, notify_user, notify_users


def make_user(name, *, email="", verified=True, reminders=True, phone=None):
    return User.objects.create_user(
        username=name,
        password="x",
        role=User.Role.LEARNER,
        email=email,
        phone=phone,
        email_verified=verified,
        email_reminders=reminders,
    )


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class NotifyUserTests(TestCase):
    def test_verified_user_with_reminders_gets_email_and_notice(self):
        u = make_user("nt_a", email="a@example.com")
        self.assertTrue(notify_user(u, "FirstGear: Hello there.", subject="Hi"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["a@example.com"])
        self.assertEqual(mail.outbox[0].subject, "Hi")
        self.assertEqual(Notice.objects.filter(user=u).count(), 1)
        self.assertTrue(NotificationLog.objects.filter(to="a@example.com", status="SENT").exists())

    def test_no_email_when_off_unverified_or_missing_but_notice_still_made(self):
        for name, kwargs in (
            ("nt_off", {"email": "b@example.com", "reminders": False}),
            ("nt_unv", {"email": "c@example.com", "verified": False}),
            ("nt_none", {"email": ""}),
        ):
            u = make_user(name, **kwargs)
            self.assertFalse(notify_user(u, "FirstGear: Hello."))
            self.assertEqual(Notice.objects.filter(user=u).count(), 1)
        self.assertEqual(len(mail.outbox), 0)

    def test_failing_mail_server_never_raises(self):
        u = make_user("nt_fail", email="d@example.com")
        with patch("apps.notifications.senders.send_mail", side_effect=OSError("smtp down")):
            self.assertFalse(notify_user(u, "FirstGear: Hello."))
        self.assertEqual(Notice.objects.filter(user=u).count(), 1)
        self.assertTrue(NotificationLog.objects.filter(status="FAILED").exists())

    def test_notify_users_dedupes_and_contact_needs_email(self):
        u = make_user("nt_dup", email="e@example.com")
        self.assertEqual(notify_users([u, u], "FirstGear: Hello."), 1)
        self.assertEqual(Notice.objects.filter(user=u).count(), 1)
        self.assertFalse(notify_contact("", "FirstGear: Hello."))
        self.assertTrue(notify_contact("visitor@example.com", "FirstGear: Hello."))

    def test_notice_inbox_and_read(self):
        u = make_user("nt1", phone="+919988100001")
        other = make_user("nt2", phone="+919988100002")
        notify_user(u, "FirstGear: Your lesson is now on 21 Dec, 10:00 AM.")
        c = APIClient()
        c.force_authenticate(user=u)
        data = c.get("/api/notices/me").json()
        self.assertEqual(data["unread"], 1)
        self.assertEqual(data["items"][0]["body"], "Your lesson is now on 21 Dec, 10:00 AM.")
        c.post("/api/notices/read")
        self.assertEqual(c.get("/api/notices/me").json()["unread"], 0)
        c.force_authenticate(user=other)
        self.assertEqual(c.get("/api/notices/me").json()["items"], [])
