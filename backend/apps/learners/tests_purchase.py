from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.billing.models import InstalmentDue, Invoice, Payment
from apps.billing.services import record_payment
from apps.courses.models import Course
from apps.crm.models import Contact, Enquiry
from apps.notifications.models import Notice

from . import purchase
from .models import Enrollment, Learner

PW = "x-Strong-2026"
URL = "/api/learners/me/purchase"


def _course(code, name, pricing, price, count=None, vtype="CAR", active=True):
    return Course.objects.create(
        code=code,
        name=name,
        vehicle_type=vtype,
        price_paise=price,
        pricing=pricing,
        lesson_count=count,
        lesson_minutes=60,
        extra_lesson_price_paise=45000,
        is_active=active,
    )


def _learner(name, phone):
    user = User.objects.create_user(username=name, password=PW, role=User.Role.LEARNER, phone=phone)
    return Learner.objects.create(user=user)


class PurchaseTests(TestCase):
    def setUp(self):
        self.learner = _learner("buyer", "+919000040001")
        self.other = _learner("other_buyer", "+919000040002")
        self.full = _course("CAR_LEARNER", "Car Learner", "PER_COURSE", 750000, 20)
        self.hourly = _course("REFRESHER", "Refresher", "PER_LESSON", 70000)
        self.off = _course("TWO_WHEELER", "Two-Wheeler", "PER_COURSE", 500000, 10, "SCOOTER", active=False)
        self.client = APIClient()
        self.client.force_authenticate(self.learner.user)

    def buy(self, course=None, plan="FULL", client=None, **extra):
        body = {"course_id": str((course or self.full).id), "plan": plan, **extra}
        return (client or self.client).post(URL, body, format="json")

    def test_options_list(self):
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 200)
        codes = {o["code"]: o for o in res.json()["options"]}
        self.assertEqual(set(codes), {"CAR_LEARNER", "REFRESHER"})
        self.assertEqual(codes["CAR_LEARNER"]["total_with_gst_paise"], 885000)
        self.assertEqual(codes["CAR_LEARNER"]["hours"], 20)
        self.assertIsNone(codes["REFRESHER"]["price_paise"])
        self.assertEqual(codes["REFRESHER"]["per_hour_paise"], 70000)
        self.assertIsNone(res.json()["pending"])
        self.assertFalse(res.json()["has_active_course"])

    def test_full_plan_creates_pending_with_gst_and_no_hours(self):
        res = self.buy()
        self.assertEqual(res.status_code, 201, res.content)
        p = res.json()["pending"]
        self.assertEqual(p["plan"], "FULL")
        self.assertEqual(p["total_paise"], 885000)
        self.assertEqual(p["due_now_paise"], 885000)
        enr = Enrollment.objects.get(learner=self.learner)
        self.assertEqual(enr.status, Enrollment.Status.PENDING_PAYMENT)
        from apps.lessons.booking import learner_progress

        prog = learner_progress(self.learner)
        self.assertFalse(prog["has_course"])
        self.assertEqual(prog["lessons_total"], 0)
        self.assertEqual(prog["course_pending"]["due_now_paise"], 885000)
        self.assertEqual(prog["course_pending"]["invoice_id"], p["invoice_id"])
        self.assertFalse(self.client.get(URL).json()["has_active_course"])

    def test_two_part_creates_two_instalments(self):
        p = self.buy(plan="TWO_PART").json()["pending"]
        self.assertEqual(p["plan"], "TWO_PART")
        self.assertEqual(len(p["instalments"]), 2)
        self.assertEqual(sum(i["amount_paise"] for i in p["instalments"]), p["total_paise"])
        self.assertEqual(p["due_now_paise"], p["instalments"][0]["amount_paise"])

    def test_paying_first_instalment_activates(self):
        p = self.buy(plan="TWO_PART").json()["pending"]
        inv = Invoice.objects.get(pk=p["invoice_id"])
        record_payment(inv, p["due_now_paise"] - 1, "CASH")
        enr = Enrollment.objects.get(learner=self.learner)
        self.assertEqual(enr.status, Enrollment.Status.PENDING_PAYMENT)
        self.assertEqual(self.client.get(URL).json()["pending"]["due_now_paise"], 1)
        record_payment(inv, 1, "CASH")
        enr.refresh_from_db()
        self.assertEqual(enr.status, Enrollment.Status.ACTIVE)
        self.assertTrue(self.client.get(URL).json()["has_active_course"])
        self.assertIsNone(self.client.get(URL).json()["pending"])

    def test_full_needs_whole_bill(self):
        p = self.buy().json()["pending"]
        inv = Invoice.objects.get(pk=p["invoice_id"])
        record_payment(inv, 800000, "UPI")
        self.assertEqual(Enrollment.objects.get().status, Enrollment.Status.PENDING_PAYMENT)
        record_payment(inv, 85000, "UPI")
        self.assertEqual(Enrollment.objects.get().status, Enrollment.Status.ACTIVE)

    @override_settings(DEMO_MODE=True, RAZORPAY_WEBHOOK_SECRET="test-hook-secret")
    def test_demo_pay_webhook_activates(self):
        p = self.buy(plan="TWO_PART").json()["pending"]
        res = self.client.post(
            f"/api/billing/invoices/{p['invoice_id']}/demo-pay",
            {"amount_paise": p["due_now_paise"]},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(Enrollment.objects.get().status, Enrollment.Status.ACTIVE)

    def test_double_post_is_idempotent(self):
        a = self.buy().json()["pending"]
        b = self.buy().json()["pending"]
        self.assertEqual(a["enrollment_id"], b["enrollment_id"])
        self.assertEqual(Enrollment.objects.count(), 1)
        self.assertEqual(Invoice.objects.count(), 1)

    def test_second_course_blocked_when_active(self):
        p = self.buy().json()["pending"]
        record_payment(Invoice.objects.get(pk=p["invoice_id"]), p["total_paise"], "CASH")
        res = self.buy()
        self.assertEqual(res.status_code, 409)
        self.assertTrue(res.json()["detail"])

    def test_bad_input(self):
        self.assertEqual(self.buy(plan="HALF").status_code, 400)
        self.assertEqual(
            self.client.post(URL, {"course_id": str(self.off.id), "plan": "FULL"}, format="json").status_code, 400
        )
        self.assertEqual(self.client.post(URL, {"course_id": "nope", "plan": "FULL"}, format="json").status_code, 400)
        self.assertEqual(Enrollment.objects.count(), 0)

    def test_hourly_needs_hours(self):
        self.assertEqual(self.buy(self.hourly).status_code, 400)
        self.assertEqual(self.buy(self.hourly, hours=41).status_code, 400)
        res = self.buy(self.hourly, hours=5)
        self.assertEqual(res.status_code, 201, res.content)
        enr = Enrollment.objects.get()
        self.assertEqual((enr.lessons_total, enr.price_paise), (5, 350000))

    def test_cancel_unpaid_voids(self):
        p = self.buy(plan="TWO_PART").json()["pending"]
        res = self.client.post(URL + "/cancel")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(Invoice.objects.get(pk=p["invoice_id"]).status, Invoice.Status.VOID)
        self.assertEqual(Enrollment.objects.get().status, Enrollment.Status.CANCELLED)
        self.assertFalse(InstalmentDue.objects.exists())
        self.assertIsNone(self.client.get(URL).json()["pending"])
        self.assertEqual(self.buy().status_code, 201)

    def test_cancel_refused_when_paid(self):
        p = self.buy().json()["pending"]
        record_payment(Invoice.objects.get(pk=p["invoice_id"]), 1000, "CASH")
        res = self.client.post(URL + "/cancel")
        self.assertEqual(res.status_code, 409)
        self.assertEqual(res.json()["detail"], "Some money was already paid. Please ask the school desk.")
        self.assertEqual(Enrollment.objects.get().status, Enrollment.Status.PENDING_PAYMENT)

    def test_cancel_with_nothing_pending(self):
        self.assertEqual(self.client.post(URL + "/cancel").status_code, 409)

    def test_staff_enroll_blocked_by_pending(self):
        self.buy()
        staff = User.objects.create_user(username="st_p", password=PW, role=User.Role.STAFF, phone="+919000040009")
        c = APIClient()
        c.force_authenticate(staff)
        res = c.post(f"/api/learners/{self.learner.id}/enroll", {"course_id": str(self.full.id)}, format="json")
        self.assertEqual(res.status_code, 409)
        self.assertIn("first payment", res.json()["detail"])
        # an unrelated learner is not blocked
        res = c.post(f"/api/learners/{self.other.id}/enroll", {"course_id": str(self.full.id)}, format="json")
        self.assertEqual(res.status_code, 201, res.content)

    def test_staff_sees_pending_enrolment(self):
        self.buy()
        from apps.privacy.views import _build_overview

        data = _build_overview(self.learner, include_staff_notes=True, instructor_only=False)
        self.assertEqual(data["enrollments"][0]["status"], "PENDING_PAYMENT")

    def test_isolation_between_learners(self):
        self.buy()
        c = APIClient()
        c.force_authenticate(self.other.user)
        res = c.get(URL)
        self.assertIsNone(res.json()["pending"])
        self.assertEqual(c.post(URL + "/cancel").status_code, 409)
        self.assertEqual(Enrollment.objects.get().learner_id, self.learner.id)

    def test_other_roles_forbidden(self):
        for role, phone in ((User.Role.STAFF, "+919000040011"), (User.Role.PARENT, "+919000040012")):
            u = User.objects.create_user(username=f"r_{role}", password=PW, role=role, phone=phone)
            c = APIClient()
            c.force_authenticate(u)
            self.assertEqual(c.get(URL).status_code, 403)
            self.assertEqual(c.post(URL, {}, format="json").status_code, 403)
            self.assertEqual(c.post(URL + "/cancel").status_code, 403)
        self.assertIn(APIClient().get(URL).status_code, (401, 403))

    def test_cannot_book_while_pending(self):
        self.buy()
        start = (timezone.now() + timedelta(days=3)).replace(hour=5, minute=0, second=0, microsecond=0)
        res = self.client.post(
            "/api/lessons", {"start": start.isoformat(), "vehicle_type": "CAR"}, format="json"
        )
        self.assertGreaterEqual(res.status_code, 400, res.content)
        from apps.lessons.models import Lesson

        self.assertFalse(Lesson.objects.filter(learner=self.learner).exists())

    def test_activation_closes_enquiry_and_notifies(self):
        contact = Contact.objects.create(name="Buyer", phone="+919000040001")
        enq = Enquiry.objects.create(contact=contact, course_interest=self.full)
        p = self.buy().json()["pending"]
        enq.refresh_from_db()
        self.assertNotEqual(enq.status, Enquiry.Status.ENROLLED)
        with mock.patch("django.core.mail.send_mail"):
            record_payment(Invoice.objects.get(pk=p["invoice_id"]), p["total_paise"], "CASH")
        enq.refresh_from_db()
        self.assertEqual(enq.status, Enquiry.Status.ENROLLED)
        self.assertTrue(Notice.objects.filter(user=self.learner.user, body__contains="now active").exists())
        # repeat is a no-op
        self.assertFalse(purchase.activate_if_paid(Invoice.objects.get(pk=p["invoice_id"])))
        self.assertEqual(Notice.objects.filter(user=self.learner.user, body__contains="now active").count(), 1)
        self.assertEqual(Payment.objects.count(), 1)
