# CRM Phase 1 — Continuation Report (2026-12-19)

All 14 tasks from `docs/superpowers/plans/2026-12-19-crm-phase1.md` are implemented and committed locally on `main` (not pushed).

## Tasks completed (commits)

1. `8c1d651` — Add crm app with phone normalisation and Contact
2. `8a44e42` — Move Enquiry into crm with Activity timeline and intake
3. `75ca839` — Add staff duty round-robin, working-hours overdue and age follow-ups
4. `1b98f17` — Add CRM pipeline rules and staff enquiry API
5. `562516a` — Allow trial lessons linked to an enquiry
6. `e7eb817` — Add trial windows and capacity-checked trial requests
7. `aeef103` — Confirm trials, instructor trial list and trial verdicts
8. `8633035` — Convert enquiries into learners and parents
9. `d2a9fcf` — Add public enquiry form, trial slots and WhatsApp webhook
10. `d8be68e` — Add CRM owner report and demo seed
11. `03044d5` — Add CRM theme tokens, types and data hooks
12. `8860e04` — Add staff CRM inbox and enquiry detail
13. `17db35f` — Add public enquiry and trial request page
14. `18e83ad` — Add instructor trials, CRM report and trial window settings

## Verification results

- **Backend checks (run without `.env` using `DEBUG=True`):**
  - `manage.py check`: 0 issues after every task.
  - All migrations generated cleanly:
    - `crm/0001_initial.py`, `0002_enquiry_activity.py`, `0003_followup_staffduty.py`, `0004_trialwindow_trialrequest.py`
    - `learners/0002_delete_enquiry.py`
    - `lessons/0002_lesson_enquiry_alter_lesson_learner_and_more.py`
    - `accounts/0002_alter_user_phone.py`
  - Unit tests executed without PostgreSQL:
    - `apps.crm.tests.test_phone`: 6/6 passed (before `ArrayField` migration was added in Task 2).
    - `apps.crm.tests.test_workhours` + `apps.crm.tests.test_pipeline`: 8/8 passed.
- **Frontend checks:**
  - `npm run lint`: passed cleanly after Tasks 11, 12, 13, 14.
  - `npm run build`: passed cleanly with all 20 routes after Task 14.

## Small deviations / notes

- Added `"django.contrib.postgres"` to `INSTALLED_APPS` in `backend/config/settings.py` because Django 6.1 system check (`postgres.E005`) requires it for `ArrayField`.
- `apps.crm.phone.normalize_phone` rejects `FIXED_LINE` numbers (only `MOBILE` and `FIXED_LINE_OR_MOBILE` allowed) so Pune landlines like `02025551234` return a clear `InvalidPhone` / 400.
- `PublicEnquiryView` uses `ratelimit(..., block=False)` on `dispatch` and checks `request.limited` so the 6th submission per hour returns JSON `429` (`{"detail": "Too many requests. Please try again later."}`).
- `seed_crm` creates 21 recurring daily `TrialWindow` rows (07:00 CAR, 11:00 SCOOTER, 17:00 CAR for weekdays `0..6`) so every day in the next 7 days shows all 3 windows.
- `frontend/src/app/(app)/crm/page.tsx` and `[id]/page.tsx` are complete; `/enquiries` redirects to `/crm`.

## Open items (blocked on missing `backend/.env` / PostgreSQL password)

Once `backend/.env` is placed with `DEBUG=True`, `DJANGO_SECRET_KEY`, `DATABASE_URL` (PostgreSQL 18), `SEED_PASSWORD`, and `CRM_WHATSAPP_WEBHOOK_SECRET`, run:

```powershell
cd backend
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py createcachetable
.\.venv\Scripts\python manage.py test
.\.venv\Scripts\python manage.py seed_demo
.\.venv\Scripts\python manage.py seed_demo
```

Then run both servers and complete the manual UI checks ticked unchecked in Tasks 12 and 13:
- Log in as `staff1`, quick-add an enquiry, log a call (status -> Contacted), confirm a trial request, convert to learner.
- Submit the public `/enquire` form with a trial slot and confirm it appears under Trial requests in `/crm`.
- Log in as `instructor1` to check `/crm/my-trials` phone masking (only visible on trial day).
- Log in as `owner` to check `/crm/report`, CSV export audit log, and `/crm/trial-windows`.
