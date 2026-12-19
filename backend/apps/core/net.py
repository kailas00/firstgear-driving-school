import ipaddress

from django.conf import settings


def client_ip(request) -> str:
    """Return the client IP, trusting X-Forwarded-For only as far as our own proxies.

    Each proxy appends the address it received the request from, so the leftmost
    entries can be forged by the client. With CRM_TRUSTED_PROXY_COUNT = N (the
    number of proxies we run in front of Django), the real client address is the
    Nth entry counted from the right. N = 0 ignores the header entirely.
    """
    remote = request.META.get("REMOTE_ADDR", "") or ""
    proxies = int(getattr(settings, "CRM_TRUSTED_PROXY_COUNT", 0) or 0)
    if proxies <= 0:
        return remote

    hops = [h.strip() for h in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if h.strip()]
    if len(hops) < proxies:
        return remote
    candidate = hops[-proxies]
    try:
        ipaddress.ip_address(candidate)
    except ValueError:
        return remote
    return candidate
