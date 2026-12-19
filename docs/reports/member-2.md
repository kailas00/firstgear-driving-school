# Member 2 Report — Domain Models & APIs

## Branch & Base Commit

- **Working branch:** `m2-domain`
- **Base branch / commit:** `origin/m1-foundation` (`3e8b65413ca5e918dd01d32de0ab6d5697f47f74`)
- **Note:** At the time of work, Member 1's `m1-foundation` branch had not yet been merged into `origin/main` (`a6a96caa8b37ec36168811981bc96fb923e25274`). Per user confirmation to proceed, `m2-domain` was branched from `origin/m1-foundation` without modifying `main`.
- **No changes** were made to `config/settings.py`, `config/urls.py`, `requirements.txt`, `core`, `accounts`, `courses`, `notifications`, or `frontend/`.
- **New packages installed:** None.

## File Tree of Member 2 Apps

```
backend/apps/billing/
  __init__.py
  admin.py
  apps.py
  migrations/
    __init__.py
    0001_initial.py
    0002_initial.py
  models.py
  tests.py
  urls.py
backend/apps/fleet/
  __init__.py
  admin.py
  apps.py
  migrations/
    __init__.py
    0001_initial.py
  models.py
  serializers.py
  tests.py
  urls.py
  views.py
backend/apps/learners/
  __init__.py
  admin.py
  apps.py
  management/
    __init__.py
    commands/
      __init__.py
      seed_demo.py
  migrations/
    __init__.py
    0001_initial.py
  models.py
  serializers.py
  tests.py
  urls.py
  views.py
backend/apps/lessons/
  __init__.py
  admin.py
  apps.py
  migrations/
    __init__.py
    0001_initial.py
  models.py
  tests.py
  urls.py
backend/apps/licensing/
  __init__.py
  admin.py
  apps.py
  migrations/
    __init__.py
    0001_initial.py
  models.py
  tests.py
  urls.py
backend/apps/vault/
  __init__.py
  admin.py
  apps.py
  migrations/
    __init__.py
    0001_initial.py
  models.py
  tests.py
  urls.py
```

## Verification Commands & Results

Environment: Windows PowerShell 5.1, Python 3.12.10 (`C:\Users\sonus\AppData\Local\Programs\Python\Python312\python.exe`), `backend/.venv`, Django 6.1.4, SQLite default database (`DEBUG=True`, `SEED_PASSWORD` set for seeding).

| Command | Result | Notes |
|---|---|---|
| `python -m venv backend\.venv` | PASS | Created venv using Python 3.12.10 |
| `pip install -r backend\requirements.txt` | PASS | Installed Django 6.1.4, DRF 3.18.3, and existing deps |
| `python manage.py check` | PASS | `System check identified no issues (0 silenced).` |
| `python manage.py makemigrations learners fleet lessons licensing billing vault` | PASS | Generated `0001_initial.py` for all 6 apps and `billing/0002_initial.py` |
| `python manage.py migrate` | PASS | All migrations applied cleanly |
| `python manage.py seed_demo` (run 1) | PASS | Called `seed_base`, then seeded fleet, learners, parents, enquiries, mock questions |
| `python manage.py seed_demo` (run 2) | PASS | Idempotent; verified row counts: 4 courses, 21 users, 12 cars, 6 scooters, 5 learners, 5 licence records, 2 parent links, 5 enquiries, 10 mock questions |
| `python manage.py seed_demo` (without `SEED_PASSWORD`) | PASS (expected error) | Raised `CommandError: SEED_PASSWORD environment variable is required.` |
| `python manage.py test` | PASS | `Ran 18 tests in 2.252s` — `OK` (includes Member 1's 6 tests + Member 2's 12 tests). Minor Django warning: `No directory at: backend\staticfiles\` (from Member 1's WhiteNoise setting). |

## API Endpoints Implemented

| Route | ViewSet | Read Roles | Write Roles | Exact Serializer Fields |
|---|---|---|---|---|
| `/api/enquiries` | `ModelViewSet` | STAFF, OWNER | STAFF, OWNER | `id, name, phone, source, course_interest, course_interest_name, has_learner_licence, preferred_time, pickup_address, status, notes, created_at` |
| `/api/learners` | `ReadOnlyModelViewSet` | STAFF, OWNER | — | `id, username, full_name, phone, date_of_birth, pickup_address, prefers_female_instructor` |
| `/api/vehicles` | `ModelViewSet` | STAFF, OWNER, MECHANIC, INSTRUCTOR | STAFF, OWNER | `id, name, registration_number, vehicle_type, make_model, is_dual_control, status, odometer_km` |

`select_related` is used on `EnquiryViewSet` (`course_interest`) and `LearnerViewSet` (`user`).

## Deviations & Notes

1. **Branched from `origin/m1-foundation` instead of `main`:** `origin/main` did not yet contain Member 1's PR merge (`3e8b654`). `main` was left untouched.
2. **Django version (`CheckConstraint` syntax):** Installed version is `Django==6.1.4`, which uses `condition=` (introduced in Django 5.1). Used `condition=` on both `lesson_end_after_start` and `skill_rating_score_1_to_5`.
3. **`Enquiry.Meta.verbose_name_plural = "enquiries"`:** Added for readable Django admin display instead of "Enquirys".
4. **`limit_choices_to` uses role string literals** (e.g. `{"role": "INSTRUCTOR"}`) instead of importing `User`, complying with the rule to reference `settings.AUTH_USER_MODEL` and never import `User` directly in models.
5. **`seed_demo` idempotency for `Enquiry` and `MockQuestion`:** Keyed `update_or_create` on `phone` for `Enquiry` and `text` for `MockQuestion` so repeated runs do not duplicate rows.
6. **Pull request creation:** Push to `origin/m2-domain` is attempted next; if GitHub CLI (`gh`) is not installed locally, the PR link/title will be noted in the final summary for manual opening.

## `TODO(core)` Inventory

| File:Line | Comment |
|---|---|
| `backend/apps/learners/models.py:47` | `# TODO(core): trial to enrollment conversion` |
| `backend/apps/learners/models.py:130` | `# TODO(core): lesson countdown` |
| `backend/apps/fleet/models.py:136` | `# TODO(core): photo/video upload` |
| `backend/apps/fleet/models.py:159` | `# TODO(core): trace driver from lesson` |
| `backend/apps/lessons/models.py:10` | `# TODO(core): PostgreSQL exclusion constraints for instructor and vehicle overlap` |
| `backend/apps/licensing/models.py:8` | `# TODO(core): 30-day wait and 6-month expiry rules` |
| `backend/apps/billing/models.py:9` | `# TODO(core): numbering and totals` |
| `backend/apps/vault/models.py:1` | `# TODO(core): AES-256-GCM encryption + hybrid ML-KEM key wrapping. Files are never stored in plain form.` |

## Skipped / Not Done

- No lessons, licensing, billing, or vault API endpoints were added (marked CORE / models + admin only per instructions).
- No PostgreSQL exclusion constraint testing was performed because local verification uses SQLite (`DATABASE_URL` unset) and exclusion constraints are explicitly deferred to `TODO(core)`.
- No file upload, encryption, Aadhaar handling, payment gateway, or reminder logic was implemented.
