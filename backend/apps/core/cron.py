import hmac

from django.conf import settings


def _candidates(request) -> list[str]:
    values = [request.headers.get("X-Cron-Secret", "")]
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        values.append(auth[len("Bearer "):])
    return [v for v in values if v]


def cron_authorized(request) -> bool:
    """True when the request carries CRON_SECRET.

    Accepts the X-Cron-Secret header or "Authorization: Bearer <secret>" (what Vercel Cron sends).
    Never from the query string, so the secret stays out of access logs. Always False when CRON_SECRET is empty, so an unset secret never opens the door.
    """
    expected = settings.CRON_SECRET or ""
    if not expected:
        return False
    expected_bytes = expected.encode("utf-8")
    return any(hmac.compare_digest(v.encode("utf-8"), expected_bytes) for v in _candidates(request))
