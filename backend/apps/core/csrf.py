"""CSRF middleware that also works when the app is opened over a local network.

During a demo the laptop's address changes with the Wi-Fi (localhost, then
192.168.x.x, then 10.x.x.x). Django only trusts the origins listed in
CSRF_TRUSTED_ORIGINS, so every login and form post failed with a 403 as soon
as someone opened the site by its network address.

When DEBUG or DEMO_MODE is on, this also trusts origins whose host is
localhost or a private network address. The CSRF token itself is still
checked. In production (both flags off) behaviour is exactly Django's.
"""

import ipaddress
from urllib.parse import urlsplit

from django.conf import settings
from django.middleware.csrf import CsrfViewMiddleware


def is_local_origin(origin: str) -> bool:
    try:
        parts = urlsplit(origin)
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    host = parts.hostname
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback


class LocalNetworkCsrfMiddleware(CsrfViewMiddleware):
    def _origin_verified(self, request):
        if super()._origin_verified(request):
            return True
        if not (settings.DEBUG or getattr(settings, "DEMO_MODE", False)):
            return False
        return is_local_origin(request.META.get("HTTP_ORIGIN", ""))


# Django REST Framework runs its own CSRF check for logged-in API calls, using
# Django's plain middleware class. Point it at the class above so the same
# local-network rule applies to every button, not just to login.
from rest_framework import exceptions  # noqa: E402
from rest_framework.authentication import SessionAuthentication  # noqa: E402


class LocalNetworkSessionAuthentication(SessionAuthentication):
    def enforce_csrf(self, request):
        def dummy_get_response(request):  # pragma: no cover - never called
            return None

        check = LocalNetworkCsrfMiddleware(dummy_get_response)
        check.process_request(request)
        reason = check.process_view(request, None, (), {})
        if reason:
            raise exceptions.PermissionDenied(f"CSRF Failed: {reason}")
