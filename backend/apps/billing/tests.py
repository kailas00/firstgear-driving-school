import hashlib
import hmac
import json
from datetime import date

from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.billing.models import Invoice, Payment
from apps.billing.services import (
    compute_gst_paise,
    create_enrollment_invoice,
    fees_cleared,
    financial_year_for,
    next_invoice_number,
    record_payment,
    reverse_payment,
)
from apps.courses.models import Course
from apps.learners.models import Enrollment, Learner


class BillingMathTests(SimpleTestCase):
    def test_gst_rounding_half_up(self):
        # 18% of 10000 paise = 1800
        self.assertEqual(compute_gst_paise(10000, 1800), 1800)
        # 18% of 3 paise = 0.54 -> rounds half up to 1
        self.assertEqual(compute_gst_paise(3, 1800), 1)
        # RTO fee is 0 bp -> 0 GST
        self.assertEqual(compute_gst_paise(150000, 0), 0)

    def test_financial_year_rollover_april_1(self):
        self.assertEqual(financial_year_for(date(2027, 3, 31)), "2026-27")
        self.assertEqual(financial_year_for(date(2027, 4, 1)), "2027-28")


class BillingApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            username="bill_owner",
            password="StrongTestPass!123",
            email="bo@test.local",
            phone="+919977100001",
            role=User.Role.OWNER,
        )
        self.lrn_user = User.objects.create_user(
            username="bill_lrn",
            password="StrongTestPass!123",
            email="bl@test.local",
            phone="+919977100002",
            role=User.Role.LEARNER,
        )
        self.other_lrn_user = User.objects.create_user(
            username="bill_lrn2",
            password="StrongTestPass!123",
            email="bl2@test.local",
            phone="+919977100003",
            role=User.Role.LEARNER,
        )
        self.learner = Learner.objects.create(user=self.lrn_user)
        Learner.objects.create(user=self.other_lrn_user)
        self.course = Course.objects.create(
            code=Course.Code.CAR_LICENCE,
            name="Car + Licence",
            vehicle_type=Course.VehicleType.CAR,
            price_paise=1000000,
            pricing=Course.Pricing.PER_COURSE,
            lesson_count=20,
            lesson_minutes=45,
            extra_lesson_price_paise=45000,
            gst_rate_bp=1800,
        )
        self.enrollment = Enrollment.objects.create(
            learner=self.learner,
            course=self.course,
            lessons_total=20,
            start_date=date(2026, 12, 1),
            price_paise=1000000,
        )

    def test_rto_fee_untaxed_and_gap_free_numbering(self):
        inv = create_enrollment_invoice(
            self.enrollment,
            rto_fee_paise=150000,
            actor=self.owner,
            split_instalments=True,
        )
        self.assertEqual(inv.subtotal_paise, 1000000)
        self.assertEqual(inv.gst_paise, 180000)
        self.assertEqual(inv.govt_fee_paise, 150000)
        self.assertEqual(inv.total_paise, 1330000)
        self.assertTrue(inv.number.startswith("FG/"))

        n_march = next_invoice_number(date(2027, 3, 31))
        n_april = next_invoice_number(date(2027, 4, 1))
        self.assertEqual(n_april, "FG/2027-28/0001")
        self.assertNotEqual(n_march[:10], n_april[:10])

    def test_fees_cleared_and_reversal(self):
        inv = create_enrollment_invoice(
            self.enrollment,
            rto_fee_paise=0,
            actor=self.owner,
            split_instalments=True,
        )
        self.assertFalse(fees_cleared(self.learner))
        p = record_payment(inv, inv.total_paise, Payment.Method.CASH, actor=self.owner)
        inv.refresh_from_db()
        self.assertEqual(inv.status, Invoice.Status.PAID)
        self.assertTrue(fees_cleared(self.learner))

        reverse_payment(p, actor=self.owner, reason="Mistake")
        inv.refresh_from_db()
        self.assertEqual(inv.status, Invoice.Status.ISSUED)
        self.assertFalse(fees_cleared(self.learner))

    def test_learner_isolation_and_pdf(self):
        inv = create_enrollment_invoice(self.enrollment, actor=self.owner)
        self.client.force_authenticate(user=self.other_lrn_user)
        self.assertEqual(
            self.client.get(f"/api/billing/invoices/{inv.id}").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.lrn_user)
        pdf_res = self.client.get(f"/api/billing/invoices/{inv.id}/pdf")
        self.assertEqual(pdf_res.status_code, status.HTTP_200_OK)
        self.assertEqual(pdf_res["Content-Type"], "application/pdf")

    @override_settings(RAZORPAY_WEBHOOK_SECRET="rzp-secret")
    def test_razorpay_webhook_signature_and_idempotency(self):
        inv = create_enrollment_invoice(self.enrollment, actor=self.owner)
        body = json.dumps(
            {
                "event": "payment.captured",
                "payload": {
                    "payment": {
                        "entity": {
                            "id": "pay_test_1",
                            "amount": inv.total_paise,
                            "notes": {"invoice_id": str(inv.id)},
                        }
                    }
                },
            }
        ).encode("utf-8")

        bad = self.client.post(
            "/api/billing/webhooks/razorpay",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE="bad",
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        sig = hmac.new(b"rzp-secret", body, hashlib.sha256).hexdigest()
        r1 = self.client.post(
            "/api/billing/webhooks/razorpay",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=sig,
        )
        r2 = self.client.post(
            "/api/billing/webhooks/razorpay",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=sig,
        )
        self.assertEqual(r1.status_code, status.HTTP_200_OK)
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.assertEqual(Payment.objects.filter(gateway_payment_id="pay_test_1").count(), 1)


@override_settings(DEMO_MODE=True, RAZORPAY_WEBHOOK_SECRET="test-webhook-secret")
class DemoCheckoutTests(BillingApiTests):
    def test_demo_pay_runs_the_verified_webhook_path(self):
        inv = create_enrollment_invoice(self.enrollment, actor=self.owner)
        self.client.force_authenticate(user=self.lrn_user)
        res = self.client.post(f"/api/billing/invoices/{inv.id}/demo-pay", {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        inv.refresh_from_db()
        self.assertEqual(inv.status, Invoice.Status.PAID)
        self.assertTrue(Payment.objects.filter(invoice=inv, method=Payment.Method.RAZORPAY).exists())

    def test_demo_pay_refuses_other_learners_invoice(self):
        inv = create_enrollment_invoice(self.enrollment, actor=self.owner)
        self.client.force_authenticate(user=self.other_lrn_user)
        res = self.client.post(f"/api/billing/invoices/{inv.id}/demo-pay", {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(DEMO_MODE=False)
    def test_demo_pay_is_off_outside_demo_mode(self):
        inv = create_enrollment_invoice(self.enrollment, actor=self.owner)
        self.client.force_authenticate(user=self.lrn_user)
        res = self.client.post(f"/api/billing/invoices/{inv.id}/demo-pay", {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
