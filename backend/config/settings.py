"""Django settings for FirstGear backend."""
from pathlib import Path

import dj_database_url
from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = config("DEBUG", default=False, cast=bool)

if DEBUG:
    SECRET_KEY = config(
        "DJANGO_SECRET_KEY",
        default="insecure-dev-only-secret-key-do-not-use-in-production",
    )
else:
    SECRET_KEY = config("DJANGO_SECRET_KEY")

ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="", cast=Csv())

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    # Third-party apps
    "rest_framework",
    "corsheaders",
    # FirstGear apps
    "apps.core",
    "apps.accounts",
    "apps.courses",
    "apps.notifications",
    "apps.learners",
    "apps.fleet",
    "apps.lessons",
    "apps.licensing",
    "apps.billing",
    "apps.vault",
    "apps.crm",
    "apps.reminders",
    "apps.insights",
    "apps.tracking",
    "apps.practice",
    "apps.privacy",
    "apps.recovery",
    "apps.reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database configuration via DATABASE_URL, defaulting to local SQLite.
DEFAULT_SQLITE_URL = f"sqlite:///{(BASE_DIR / 'db.sqlite3').as_posix()}"
DATABASE_URL = config("DATABASE_URL", default="") or DEFAULT_SQLITE_URL
DATABASES = {
    "default": dj_database_url.config(default=DATABASE_URL),
}

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "apps.privacy.backends.LockoutAwareModelBackend",
]

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "en-in"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(config("MEDIA_ROOT", default=str(BASE_DIR / "media")))

# Document vault, billing, and cron settings
VAULT_MASTER_KEY = config("VAULT_MASTER_KEY", default="")
RAZORPAY_KEY_ID = config("RAZORPAY_KEY_ID", default="")
RAZORPAY_KEY_SECRET = config("RAZORPAY_KEY_SECRET", default="")
RAZORPAY_WEBHOOK_SECRET = config("RAZORPAY_WEBHOOK_SECRET", default="")
SCHOOL_UPI_ID = config("SCHOOL_UPI_ID", default="firstgear@upi")
CRON_SECRET = config("CRON_SECRET", default="")

# Wave 2 scheduling, credits, recovery, and tracking settings
CANCELLATION_CUTOFF_HOURS = config("CANCELLATION_CUTOFF_HOURS", default=3, cast=int)
PARTIAL_LESSON_THRESHOLD_PERCENT = config("PARTIAL_LESSON_THRESHOLD_PERCENT", default=50, cast=int)
AVERAGE_SPEED_KMPH = config("AVERAGE_SPEED_KMPH", default=25, cast=float)
DEMO_MODE = config("DEMO_MODE", default=False, cast=bool)
FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:3000")
RECOVERY_WEIGHTS = {
    "same_time": 40,
    "same_instructor": 25,
    "familiar_vehicle": 10,
    "shift_penalty_per_15m": -1,
    "shift_penalty_cap": -20,
    "distance_penalty_per_km": -1,
    "distance_penalty_cap": -10,
    "keep_day_bonus": 5,
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# CORS and CSRF
CORS_ALLOWED_ORIGINS = config("CORS_ALLOWED_ORIGINS", default="", cast=Csv())
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())
CORS_ALLOW_CREDENTIALS = True

# Session and CSRF cookies
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_AGE = 60 * 60 * 8

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 31536000
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
    SECURE_REFERRER_POLICY = "same-origin"
    if "postgresql" in DATABASES["default"].get("ENGINE", ""):
        DATABASES["default"]["CONN_MAX_AGE"] = 0
        DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = "require"

# Notifications
WHATSAPP_PROVIDER = config("WHATSAPP_PROVIDER", default="console")
OPENWA_URL = config("OPENWA_URL", default="http://localhost:2785")
OPENWA_API_KEY = config("OPENWA_API_KEY", default="")
OPENWA_SESSION_ID = config("OPENWA_SESSION_ID", default="")
OPENWA_WEBHOOK_SECRET = config("OPENWA_WEBHOOK_SECRET", default="")
STAFF_WHATSAPP_2FA = config("STAFF_WHATSAPP_2FA", default=False, cast=bool)

# Cache (used by django-ratelimit and per-phone rate checks)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

# CRM settings
CRM_WORK_START = config("CRM_WORK_START", default="06:00")
CRM_WORK_END = config("CRM_WORK_END", default="20:00")
CRM_RESPONSE_MINUTES = config("CRM_RESPONSE_MINUTES", default=30, cast=int)
CRM_TRUSTED_PROXY_COUNT = config("CRM_TRUSTED_PROXY_COUNT", default=0, cast=int)
if DEBUG:
    CRM_WHATSAPP_WEBHOOK_SECRET = config(
        "CRM_WHATSAPP_WEBHOOK_SECRET",
        default="dev-whatsapp-webhook-secret",
    )
else:
    CRM_WHATSAPP_WEBHOOK_SECRET = config("CRM_WHATSAPP_WEBHOOK_SECRET")

# Shared settings used by several features (added once here so parallel work doesn't collide)
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(config("MEDIA_ROOT", default=str(BASE_DIR / "media")))
CRON_SECRET = config("CRON_SECRET", default="")
VAULT_MASTER_KEY = config("VAULT_MASTER_KEY", default="")
RAZORPAY_KEY_ID = config("RAZORPAY_KEY_ID", default="")
RAZORPAY_KEY_SECRET = config("RAZORPAY_KEY_SECRET", default="")
RAZORPAY_WEBHOOK_SECRET = config("RAZORPAY_WEBHOOK_SECRET", default="")
SCHOOL_UPI_ID = config("SCHOOL_UPI_ID", default="firstgear@upi")
RTO_FEE_PAISE = config("RTO_FEE_PAISE", default=0, cast=int)
OPENWA_URL = config("OPENWA_URL", default="http://localhost:2785")
OPENWA_API_KEY = config("OPENWA_API_KEY", default="")
OPENWA_SESSION_ID = config("OPENWA_SESSION_ID", default="")
OPENWA_WEBHOOK_SECRET = config("OPENWA_WEBHOOK_SECRET", default="")
STAFF_WHATSAPP_2FA = config("STAFF_WHATSAPP_2FA", default=False, cast=bool)

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
}
