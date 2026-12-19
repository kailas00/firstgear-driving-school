from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase

from apps.crm.models import Enquiry
from apps.crm.workhours import is_overdue, working_minutes_between

IST = ZoneInfo("Asia/Kolkata")


class WorkhoursTests(SimpleTestCase):
    def test_overdue_across_night(self):
        created = datetime(2026, 12, 19, 19, 50, tzinfo=IST)
        enquiry = SimpleNamespace(status=Enquiry.Status.NEW, created_at=created)

        before_open = datetime(2026, 12, 20, 5, 59, tzinfo=IST)
        self.assertEqual(working_minutes_between(created, before_open), 10)
        self.assertFalse(is_overdue(enquiry, before_open))

        after_open_overdue = datetime(2026, 12, 20, 6, 21, tzinfo=IST)
        self.assertEqual(working_minutes_between(created, after_open_overdue), 31)
        self.assertTrue(is_overdue(enquiry, after_open_overdue))

    def test_not_overdue_within_window(self):
        created = datetime(2026, 12, 19, 10, 0, tzinfo=IST)
        checked = datetime(2026, 12, 19, 10, 29, tzinfo=IST)
        enquiry = SimpleNamespace(status=Enquiry.Status.NEW, created_at=created)

        self.assertEqual(working_minutes_between(created, checked), 29)
        self.assertFalse(is_overdue(enquiry, checked))

    def test_contacted_enquiry_never_overdue(self):
        created = datetime(2026, 12, 19, 10, 0, tzinfo=IST)
        checked = datetime(2026, 12, 19, 15, 0, tzinfo=IST)
        enquiry = SimpleNamespace(
            status=Enquiry.Status.CONTACTED,
            created_at=created,
            first_contacted_at=created,
        )
        self.assertFalse(is_overdue(enquiry, checked))

    def test_open_status_without_contact_is_overdue(self):
        created = datetime(2026, 12, 19, 10, 0, tzinfo=IST)
        checked = datetime(2026, 12, 19, 15, 0, tzinfo=IST)
        enquiry = SimpleNamespace(
            status=Enquiry.Status.TRIAL_REQUESTED,
            created_at=created,
            first_contacted_at=None,
        )
        self.assertTrue(is_overdue(enquiry, checked))
