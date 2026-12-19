# FirstGear – Driving School Management System

One platform that takes a learner from the first enquiry to the day they get their licence:
no paper, no lost messages, no double bookings, sensitive data kept safe.

## Core features
- Unified enquiry inbox -> trial -> one-click enrollment
- Conflict-free scheduling of instructors and vehicles (enforced in the database)
- Instructor lesson reports, skill progress, mock tests, readiness score
- RTO / learner's licence deadline tracking (30-day wait, 6-month expiry)
- Vehicle papers, service reminders, photo breakdown reports, fine-to-driver tracing
- Live pickup tracking
- GST billing, instalments, UPI / cash / gateway payments
- Owner dashboard (revenue, car cost, first-try pass rate, conversion)

## Security
- Password login (Argon2id) plus optional WhatsApp OTP; staff 2FA
- Role-based access with object-level checks
- Encrypted document vault (AES-256-GCM, hybrid post-quantum key wrapping)
- Rate limiting, audit log, signed payment webhooks

## Stack
Django, HTMX, Tailwind, PostgreSQL, deployable on Vercel (stateless) or Docker.

## Setup
```
cp .env.example .env
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
(Project code is added as the build progresses.)
