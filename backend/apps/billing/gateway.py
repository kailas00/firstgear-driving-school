"""Online payments. One switch: are Razorpay keys set?

* Keys set          -> real Razorpay Checkout (test or live, depending on the keys)
* No keys, demo on  -> a practice checkout that goes through the same webhook code
* No keys, demo off -> online payment is off; learners pay at the school desk

A payment is only ever recorded by `capture`, whichever way the news arrives (the
browser coming back, or Razorpay's webhook). The same payment id is recorded once.
"""

import hashlib
import hmac

import razorpay
from django.conf import settings
from django.db import IntegrityError, transaction

from apps.core.audit import log_audit

from .models import GatewayOrder, GatewayPayment, Invoice, Payment
from .services import balance_paise, record_payment

RAZORPAY, DEMO, DESK = "razorpay", "demo", "desk"


class GatewayError(Exception):
    """A payment problem, in words the payer can act on."""


def provider() -> str:
    if settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET:
        return RAZORPAY
    return DEMO if settings.DEMO_MODE else DESK


def is_test_mode() -> bool:
    return provider() == DEMO or settings.RAZORPAY_KEY_ID.startswith("rzp_test_")


def client():
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def create_order(invoice: Invoice, amount_paise: int) -> GatewayOrder:
    try:
        order = client().order.create(
            {
                "amount": amount_paise,
                "currency": "INR",
                "receipt": invoice.number[:40] if invoice.number else str(invoice.id)[:40],
                "notes": {"invoice_id": str(invoice.id)},
            }
        )
    except Exception as exc:  # the SDK raises many types; none should reach the learner raw
        raise GatewayError("The payment service didn't answer. Please try again in a minute.") from exc
    return GatewayOrder.objects.create(invoice=invoice, order_id=order["id"], amount_paise=amount_paise)


def verify_checkout(invoice: Invoice, order_id: str, payment_id: str, signature: str) -> str:
    """Called when the browser returns from Razorpay. Says what
    happened to the money: recorded, needs_refund or waiting.

    The order must be one we made for this very bill, so a signature from a cheaper
    bill can't be reused. Waiting means Razorpay hasn't captured the money yet; the
    webhook will finish the job.
    """
    order = GatewayOrder.objects.filter(invoice=invoice, order_id=order_id).first()
    if order is None:
        raise GatewayError("This payment doesn't belong to this bill.")
    expected = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode(), f"{order.order_id}|{payment_id}".encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise GatewayError("We couldn't confirm this payment. If money left your account, contact the school.")
    try:
        details = client().payment.fetch(payment_id)
    except Exception:
        return "waiting"
    if details.get("status") != "captured":
        return "waiting"
    result = capture(order.invoice, payment_id, int(details["amount"]))
    if result == "duplicate":
        seen = GatewayPayment.objects.filter(payment_id=payment_id).first()
        return seen.outcome if seen else "recorded"
    return result


def capture(invoice: Invoice, payment_id: str, amount_paise: int, *, ip_address=None) -> str:
    """Handle a captured payment exactly once. Returns what happened."""
    if Payment.objects.filter(gateway_payment_id=payment_id).exists():
        return "duplicate"
    try:
        with transaction.atomic():
            locked = Invoice.objects.select_for_update().get(pk=invoice.pk)
            owed = 0 if locked.status == Invoice.Status.VOID else balance_paise(locked)
            outcome = GatewayPayment.Outcome.RECORDED if owed > 0 else GatewayPayment.Outcome.NEEDS_REFUND
            # The unique id stops here if this payment was dealt with before, refund cases included.
            GatewayPayment.objects.create(
                invoice=locked, payment_id=payment_id, amount_paise=amount_paise, outcome=outcome
            )
            if amount_paise > owed:
                # Real money the bill doesn't need (two tabs open, or a cancelled bill): never drop it silently.
                log_audit(
                    None, "PAYMENT_NEEDS_REFUND", "Invoice", str(locked.id),
                    metadata={"gateway_payment_id": payment_id, "refund_paise": amount_paise - owed},
                )
            if owed > 0:
                record_payment(
                    locked, amount_paise, Payment.Method.RAZORPAY,
                    reference=f"Razorpay {payment_id}", gateway_payment_id=payment_id, ip_address=ip_address,
                )
    except IntegrityError:
        # Seen before, or the webhook and the browser arrived together and the other one won.
        return "duplicate"
    return str(outcome.value)
