# FirstGear — Continuation Prompt

Paste everything below the line into the next AI coding assistant, opened in this same folder (`D:\projects\oodo hackathon`).

---

You are continuing development of **FirstGear**, a hackathon project (Odoo hackathon, 24 h): a management system for a driving school in Pune. The previous assistant designed and planned the current phase. Your job is to **build Phase 1 (CRM) by following the approved plan exactly**, task by task.

## 1. Read these first (in this order)

1. `docs/superpowers/plans/2026-12-19-crm-phase1.md` — **the approved implementation plan: 14 tasks. This is your work list.**
2. `docs/superpowers/specs/2026-12-19-crm-design.md` — the approved design the plan implements (intent, rules, access table, review decisions in §7.6, visual direction in §7.5.1).
3. `docs/reports/member-1.md`, `member-2.md`, `member-3.md` — what each teammate built.
4. `README.md`.

Do not redesign anything. If the plan and the code disagree, trust the code for how things exist today and the plan for what to build; note any conflict in your report.

## 2. Project state (as of 2026-12-19)

- Repo: `https://github.com/kailas00/firstgear-driving-school` (public), branch `main`. All three teammates' PRs (#1 backend foundation, #2 domain models, #3 frontend shell) are merged. Latest local commits add the CRM design and plan.
- **Backend** `backend/`: Django 6.1 + DRF, apps under `backend/apps/` (`core, accounts, courses, notifications, learners, fleet, lessons, licensing, billing, vault`). Session-cookie auth, UUID primary keys, money in integer paise, API routes **without trailing slashes**, role permissions in `apps/core/permissions.py` (`HasRole`, `ReadRolesWriteRoles`). Roles: `LEARNER, PARENT, INSTRUCTOR, STAFF, MECHANIC, OWNER`.
- **Frontend** `frontend/`: Next.js App Router + TypeScript + Tailwind + shadcn/ui + TanStack Query. Calls the API through a Next.js rewrite (`/api/*` → `BACKEND_URL`), helper `src/lib/api.ts`, roles nav in `src/config/nav.ts`.
- **Database:** local PostgreSQL 18, database `firstgear`, user `firstgear`, extension `btree_gist` installed. Connection string is in `backend/.env` (`DATABASE_URL`). Never print or commit `.env`.
- **Python env:** `backend/.venv` (Python 3.12) with all packages from `backend/requirements.txt`, including `cryptography`, `pqcrypto` (ML-KEM-768 verified working: functions `keygen()`, `encaps(pk)`, `decaps(sk, ct)`), `phonenumbers`, `django-ratelimit`, `django-otp`, `razorpay`, `fpdf2`.
- **Verified working:** `manage.py check`, migrations, `seed_demo` (idempotent), 18 backend tests pass on PostgreSQL; frontend `npm run lint` and `npm run build` pass; login through the frontend proxy works and tables load.
- **Phase 1 progress:** plan written, **no CRM code yet. Start at Task 1.**

## 3. How to run

PowerShell, backend:
```
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py seed_demo
python manage.py test
python manage.py runserver 8000
```
Frontend (second terminal):
```
cd frontend
npm install
npm run dev
```
Open http://localhost:3000/login. Demo users: `owner`, staff and instructors from `seed_base`; password is `SEED_PASSWORD` in `backend/.env`.

## 4. How to work

- Do the plan's tasks **in order, one at a time**. For each task: write the failing tests → run them and see them fail → implement → run the task's tests and then the **whole suite** (`python manage.py test`) → commit. Frontend tasks: `npm run lint` and `npm run build` must pass.
- Tick the task's checkboxes in the plan file as you finish steps, so the next session knows where you stopped.
- If your tool supports sub-agents, use cheaper models for routine tasks (the plan marks a suggested model per task) and the strongest model for tasks marked opus (dedup/intake, assignment, access rules, trial capacity, conversion, public endpoints). Review each task's diff before starting the next.
- Keep changes inside the files each task lists. Small, readable code; judges and beginner teammates read it.

## 5. Hard rules

1. **Commit messages are plain. Never add `Co-Authored-By`, "Generated with", or any AI attribution.** (The owner removed one before; it must not come back.)
2. Never commit secrets (`backend/.env`, `frontend/.env.local`). Placeholder names only in `.env.example`.
3. Do not push to GitHub or merge anything unless the owner asks. Commit locally on `main` (or a branch if the owner says so).
4. Do not install new packages beyond the plan without stating why in your report.
5. The backend enforces every access rule; frontend checks are display-only.
6. Do not change the approved design. If something in the plan is impossible, stop that task, explain the problem, and propose the smallest fix.
7. Visual direction for every screen (spec §7.5.1): warm off-white `#F6F4EE`, near-black `#111111` text and pill buttons with a round arrow icon, one lime accent `#D6F24C` used sparingly, olive `#3F5A0E` secondary, big tight two-line headlines with small uppercase eyebrow labels, ~24 px rounded cards. AI-generated images allowed in one consistent style; no real identifiable people, logos, number plates or text in images. Staff screens stay compact.

## 6. Bigger roadmap (after Phase 1, not now)

2. Trial → enrolment with documents and the **encrypted document vault** (AES-256-GCM per file, per-file key wrapped with hybrid X25519 + ML-KEM-768; Aadhaar masked to last 4; cryptographic erasure).
3. Scheduling with **PostgreSQL exclusion constraints** (no instructor/vehicle overlap), 45-min car / 30-min scooter, 6 AM–8 PM, 3-hour cancellation rule, lesson countdown, ₹450 extra lessons.
4. Lesson reports, skill progress, parent view, mock tests, readiness score.
5. Licence deadlines (30-day wait after LL, 6-month LL expiry).
6. Vehicles: papers, service reminders, photo breakdown reports, fine-to-driver tracing, live pickup tracking.
7. Billing: GST invoices (RTO fee shown separately, untaxed), instalments, Razorpay test mode with signed webhook, free UPI QR for counter payments.
8. Owner dashboard. Also: WhatsApp OTP login as an alternative to passwords, staff 2FA, rate limiting, audit log.
Deployment target: Vercel (stateless; Neon Postgres; cron endpoints instead of workers), with laptop + Cloudflare tunnel as backup.

## 7. When you stop

Before your session ends, write `docs/reports/continuation-<date>.md` with: tasks completed (with commit hashes), the task in progress and its exact step, test results, any deviation from the plan and why, and open problems. Commit it. The next session (possibly the original assistant) will resume from that report and the plan's checkboxes.
