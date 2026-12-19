from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.crm.intake import intake
from apps.crm.models import Enquiry
from apps.crm.pipeline import change_status
from apps.crm.workhours import is_overdue


class OverdueClearsOnContactTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username="s1", password="x-pass-123", role=User.Role.STAFF)

    def test_marking_contacted_stops_the_overdue_clock(self):
        enquiry, _ = intake(phone="9876500901", name="Late Reply", source=Enquiry.Source.CALL)
        later = timezone.now() + timedelta(days=3)
        with mock.patch("apps.crm.workhours.working_minutes_between", return_value=10_000):
            self.assertTrue(is_overdue(enquiry, later))
            change_status(enquiry, Enquiry.Status.CONTACTED, actor=self.staff)
            enquiry.refresh_from_db()
            self.assertIsNotNone(enquiry.first_contacted_at)
            self.assertFalse(is_overdue(enquiry, later))

    def test_marking_lost_does_not_count_as_contact(self):
        enquiry, _ = intake(phone="9876500902", name="Gone", source=Enquiry.Source.CALL)
        change_status(enquiry, Enquiry.Status.LOST, actor=self.staff, lost_reason="PRICE")
        enquiry.refresh_from_db()
        self.assertIsNone(enquiry.first_contacted_at)
