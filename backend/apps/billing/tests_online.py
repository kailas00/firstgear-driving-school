"""Paying online: instalments, Razorpay, extra hours and the ways it can go wrong."""

import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import AuditLog
from apps.learners.models import Enrollment
from apps.learners.purchase import start_purchase
from apps.lessons.booking import book_lesson, cancel_lesson
from apps.lessons.tests_scenarios import CAR, School

from .models import GatewayOrder, InstalmentDue, Invoice, Payment
from .services import balance_paise, due_now_paise, fees_cleared, record_payment, reverse_payment

KEYS = {"RAZORPAY_KEY_ID": "rzp_test_abc", "RAZORPAY_KEY_SECRET": "key-secret", "RAZORPAY_WEBHOOK_SECRET": "hook"}


def sign(secret, text):
    return hmac.new(secret.encode(), text.encode(), hashlib.sha256).hexdigest()


class OnlinePaymentTests(TestCase):
    def setUp(self):
        self.s = School()
        self.learner = self.s.learner()
        self.learner.enrollments.all().delete()
        course = self.s.course()
        course.price_paise, course.gst_rate_bp = 750050, 1800
        course.save()
        self.enrollment = start_purchase(self.learner, course, "TWO_PART", None, self.learner.user)
        self.invoice = self.enrollment.invoices.get()
        self.url = f"/api/billing/invoices/{self.invoice.id}/checkout"
        self.api = APIClient()
        self.api.force_authenticate(self.learner.user)

    def _razorpay(self, status="captured", amount=None):
        fake = MagicMock()
        fake.order.create.side_effect = lambda data: {"id": f"order_{GatewayOrder.objects.count()}", **data}
        fake.payment.fetch.side_effect = lambda pid: {"status": status, "amount": amount or self.first}
        return patch("apps.billing.gateway.client", return_value=fake)

    @property
    def first(self):
        return self.enrollment.instalments.get(due_stage="ON_JOINING").amount_paise

    def _verify(self, order_id, payment_id="pay_1", signature=None, url=None):
        return self.api.post(
            f"{url or self.url}/verify",
            {
                "razorpay_order_id": order_id,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": signature or sign("key-secret", f"{order_id}|{payment_id}"),
            },
            format="json",
        )

    def _webhook(self, entity, secret="hook"):
        body = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": entity}}})
        return APIClient().post(
            "/api/billing/webhooks/razorpay", data=body, content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=sign(secret, body),
        )

    # -- instalments

    def test_first_payment_settles_the_first_part_only(self):
        self.assertEqual(due_now_paise(self.invoice), self.first)
        record_payment(self.invoice, self.first, Payment.Method.CASH)
        paid = dict(self.enrollment.instalments.values_list("due_stage", "is_paid"))
        self.assertEqual(paid, {"ON_JOINING": True, "BEFORE_TEST": False})
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, Enrollment.Status.ACTIVE)
        self.assertFalse(fees_cleared(self.learner))
        self.assertEqual(due_now_paise(self.invoice), balance_paise(self.invoice))

    def test_undo_opens_the_part_again(self):
        p = record_payment(self.invoice, self.first, Payment.Method.CASH)
        reverse_payment(p, actor=None, reason="typo")
        self.assertFalse(InstalmentDue.objects.filter(is_paid=True).exists())
        self.assertEqual(due_now_paise(self.invoice), self.first)

    # -- which checkout

    @override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="", DEMO_MODE=True)
    def test_demo_when_there_are_no_keys(self):
        res = self.api.get(self.url).json()
        self.assertEqual((res["provider"], res["test_mode"], res["due_now_paise"]), ("demo", True, self.first))

    @override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="", DEMO_MODE=False)
    def test_desk_only_when_nothing_is_set(self):
        self.assertEqual(self.api.get(self.url).json()["provider"], "desk")
        self.assertEqual(self.api.post(self.url).status_code, 503)

    @override_settings(**KEYS, DEMO_MODE=True)
    def test_keys_switch_the_demo_checkout_off(self):
        self.assertEqual(self.api.get(self.url).json()["provider"], "razorpay")
        self.assertEqual(self.api.post(f"/api/billing/invoices/{self.invoice.id}/demo-pay").status_code, 404)

    # -- Razorpay

    @override_settings(**KEYS)
    def test_pay_first_part_and_start_course(self):
        with self._razorpay():
            order = self.api.post(self.url, {}, format="json").json()
            self.assertEqual(order["amount_paise"], self.first)
            self.assertNotIn("key-secret", json.dumps(order))
            self.assertEqual(self._verify(order["order_id"]).json(), {"recorded": True, "needs_refund": False})
        # Razorpay's webhook arrives afterwards with no notes: same payment, still one row.
        self.assertEqual(
            self._webhook({"id": "pay_1", "order_id": order["order_id"], "amount": self.first, "notes": []}).json(),
            {"detail": "duplicate"},
        )
        self.assertEqual(Payment.objects.count(), 1)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, Enrollment.Status.ACTIVE)

    @override_settings(**KEYS)
    def test_webhook_alone_is_enough(self):
        with self._razorpay():
            order = self.api.post(self.url, {}, format="json").json()
        res = self._webhook({"id": "pay_9", "order_id": order["order_id"], "amount": self.first, "notes": []})
        self.assertEqual(res.json(), {"detail": "recorded"})
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, Enrollment.Status.ACTIVE)

    @override_settings(**KEYS)
    def test_forged_or_borrowed_signatures_are_refused(self):
        other = self.s.learner()
        bill = Invoice.objects.create(learner=other, total_paise=100, status="ISSUED")
        GatewayOrder.objects.create(invoice=bill, order_id="order_cheap", amount_paise=100)
        with self._razorpay():
            order = self.api.post(self.url, {}, format="json").json()
            self.assertEqual(self._verify(order["order_id"], signature="0" * 64).status_code, 400)
            self.assertEqual(self._verify("order_cheap").status_code, 400)
            self.assertEqual(self._verify("order_cheap", url=f"/api/billing/invoices/{bill.id}/checkout").status_code, 403)
        self.assertEqual(self._webhook({"id": "p", "amount": 1}, secret="wrong").status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    @override_settings(**KEYS)
    def test_uncaptured_payment_waits_for_the_webhook(self):
        with self._razorpay(status="authorized"):
            order = self.api.post(self.url, {}, format="json").json()
            self.assertEqual(self._verify(order["order_id"]).json(), {"recorded": False, "needs_refund": False})
        self.assertEqual(Payment.objects.count(), 0)

    @override_settings(**KEYS)
    def test_money_for_a_paid_bill_is_flagged_not_lost(self):
        record_payment(self.invoice, balance_paise(self.invoice), Payment.Method.CASH)
        res = self._webhook({"id": "pay_x", "amount": 500, "notes": {"invoice_id": str(self.invoice.id)}})
        self.assertEqual(res.json(), {"detail": "needs_refund"})
        self.assertTrue(AuditLog.objects.filter(action="PAYMENT_NEEDS_REFUND").exists())

    @override_settings(**KEYS)
    def test_refund_case_is_remembered_when_the_bill_opens_again(self):
        with self._razorpay():
            order = self.api.post(self.url, {}, format="json").json()
            cash = record_payment(self.invoice, balance_paise(self.invoice), Payment.Method.CASH)
            self.assertEqual(self._verify(order["order_id"]).json(), {"recorded": False, "needs_refund": True})
            reverse_payment(cash, actor=None, reason="typo")
            # Razorpay sends the same payment again, by both roads: it must not pay the bill now.
            again = self._webhook({"id": "pay_1", "order_id": order["order_id"], "amount": self.first, "notes": []})
            self.assertEqual(again.json(), {"detail": "duplicate"})
            self.assertEqual(self._verify(order["order_id"]).json(), {"recorded": False, "needs_refund": True})
        self.assertFalse(Payment.objects.filter(gateway_payment_id="pay_1").exists())
        self.assertEqual(AuditLog.objects.filter(action="PAYMENT_NEEDS_REFUND").count(), 1)

    @override_settings(**KEYS)
    def test_paying_the_same_bill_in_two_tabs_flags_the_extra(self):
        full = balance_paise(self.invoice)
        record_payment(self.invoice, full - 1000, Payment.Method.CASH)
        res = self._webhook({"id": "pay_y", "amount": 5000, "notes": {"invoice_id": str(self.invoice.id)}})
        self.assertEqual(res.json(), {"detail": "recorded"})
        self.assertEqual(AuditLog.objects.get(action="PAYMENT_NEEDS_REFUND").metadata["refund_paise"], 4000)

    @override_settings(**KEYS)
    def test_other_payments_on_the_account_are_ignored_politely(self):
        for notes in ([], {}, {"invoice_id": "not-a-bill"}):
            self.assertEqual(self._webhook({"id": "pay_z", "amount": 500, "notes": notes}).status_code, 200)
        self.assertEqual(Payment.objects.count(), 0)

    @override_settings(**KEYS)
    def test_razorpay_being_down_gives_a_readable_message(self):
        with patch("apps.billing.gateway.client", side_effect=OSError("no route")):
            res = self.api.post(self.url, {}, format="json")
        self.assertEqual(res.status_code, 502)
        self.assertNotIn("no route", res.json()["detail"])

    # -- desk

    def test_desk_cannot_take_more_than_is_owed(self):
        staff = User.objects.create_user(username="desk", password="x", role=User.Role.STAFF, phone="+917000000001")
        self.api.force_authenticate(staff)
        url = f"/api/billing/invoices/{self.invoice.id}/payments"
        too_much = {"amount_paise": self.invoice.total_paise + 1, "method": "CASH"}
        self.assertEqual(self.api.post(url, too_much, format="json").status_code, 400)
        self.assertEqual(self.api.post(url, {**too_much, "amount_paise": 5000}, format="json").status_code, 201)


class ExtraHourBillTests(TestCase):
    def setUp(self):
        self.s = School()
        self.s.instructor(), self.s.vehicle()
        self.learner = self.s.learner()

    def _extra(self, **kw):
        return book_lesson(self.learner, self.s.at(9), CAR, kind="EXTRA", hours=2, **kw)

    def test_extra_hours_make_a_bill(self):
        lesson = self._extra()
        bill = Invoice.objects.get(lesson=lesson)
        self.assertEqual((bill.subtotal_paise, bill.status), (90000, "ISSUED"))
        self.assertGreater(bill.gst_paise, 0)
        self.assertFalse(fees_cleared(self.learner))

    def test_learner_cannot_use_extra_hours_to_skip_paying(self):
        api = APIClient()

        def ask(learner, hour):
            api.force_authenticate(learner.user)
            return api.post(
                "/api/lessons",
                {"start": self.s.at(hour).isoformat(), "vehicle_type": CAR, "kind": "EXTRA", "hours": 1},
                format="json",
            )

        new = self.s.learner()
        new.enrollments.update(status="PENDING")
        self.assertIn("course first", ask(new, 13).json()["detail"])
        mine = self.s.learner(hours=1)
        self.assertIn("Use those first", ask(mine, 13).json()["detail"])
        book_lesson(mine, self.s.at(12), CAR)
        self.assertEqual(ask(mine, 13).status_code, 201)
        self.assertIn("Pay the bill", ask(mine, 14).json()["detail"])
        bill = Invoice.objects.get(learner=mine, lesson__isnull=False)
        record_payment(bill, balance_paise(bill), Payment.Method.CASH)
        self.assertEqual(ask(mine, 14).status_code, 201)

    def test_cancelling_in_time_drops_the_bill(self):
        cancel_lesson(self._extra())
        self.assertEqual(Invoice.objects.get().status, "VOID")
        self.assertTrue(fees_cleared(self.learner))

    def test_cancelling_late_keeps_the_bill(self):
        lesson = self._extra()
        cancel_lesson(lesson, now=lesson.start - timedelta(hours=1))
        self.assertEqual(Invoice.objects.get().status, "ISSUED")

    def test_cancelling_after_paying_asks_for_a_refund(self):
        lesson = self._extra()
        bill = Invoice.objects.get()
        record_payment(bill, bill.total_paise, Payment.Method.UPI)
        cancel_lesson(lesson)
        bill.refresh_from_db()
        self.assertEqual(bill.status, "PAID")
        self.assertTrue(AuditLog.objects.filter(action="PAYMENT_NEEDS_REFUND").exists())
        self.assertLess(timezone.now(), lesson.start)
