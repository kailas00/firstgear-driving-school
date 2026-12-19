from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.billing.models import Invoice
from apps.courses.models import Course
from apps.crm.models import Contact, Enquiry

from .models import Enrollment, Learner


def _course(code, name, pricing, price, count=None):
    return Course.objects.create(
        code=code,
        name=name,
        vehicle_type="CAR",
        price_paise=price,
        pricing=pricing,
        lesson_count=count,
        lesson_minutes=60,
        extra_lesson_price_paise=45000,
    )


class EnrollLearnerTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="staff_e", password="x-Strong-2026", role=User.Role.STAFF, phone="+919000030001"
        )
        user = User.objects.create_user(
            username="newbie", password="x-Strong-2026", role=User.Role.LEARNER, phone="+919000030002"
        )
        self.learner = Learner.objects.create(user=user)
        self.full = _course("CAR_LEARNER", "Car Learner", "PER_COURSE", 750000, 20)
        self.hourly = _course("REFRESHER", "Refresher", "PER_LESSON", 70000)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.url = f"/api/learners/{self.learner.id}/enroll"

    def test_full_course_creates_enrolment_and_invoice(self):
        res = self.client.post(self.url, {"course_id": str(self.full.id)}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        enr = Enrollment.objects.get(learner=self.learner)
        self.assertEqual(enr.lessons_total, 20)
        self.assertEqual(enr.price_paise, 750000)
        self.assertTrue(Invoice.objects.filter(enrollment=enr).exists())

    def test_hourly_course_needs_hours_and_prices_per_hour(self):
        res = self.client.post(self.url, {"course_id": str(self.hourly.id)}, format="json")
        self.assertEqual(res.status_code, 400)
        res = self.client.post(self.url, {"course_id": str(self.hourly.id), "hours": 5}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        enr = Enrollment.objects.get(learner=self.learner)
        self.assertEqual((enr.lessons_total, enr.price_paise), (5, 350000))

    def test_second_active_course_refused(self):
        self.client.post(self.url, {"course_id": str(self.full.id)}, format="json")
        res = self.client.post(self.url, {"course_id": str(self.full.id)}, format="json")
        self.assertEqual(res.status_code, 409)
        self.assertEqual(Enrollment.objects.filter(learner=self.learner).count(), 1)

    def test_learner_cannot_enrol_themselves(self):
        c = APIClient()
        c.force_authenticate(self.learner.user)
        res = c.post(self.url, {"course_id": str(self.full.id)}, format="json")
        self.assertEqual(res.status_code, 403)

    def test_open_enquiry_is_closed(self):
        contact = Contact.objects.create(name="Newbie", phone="+919000030002")
        enq = Enquiry.objects.create(contact=contact, course_interest=self.full)
        self.client.post(self.url, {"course_id": str(self.full.id)}, format="json")
        enq.refresh_from_db()
        self.assertEqual(enq.status, Enquiry.Status.ENROLLED)
        self.assertEqual(enq.converted_learner_id, self.learner.id)
