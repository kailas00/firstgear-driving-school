"""Warn a school before it goes live with unsafe settings. Runs on every `manage.py` command."""

from django.conf import settings
from django.core.checks import Error, Warning, register


@register()
def payment_settings(app_configs, **kwargs):
    problems = []
    key, secret = settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET
    if bool(key) != bool(secret):
        problems.append(
            Error("Only one of RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET is set.", hint="Set both, or neither.",
                  id="firstgear.E001")
        )
    if key.startswith("rzp_live_") and settings.DEMO_MODE:
        problems.append(
            Error("DEMO_MODE is on with live Razorpay keys. Anyone could sign in as the owner.",
                  hint="Set DEMO_MODE=False.", id="firstgear.E002")
        )
    if key and not settings.RAZORPAY_WEBHOOK_SECRET:
        problems.append(
            Warning("Razorpay keys are set but RAZORPAY_WEBHOOK_SECRET is empty.",
                    hint="Without the webhook, a payment is missed when the learner closes the tab too early.",
                    id="firstgear.W001")
        )
    return problems
