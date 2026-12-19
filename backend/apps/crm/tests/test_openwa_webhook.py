import hashlib
import hmac
import json

from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.crm.models import Activity, Enquiry

SECRET = "openwa-test-secret"


def _sign(raw_body: bytes, secret: str = SECRET) -> str:
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _payload(
    *,
    event="message.received",
    idempotency_key="idem-1",
    from_id="919876543210@c.us",
    body="Hi, I want car lessons",
    from_me=False,
    is_group=False,
    kind="individual",
    sender_phone=None,
) -> bytes:
    data = {
        "id": "msg-1",
        "from": from_id,
        "to": "919000000000@c.us",
        "body": body,
        "type": "chat",
        "timestamp": 1734590000,
        "isGroup": is_group,
        "kind": kind,
        "fromMe": from_me,
        "chatId": from_id,
    }
    if sender_phone is not None:
        data["senderPhone"] = sender_phone
    return json.dumps(
        {
            "event": event,
            "timestamp": 1734590000,
            "sessionId": "firstgear",
            "idempotencyKey": idempotency_key,
            "deliveryId": "del-1",
            "data": data,
        }
    ).encode("utf-8")


@override_settings(OPENWA_WEBHOOK_SECRET=SECRET)
class OpenWAWebhookTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def _post(self, raw_body: bytes, signature: str | None = None):
        extra = {"content_type": "application/json"}
        if signature is not None:
            extra["HTTP_X_OPENWA_SIGNATURE"] = signature
        return self.client.post("/api/crm/webhooks/openwa", data=raw_body, **extra)

    def test_valid_signed_message_creates_enquiry(self):
        raw = _payload()
        res = self._post(raw, _sign(raw))
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        enquiry = Enquiry.objects.get()
        self.assertEqual(enquiry.source, Enquiry.Source.WHATSAPP)
        self.assertEqual(enquiry.phone, "+919876543210")
        activity = Activity.objects.get(external_id="idem-1")
        self.assertEqual(activity.kind, Activity.Kind.WHATSAPP_IN)

    def test_bad_signature_401(self):
        raw = _payload()
        res = self._post(raw, "sha256=deadbeef")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_missing_signature_401(self):
        raw = _payload()
        res = self._post(raw, None)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_group_and_own_messages_ignored(self):
        raw_group = _payload(is_group=True, idempotency_key="idem-grp")
        raw_own = _payload(from_me=True, idempotency_key="idem-own")
        r1 = self._post(raw_group, _sign(raw_group))
        r2 = self._post(raw_own, _sign(raw_own))
        self.assertEqual(r1.status_code, status.HTTP_200_OK)
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_duplicate_idempotency_key_ignored(self):
        raw = _payload(idempotency_key="idem-dup")
        r1 = self._post(raw, _sign(raw))
        r2 = self._post(raw, _sign(raw))
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.assertEqual(Activity.objects.filter(external_id="idem-dup").count(), 1)

    def test_non_message_event_ignored(self):
        raw = _payload(event="session.ready", idempotency_key="idem-evt")
        res = self._post(raw, _sign(raw))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(Enquiry.objects.count(), 0)
