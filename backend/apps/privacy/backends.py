from django.contrib.auth.backends import ModelBackend
from django.core.cache import cache

LOCKOUT_THRESHOLD = 5
LOCKOUT_WINDOW_SECONDS = 900  # 15 minutes


def lock_key_for_username(username: str) -> str:
    return f"login_lock:user:{username.strip().lower()}"


def fail_key_for_username(username: str) -> str:
    return f"login_fail:user:{username.strip().lower()}"


def fail_key_for_ip(ip: str) -> str:
    return f"login_fail:ip:{ip.strip()}"


def is_username_locked(username: str) -> bool:
    if not username:
        return False
    return bool(cache.get(lock_key_for_username(username)))


class LockoutAwareModelBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username and is_username_locked(str(username)):
            return None
        return super().authenticate(request, username=username, password=password, **kwargs)
