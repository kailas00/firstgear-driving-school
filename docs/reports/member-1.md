# Member 1 Report — Backend Foundation

## Summary

Completed the FirstGear Django backend foundation on branch `m1-foundation`, including:
- Moved `requirements.txt` into `backend/requirements.txt` and pinned the 8 listed packages with `==`.
- Created `backend/config/` settings, URLs, WSGI (with `app = application`), and ASGI modules.
- Created all 10 app packages under `backend/apps/` (`core`, `accounts`, `courses`, `notifications`, plus empty skeletons for Member 2's `learners`, `fleet`, `lessons`, `licensing`, `billing`, `vault`) and registered all 10 in `INSTALLED_APPS` and `config/urls.py`.
- Implemented `core` (`BaseModel`, `AuditLog`, read-only admin, role permission helpers, `GET /api/health`, `seed_base` management command).
- Implemented `accounts` (`User` with UUID PK and Argon2id hashing, `InstructorProfile`, admin, CSRF/login/logout/me endpoints, read-only `/api/instructors` viewset, and 6 tests).
- Implemented `courses` (`Course` model, admin, explicit-field serializer, `/api/courses` viewset with read for authenticated roles and write for `OWNER`).
- Implemented `notifications` (`NotificationLog` model, admin, `MessageSender`/`ConsoleSender`/`get_sender()` skeleton).
- Added `backend/vercel.json` and updated root `.env.example`.

## File Tree

Excluding `.git/`, `backend/.venv/`, `__pycache__/`, and `backend/db.sqlite3`:

```text
.env.example
.gitignore
README.md
backend/
  manage.py
  requirements.txt
  vercel.json
  config/
    __init__.py
    asgi.py
    settings.py
    urls.py
    wsgi.py
  apps/
    __init__.py
    accounts/
      __init__.py
      admin.py
      apps.py
      models.py
      serializers.py
      tests.py
      urls.py
      views.py
      migrations/
        __init__.py
        0001_initial.py
    billing/
      __init__.py
      admin.py
      apps.py
      models.py
      tests.py
      urls.py
      migrations/
        __init__.py
    core/
      __init__.py
      admin.py
      apps.py
      models.py
      permissions.py
      tests.py
      urls.py
      views.py
      management/
        __init__.py
        commands/
          __init__.py
          seed_base.py
      migrations/
        __init__.py
        0001_initial.py
    courses/
      __init__.py
      admin.py
      apps.py
      models.py
      serializers.py
      tests.py
      urls.py
      views.py
      migrations/
        __init__.py
        0001_initial.py
    fleet/
      __init__.py
      admin.py
      apps.py
      models.py
      tests.py
      urls.py
      migrations/
        __init__.py
    learners/
      __init__.py
      admin.py
      apps.py
      models.py
      tests.py
      urls.py
      migrations/
        __init__.py
    lessons/
      __init__.py
      admin.py
      apps.py
      models.py
      tests.py
      urls.py
      migrations/
        __init__.py
    licensing/
      __init__.py
      admin.py
      apps.py
      models.py
      tests.py
      urls.py
      migrations/
        __init__.py
    notifications/
      __init__.py
      admin.py
      apps.py
      models.py
      senders.py
      tests.py
      urls.py
      migrations/
        __init__.py
        0001_initial.py
    vault/
      __init__.py
      admin.py
      apps.py
      models.py
      tests.py
      urls.py
      migrations/
        __init__.py
docs/
  reports/
    member-1.md
```

## Verification Commands

All Django commands were run in `backend/` with `backend\.venv\Scripts\python.exe` (Python 3.13.5), `DEBUG=True`, `ALLOWED_HOSTS=localhost,127.0.0.1,testserver`, and a temporary local `SEED_PASSWORD` env var (not committed).

| Command | Status | Result |
| --- | --- | --- |
| `python -m venv .venv` | PASS | Created `backend\.venv` (exit 0) |
| `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` | PASS | Installed all 8 requested packages and transitive dependencies (exit 0) |
| `python manage.py check` | PASS | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations` | PASS | Created `0001_initial.py` for `accounts`, `core`, `courses`, `notifications` |
| `python manage.py migrate` | PASS | Applied all migrations (`accounts`, `admin`, `auth`, `contenttypes`, `core`, `courses`, `notifications`, `sessions`) |
| `python manage.py seed_base` (run 1) | PASS | `Seeded 4 courses, 4 base users, and 10 instructors.` |
| `python manage.py seed_base` (run 2) | PASS | `Seeded 4 courses, 4 base users, and 10 instructors.` (idempotent) |
| `python manage.py seed_base` (no `SEED_PASSWORD`) | PASS (expected error) | `CommandError: SEED_PASSWORD environment variable is required.` (exit 1) |
| `python manage.py test` | PASS | `Ran 6 tests in 1.265s — OK` (re-run after CSRF fix) |

Additional smoke checks via `manage.py shell`:
- Seeded counts: `courses: 4`, `users: 14`, `instructors: 10`, `female_instructors: 4`, `shifts: ['MORNING', 'EVENING', 'BOTH']`.
- Password hash prefix on `owner`: `argon2`.
- Django `Client(enforce_csrf_checks=True)`:
  - `GET /api/auth/csrf` -> `200`, `csrftoken` cookie set (`True`).
  - `POST /api/auth/login` without `X-CSRFToken` -> `403` (`Forbidden (CSRF token missing.)`).
  - `POST /api/auth/login` with valid `X-CSRFToken` -> `200`, role `OWNER`.
  - `GET /api/instructors` -> `200`, `count: 10`, fields `['full_name', 'gender', 'id', 'is_active', 'phone', 'shift', 'teaches_car', 'teaches_scooter', 'user_id']`.
  - `POST /api/auth/logout` with rotated `csrftoken` -> `204`.

## Deviations from Spec

1. **`Django>=5.1` resolved to `Django==6.1.4`**: PyPI returned Django 6.1.4 as the latest version matching `>=5.1`. All checks, migrations, `seed_base`, and tests passed on it.
2. **`.env.example` `WHATSAPP_PROVIDER`**: Changed default value from `openwa` to `console` so local development works out of the box with `ConsoleSender`. Kept all existing entries (`VAULT_MASTER_KEY`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `CRON_SECRET`) and added `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, and `SEED_PASSWORD`.
3. **`backend/vercel.json` and `config/wsgi.py`**: Vercel's current official Django documentation uses zero-config detection of `manage.py` and `WSGI_APPLICATION`. Because the spec asked for `backend/vercel.json`, it was added using `@vercel/python` routing to `config/wsgi.py`, and `app = application` was added in `backend/config/wsgi.py`.
4. **`login_view.csrf_exempt = False` (`backend/apps/accounts/views.py`)**: DRF's `@api_view` marks views with `csrf_exempt = True`, and wrapping with `@csrf_protect` copied that attribute via `@wraps`, allowing unauthenticated login POSTs without a CSRF token during our smoke check. Clearing `login_view.csrf_exempt = False` ensures `CsrfViewMiddleware` strictly enforces CSRF on `POST /api/auth/login`.
5. **`DATABASE_URL` in `backend/config/settings.py`**: Read `DATABASE_URL` via `python-decouple` first (so `.env` values are loaded) and defaulted to `sqlite:///<BASE_DIR>/db.sqlite3` using `.as_posix()` to avoid Windows backslash issues and empty-string parsing.
6. **`User.REQUIRED_FIELDS = ["email", "phone"]`**: Added because `phone` is unique and non-nullable, so `createsuperuser` prompts for it cleanly.
7. **Notice on `requirements.txt` pinning**: Only the 8 packages listed in the spec were pinned in `backend/requirements.txt` (transitive dependencies are recorded below in `pip freeze`).

## `TODO(core)` Locations

- `backend/apps/accounts/views.py:1` — `# TODO(core): WhatsApp OTP login, staff 2FA, rate limiting, login lockout`
- `backend/apps/core/models.py:23` — `# TODO(core): write audit entries`
- `backend/apps/notifications/senders.py:18` — `# TODO(core): OpenWASender and MetaCloudSender`

## Failed or Skipped Items

- **WhiteNoise warning during `manage.py test`**: `UserWarning: No directory at: C:\gitodoo\firstgear-driving-school\backend\staticfiles\` (expected because `collectstatic` was not requested/run). Tests passed.
- **GitHub Pull Request creation**: `gh` CLI is not installed on this machine, so opening the PR could not be automated from the command line. The `m1-foundation` branch is pushed/ready to open a PR into `main` titled `Member 1: Backend foundation`.
- **PostgreSQL migration check**: Verified against SQLite (`db.sqlite3`) as configured by default; no local Postgres server was used.

## `pip freeze`

```text
argon2-cffi==25.1.0
argon2-cffi-bindings==26.2.0
asgiref==3.14.0
cffi==2.1.1
dj-database-url==3.2.0
Django==6.1.4
django-cors-headers==4.9.0
djangorestframework==3.18.3
psycopg2-binary==2.9.13
pycparser==3.12
python-decouple==3.8
sqlparse==0.6.1
tzdata==2026.6
whitenoise==6.12.0
```
