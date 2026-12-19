from datetime import date, timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.courses.models import Course
from apps.crm.assignment import is_on_duty, set_duty
from apps.crm.intake import intake
from apps.crm.models import Activity, Enquiry, FollowUp


class AssignmentAndAgeFollowUpTests(TestCase):
    def setUp(self):
        self.staff_a = User.objects.create_user(
            username="staff_a",
            password="TestPassword!123",
            email="staff_a@test.local",
            phone="+919922000001",
            role=User.Role.STAFF,
        )
        self.staff_b = User.objects.create_user(
            username="staff_b",
            password="TestPassword!123",
            email="staff_b@test.local",
            phone="+919922000002",
            role=User.Role.STAFF,
        )
        self.car_course = Course.objects.create(
            code=Course.Code.CAR_LEARNER,
            name="Car Learner",
            vehicle_type=Course.VehicleType.CAR,
            price_paise=750000,
            pricing=Course.Pricing.PER_COURSE,
            lesson_count=20,
            lesson_minutes=45,
            extra_lesson_price_paise=45000,
        )

    def test_round_robin_two_staff(self):
        today = timezone.localdate()
        set_duty(self.staff_a, True, today=today)
        set_duty(self.staff_b, True, today=today)

        e1, _ = intake(phone="9876500001", name="Lead 1", source=Enquiry.Source.CALL)
        e2, _ = intake(phone="9876500002", name="Lead 2", source=Enquiry.Source.CALL)
        e3, _ = intake(phone="9876500003", name="Lead 3", source=Enquiry.Source.CALL)

        self.assertEqual(e1.assigned_to_id, self.staff_a.id)
        self.assertEqual(e2.assigned_to_id, self.staff_b.id)
        self.assertEqual(e3.assigned_to_id, self.staff_a.id)
        self.assertEqual(
            Activity.objects.filter(enquiry=e1, kind=Activity.Kind.ASSIGNMENT).count(),
            1,
        )

    def test_nobody_on_duty_unassigned(self):
        e, _ = intake(phone="9876500004", name="Lead Unassigned", source=Enquiry.Source.WALK_IN)
        self.assertIsNone(e.assigned_to)

    def test_duty_resets_next_day(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        today = timezone.localdate()
        set_duty(self.staff_a, True, today=yesterday)

        self.assertTrue(is_on_duty(self.staff_a, today=yesterday))
        self.assertFalse(is_on_duty(self.staff_a, today=today))

        e, _ = intake(phone="9876500005", name="Lead Next Day", source=Enquiry.Source.WEBSITE)
        self.assertIsNone(e.assigned_to)

    def test_child_under_age_followup(self):
        today = timezone.localdate()
        set_duty(self.staff_a, True, today=today)
        # 17 years old today -> turns 18 next year
        try:
            dob = date(today.year - 17, today.month, today.day)
        except ValueError:
            dob = date(today.year - 17, 2, 28)

        e, _ = intake(
            phone="9876500006",
            name="Parent User",
            source=Enquiry.Source.CALL,
            for_whom=Enquiry.ForWhom.CHILD,
            learner_name="Teen Learner",
            learner_date_of_birth=dob,
            course_interest=self.car_course,
        )

        e.refresh_from_db()
        self.assertIn(Enquiry.Tag.AGE_PENDING, e.tags)
        followups = FollowUp.objects.filter(enquiry=e)
        self.assertEqual(followups.count(), 1)
        fu = followups.first()
        self.assertEqual(fu.assigned_to_id, self.staff_a.id)
        expected_date = date(dob.year + 18, dob.month, dob.day)
        local_due = timezone.localtime(fu.due_at)
        self.assertEqual(local_due.date(), expected_date)
        self.assertEqual((local_due.hour, local_due.minute), (10, 0))
