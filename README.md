# FirstGear

A driving school management system, built in 24 hours at the Odoo hackathon.

The school we built it for is a real kind of place: a driving school in Pune with about 120 new learners a month, 12 cars, 6 scooters and 10 instructors. Today it runs on WhatsApp chats, a whiteboard and paper folders. Enquiries get forgotten, two learners get the same car, licence deadlines slip, and nobody can say where the money went. FirstGear puts the whole learner journey in one place, from the first enquiry to the licence.

Try it fast: start the app with `DEMO_MODE=True`, and the login page shows a **Try it as…** box. One click signs you in as any role.

## What it does

- **One inbox for enquiries.** Website form, calls and walk-ins land in the same list. On-duty staff get them in turn so nobody sits on a lead.
- **Free trial lessons.** A visitor picks a slot in the next 7 days, staff confirm it with a car and an instructor. Trials never touch credits or invoices, so they really are free.
- **Scheduling that can't double book.** The database itself refuses two lessons that overlap on the same car or instructor. Slots follow instructor shifts, car vs scooter lesson length, and a preference for a female instructor.
- **Lesson credits.** Lesson hours are a ledger, not a number we edit. Late cancels (under 3 hours) use up the hours, school cancellations give them back.
- **Billing.** GST invoices (18% on school fees, RTO fees kept separate and untaxed), cash, UPI and Razorpay payments, PDF receipts.
- **Breakdown recovery.** If a car or instructor drops out, it proposes new slots for the affected lessons, learners with a test coming up first. A person approves the plan.
- **Licence tracking.** Learner's licence dates, the 30 day wait before a test, test booking blocked until fees are cleared.
- **Encrypted document vault.** Aadhaar and licence scans are encrypted with AES-256-GCM, and each file key is wrapped with X25519 plus ML-KEM-768 (post-quantum). Only the last 4 Aadhaar digits are stored.
- **Parents.** A parent sees only their child, and only the parts the learner allowed.
- **Pickup tracking, mock theory tests, fleet and maintenance alerts, payroll and revenue reports.**
- **Email reminders.** Sign up and log in with a username and password, or with Google. Lesson, payment, licence and recovery reminders go by email to the address you registered and confirmed. You can turn them off under Profile.

Five roles can log in: owner, staff, instructor, learner, parent. Each sees a different menu. Mechanics have no login; they are contacts that staff and instructors can call.

## Screenshots

| Landing & Enquiry | Log in (Username/Password, Google & Demo) |
|---|---|
| ![Landing page](screenshots/01-landing.jpg) | ![Login page](screenshots/02-login.jpg) |

| Learner — Book a Lesson | Learner — Pickup Pin Map |
|---|---|
| ![Book a lesson](screenshots/04-learner-book-lesson.jpg) | ![Pickup pin map](screenshots/06-pickup-pin-map.jpg) |

| Learner — Encrypted Documents | Fees & Payments |
|---|---|
| ![Learner documents](screenshots/07-learner-documents.jpg) | ![Fees and payments](screenshots/09-fees-payments.jpg) |

| Enquiry Inbox (CRM) | Owner Dashboard |
|---|---|
| ![Enquiry inbox](screenshots/14-enquiry-inbox.jpg) | ![Owner dashboard](screenshots/08-owner-dashboard.jpg) |

| Instructor — Live Pickup Route Map | Vehicles & Fuel |
|---|---|
| ![Instructor live map](screenshots/15-instructor-live-map.jpg) | ![Vehicles and fuel](screenshots/11-vehicles-fuel.jpg) |

| Breakdown Recovery | Licences & Test Results |
|---|---|
| ![Breakdown recovery](screenshots/10-breakdown-recovery.jpg) | ![Licences and test results](screenshots/13-licences-test-results.jpg) |

| Reports & Expenses |
|---|
| ![Reports and expenses](screenshots/12-reports-expenses.jpg) |

## Stack

| Part | What we used |
|---|---|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind, shadcn/ui, TanStack Query |
| Backend | Django 6, Django REST Framework |
| Database | PostgreSQL (needed for the no-double-booking rule) |
| Messaging | Email through SMTP (Gmail works; prints to the terminal in development) |
| Payments | Razorpay (webhook verified by signature), UPI links and QR |

How a request flows: the browser calls `/api/...` on the Next.js app, Next forwards it to Django, Django checks the session and role, a service function applies the business rule inside a transaction, and PostgreSQL has the last word.

```
browser  ->  Next.js (/api rewrite)  ->  Django + DRF  ->  PostgreSQL
                                           |
                                           +-> SMTP (email reminders)
```

## Run it on your machine

You need Python 3.12, Node 20 or newer, and PostgreSQL. Git, obviously.

### 1. Get the code

```bash
git clone https://github.com/kailas00/firstgear-driving-school.git
cd firstgear-driving-school
```

### 2. Database

Create an empty PostgreSQL database and a user that can use it:

```sql
CREATE USER firstgear WITH PASSWORD 'pick-a-password' CREATEDB;
CREATE DATABASE firstgear OWNER firstgear;
```

SQLite will not work. The overlap rule on lessons is a Postgres feature.

### 3. Backend

```bash
cd backend
python -m venv .venv
```

Activate it: `.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on Mac and Linux. Then:

```bash
pip install -r requirements.txt
```

Make a file called `backend/.env` (it is git-ignored, don't commit it):

```env
DEBUG=True
DJANGO_SECRET_KEY=any-long-random-string
DATABASE_URL=postgres://firstgear:pick-a-password@localhost:5432/firstgear
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:3000
CSRF_TRUSTED_ORIGINS=http://localhost:3000
SEED_PASSWORD=choose-a-demo-password
VAULT_MASTER_KEY=<see below>
DEMO_MODE=True
RAZORPAY_WEBHOOK_SECRET=demo-secret
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
FRONTEND_URL=http://localhost:3000
```

`VAULT_MASTER_KEY` must be 32 random bytes in base64. Generate one:

```bash
python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"
```

Keep `DEBUG=True` for local work. With it off the app turns on secure-only cookies and they won't stick over plain http.

Set up the tables and load the sample data, then start the server:

```bash
python manage.py migrate
python manage.py seed_full_demo
python manage.py runserver 8000
```

### 4. Frontend

In a second terminal:

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
BACKEND_URL=http://localhost:8000
```

Then either `npm run dev` (port 3000) or, for a production style run:

```bash
npm run build
npm start
```

`BACKEND_URL` is baked in at build time, so set it before `npm run build`. If you change it later, rebuild.

Open http://localhost:3000.

### 5. Log in

The seed creates these users. The password for all of them is whatever you put in `SEED_PASSWORD`.

| Username | Role |
|---|---|
| `owner` | Owner |
| `staff1` | Staff |
| `instructor1` | Instructor |
| `learner1` | Learner |
| `parent1` | Parent |

With `DEMO_MODE=True` the login page also shows a **Try it as…** box: one click logs you in as any of these, no password needed.

Opening the site from another device on the same Wi-Fi (`http://<laptop-ip>:3000`) works too in demo/dev mode. Logins and buttons from `localhost` and private network addresses are trusted, so changing Wi-Fi doesn't break anything.

## Email reminders (optional)

By default `EMAIL_BACKEND` prints emails in the backend terminal instead of sending them. That is enough to try the confirmation link and reminders.

To send real email through Gmail, create a Google **app password** (never use the account password) and set:

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=school@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=FirstGear <school@gmail.com>
FRONTEND_URL=https://your-site.example
```

A person gets reminders only after adding an email under Profile and opening the confirmation link we send. People who sign in with Google are confirmed already.

## Google sign-in (optional)

1. In Google Cloud Console, create an OAuth client ID of type **Web application**.
2. Add your site's address (for example `http://localhost:3000`) under **Authorised JavaScript origins**.
3. Put the client ID in `backend/.env` and restart the backend:

```env
GOOGLE_CLIENT_ID=1234567890-abc.apps.googleusercontent.com
```

The login page then shows Google's own button. The backend checks the Google token (right app, verified email) before logging anyone in. New Google users become learners. Staff and instructors still use username and password.

## Languages and the first-visit guide

Learners can switch the home page, login, sign up, their home screen, lessons and fees between English, हिन्दी and മലയാളം (the switch is top right, or at the bottom of the menu). The choice is remembered on the device. Translations live in `frontend/src/lib/i18n.tsx`. English text is the key, so a missing translation just shows English.

New visitors get a short guide that points at each part of the screen ("this is for that"). It shows once per role. **Show me around** in the menu plays it again.

## Demo mode

`DEMO_MODE=True` turns on:

- one-click login as any role
- a test checkout (UPI / card / net banking) that sends a correctly signed Razorpay event to the real webhook, so the signature check and invoice update are the real code

Turn it off for anything that isn't a demo. With it off, those endpoints return 404.

## Tests

```bash
cd backend
python manage.py test
```

325 tests: role permissions, booking rules, credit arithmetic, GST, email confirmation links, lockout, vault encryption round trip, slot clashes, recovery planning, demo endpoints. For the frontend, `npm run lint` and `npm run build` type-check everything.

## Security, short version

- Argon2 password hashing, lockout after 5 failed logins in 15 minutes
- Email confirmation and password reset links are signed, expire (3 days and 1 hour), and the reset link works once
- HttpOnly session cookies, CSRF tokens, per-IP rate limits
- Role checks on every endpoint plus per-object checks (a learner only sees their own data)
- Audit log of sensitive actions
- Razorpay webhooks verified by HMAC signature, cron endpoints need a secret
- Uploads checked by real file content, 5 MB limit

Secrets live only in `.env` files, never in the repo.

## Project layout

```
backend/
  config/            settings and url routing
  apps/              one Django app per area:
    accounts crm courses learners lessons billing fleet recovery
    licensing practice vault tracking notifications reminders
    reports insights privacy core
frontend/
  src/app/           pages ((app) = logged in, (public) = open pages)
  src/components/    UI pieces
  src/lib/           api client, auth, demo tour data
  src/config/nav.ts  which menu each role sees
```

Most backend apps keep the HTTP code in `views.py` and the real rules in a service file (`booking.py`, `services.py`, `trials.py` and so on). If you want to understand a feature, read the service file first.

## What's rough

We had 24 hours, so be kind.

- The Razorpay checkout in demo mode is simulated. A production setup would use the real Razorpay checkout in its place.
- The GST number on receipts is a placeholder.
- Pickup ETA is straight-line distance at a fixed speed, not real road routing.
- The vault master key is read from an environment variable. For real use it should come from a proper key service.

## Abstract

FirstGear is a busy driving school in Pune that trains about 120 new learners a month across 12 cars, 6 scooters and 10 instructors. Like most small and mid-sized driving schools in India, it currently manages enrolment, scheduling, licensing paperwork, vehicle upkeep and revenue through fragmented tools such as WhatsApp messages, whiteboards and paper folders. This fragmentation causes forgotten enquiries, double-booked vehicles, missed licence deadlines, untraceable traffic violations and opaque financial reporting, eroding both efficiency and learner trust. This project presents the FirstGear platform, a unified system that digitises the complete learner journey from first enquiry to licence issuance. It consolidates multi-channel enquiries into a single inbox, enforces conflict-free scheduling of instructors and vehicles, and tracks each learner's skill progression through structured lesson feedback. A role-based interface serves learners, parents, instructors, office staff, mechanics and the owner. In addition to conventional password login, the platform offers Google sign-in as a frictionless alternative for learners and parents, and sends reminders to each person's confirmed email address. Sensitive identity documents are protected in an encrypted vault, ensuring compliance with the Digital Personal Data Protection Act, 2023. Automated reminders for licence expiries and servicing, real-time pickup tracking, photographic breakdown reporting and a consolidated analytics dashboard covering revenue, utilisation, first-attempt pass rates and enquiry-to-enrolment conversion together enable the school to improve service quality, protect learner data and sustain profitability.
