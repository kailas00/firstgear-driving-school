import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class SendError(Exception):
    """Raised when a message provider fails to deliver a message."""


class MessageSender:
    def send(self, to: str, body: str) -> None:
        raise NotImplementedError("Subclasses must implement send().")


class ConsoleSender(MessageSender):
    def send(self, to: str, body: str) -> None:
        logger.info("Sending message to %s: %s", to, body)


class OpenWASender(MessageSender):
    def send(self, to: str, body: str) -> None:
        digits = "".join(ch for ch in to if ch.isdigit())
        base_url = settings.OPENWA_URL.rstrip("/")
        url = f"{base_url}/api/sessions/{settings.OPENWA_SESSION_ID}/messages/send-text"
        headers = {"X-API-Key": settings.OPENWA_API_KEY}
        payload = {"chatId": f"{digits}@c.us", "text": body}
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=10)
        except requests.RequestException as exc:
            raise SendError(f"OpenWA request failed: {exc}") from exc
        if not (200 <= response.status_code < 300):
            raise SendError(f"OpenWA returned status {response.status_code}")


def get_sender() -> MessageSender:
    provider = settings.WHATSAPP_PROVIDER
    if provider == "console":
        return ConsoleSender()
    if provider == "openwa":
        return OpenWASender()
    raise NotImplementedError(f"Unsupported WHATSAPP_PROVIDER: {provider}")


def notify_in_app(to: str, body: str) -> int:
    """Put the message in the FirstGear inbox of whoever has this phone number."""
    try:
        from apps.accounts.models import User

        from .models import Notice

        users = list(User.objects.filter(phone=to, is_active=True))
        Notice.objects.bulk_create([Notice(user=u, body=body.removeprefix("FirstGear: ")) for u in users])
        return len(users)
    except Exception:
        logger.exception("Could not save in-app notice")
        return 0


def send_quietly(to: str, body: str) -> bool:
    notify_in_app(to, body)
    try:
        get_sender().send(to, body)
        return True
    except SendError as exc:
        logger.warning("Failed to send message to %s: %s", to, exc)
        return False
