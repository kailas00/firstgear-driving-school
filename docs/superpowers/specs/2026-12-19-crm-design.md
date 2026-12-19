# FirstGear CRM (Phase 1) — Design

Date: 2026-12-19
Status: draft for approval

## 1. Intent and why

FirstGear (driving school, Pune, ~120 new learners/month) loses people at first contact: enquiries arrive by phone, missed call, WhatsApp, walk-in and Google, live in staff phones, and get forgotten. The problem statement asks that no enquiry is lost, that a trial learner can join without re-entering details, that any staff member can find a person and see their history, and that the owner can see "how many enquiries become learners".

Phase 1 builds a **CRM module**: every channel lands in one inbox, each real person is one record with a full timeline, every enquiry has a named staff owner and a guaranteed human reply, and trial lessons can be booked by staff or requested by the person themselves. It also gives the judges a traceable conversion funnel per channel and per staff member.

## 2. Goals

1. All channels (website form, WhatsApp, phone call, missed call, walk-in QR, Google listing, referral link) create or update an enquiry in one inbox, tagged with its source.
2. One **Contact** per real person, keyed by normalised phone number (E.164, +91 default). Repeat enquiries join the same timeline.
3. Every enquiry has one **assigned staff owner**; new enquiries are auto-assigned in turn to staff who are on duty; staff can claim unassigned or overdue ones.
4. **Every enquiry gets a human reply.** "Waiting for reply" queue; an enquiry not contacted within the response window (default 30 min, working hours 6 AM–8 PM) is flagged overdue for everyone.
5. **Timeline**: every call, WhatsApp message (in/out), visit, note, status change, assignment change and trial event is recorded with who and when.
6. **Follow-up tasks** with due time and assignee ("call back Tue 6 PM"); overdue tasks are visible.
7. **Trial booking, two ways**:
   - staff book it during a call/chat;
   - the person requests it themselves from the public form/WhatsApp link by choosing from **trial time windows** the owner configures per day. A self-request is "Trial requested" until staff confirm it by assigning instructor + vehicle and contacting the person.
8. **People types**: tags (first-timer/nervous, wants female instructor, early-morning, weekend-only, licence holder → Refresher, needs pickup); "for myself" vs "for my child" with parent as contact/payer and child as future learner (name + date of birth). Under-age children get an automatic follow-up dated when they become eligible (18 for car, 16 for gearless scooter ≤ 50 cc).
9. **Pipeline**: New → Contacted → Trial requested → Trial booked → Trial done → Enrolled | Lost (reason required: price, timing, distance, chose another school, not eligible, no response, other).
10. **Convert to learner**: one action creates the Learner (and User) from data already collected; parent enquiries also create the parent user and ParentLink. No re-typing.
11. **Roles** (two office levels): Owner and Staff; Instructors see only their own trial learners; learners/parents never log in during this stage.
12. **Owner reports**: enquiries by source, conversion rate per source and per staff member, average first-response time, lost reasons.
13. **Consent**: the public form requires consent; consent time and text version are stored on the Contact.

## 3. Non-goals (Phase 1)

- Real slot-level scheduling with instructor/vehicle conflict checks (Phase 3). Phase 1 trial windows are capacity-based only; confirming a trial creates a `Lesson` of kind TRIAL, and the Phase 3 exclusion constraints will later guard it.
- Automatic missed-call capture via a telephony provider (staff log missed calls with Quick add).
- A WhatsApp chatbot beyond a fixed 3-question intake (name, course, area); free conversation is handled by staff.
- Document collection, payments, enrollment signing (Phase 2+).
- Learner/parent login.
- Production WhatsApp Cloud API (OpenWA for the demo behind the existing `MessageSender` interface).

## 4. Anti-goals (failure even if it "works")

- The same person appears as two contacts because of phone formatting.
- Two staff call the same person, or nobody does.
- A public endpoint that leaks other people's data, accepts unlimited spam, or lets anyone list enquiries.
- An instructor or staff member can see more than their role allows.
- A self-booked trial is presented to the learner as guaranteed before staff confirm it.
- Personal data collected without recorded consent.

## 5. Constraints

- Existing stack: Django 6.1 + DRF, PostgreSQL 18 (local; Neon for deploy), Next.js frontend, session-cookie auth via Next.js rewrites, API routes without trailing slashes, UUID primary keys, money in paise, `django.utils.timezone`.
- Existing permission helpers in `apps/core/permissions.py` (`HasRole`, `ReadRolesWriteRoles`).
- `/api/enquiries` and its current response fields are used by the frontend (`frontend/src/app/(app)/enquiries/page.tsx`); keep the route and keep existing fields (may add fields).
- Seed commands `seed_base` / `seed_demo` must keep working and stay idempotent.
- Must deploy statelessly (Vercel): no background workers; time-based checks (overdue, under-age follow-ups) are computed at read time or by protected cron endpoints.
- Phone parsing via `phonenumbers` (installed). Rate limiting via `django-ratelimit` (installed).
- Only demo data exists, so moving models may drop and recreate tables.

## 6. Approaches considered

- **A. Grow the `learners` app** with the CRM tables. Fastest, but mixes "winning new people" with "managing enrolled learners"; harder to explain and to split work.
- **B. Separate `crm` app (chosen).** Owns everything before enrolment; `learners` keeps enrolled learners; "convert to learner" is the single bridge. Clear for judges, role rules in one place. Cost: moving `Enquiry` out of `learners` (acceptable: demo data only).
- **C. Odoo's built-in CRM.** Dropped: the team has built on Django; it would mean two systems and two logins.

Chosen by the user: **B**.

## 7. Decided design

### 7.1 Data (new app `apps/crm`)

- **Contact**: `phone` (E.164, unique), `name`, `email` (optional), `consent_at`, `consent_version`, `preferred_language` (EN/HI/MR), `notes`. One per real person.
- **Enquiry** (moved from `learners`): `contact` FK; `for_whom` SELF/CHILD; `learner_name`, `learner_date_of_birth` (for CHILD; for SELF use contact name and optional DOB); `source` CALL / MISSED_CALL / WALK_IN / WHATSAPP / WEBSITE / GOOGLE / REFERRAL; `source_detail` (e.g. referral code, campaign tag); `course_interest` FK Course; `has_learner_licence`; `preferred_time`; `pickup_address`; `tags` (set from the fixed tag list); `status` (pipeline in §2.9); `lost_reason` + `lost_note`; `assigned_to` FK User (staff/owner); `first_contacted_at`; `converted_learner` FK Learner; existing fields kept. Legacy `name`/`phone` fields remain readable through the API (sourced from the contact) so the current frontend keeps working.
- **Activity**: `enquiry` FK, `kind` (CALL_OUT, CALL_IN, MISSED_CALL, WHATSAPP_IN, WHATSAPP_OUT, VISIT, NOTE, STATUS_CHANGE, ASSIGNMENT, TRIAL_EVENT), `summary`, `actor` (null for system/public), `created_at`. Append-only.
- **FollowUp**: `enquiry` FK, `due_at`, `assigned_to`, `note`, `done_at`, `created_by`.
- **TrialWindow**: owner-configured: `weekday` or specific `date`, `start_time`, `vehicle_type` (CAR/SCOOTER), `capacity`, `is_active`.
- **TrialRequest**: `enquiry` FK, `window` FK, `date`, `status` REQUESTED / CONFIRMED / DECLINED / CANCELLED, `confirmed_lesson` FK `lessons.Lesson` (null), `confirmed_by`. Requests count against window capacity.
- **StaffDuty**: per staff user `on_duty` flag (toggled by staff/owner) used for round-robin assignment.

### 7.2 Behaviour rules

- **Phone normalisation**: parse with region IN, store E.164; reject numbers that don't parse as valid. All lookups use the normalised form.
- **Intake (any channel)**: find-or-create Contact by phone; if the contact has an **open** enquiry (not ENROLLED/LOST), add an Activity to it instead of creating a new enquiry; else create a new enquiry. Log an Activity for the arrival.
- **Assignment**: on creation, assign to the on-duty staff member with the oldest last-assignment time (round-robin); if nobody is on duty, leave unassigned. Staff can claim unassigned enquiries, and any staff can take over an overdue one; every change logs an ASSIGNMENT activity.
- **Overdue**: an enquiry with status NEW whose created time is more than the response window ago (counting only working hours) is overdue. Computed at read time.
- **First contact**: logging the first CALL_OUT / WHATSAPP_OUT / VISIT sets `first_contacted_at` and moves NEW → CONTACTED.
- **Status transitions**: only forward along the pipeline, except any open status → LOST (reason required) and LOST → CONTACTED (re-opened). ENROLLED only via "convert to learner".
- **Trial request (public)**: validates capacity for that window/date; creates TrialRequest (REQUESTED) and moves the enquiry to TRIAL_REQUESTED; the reply message says it is a request that staff will confirm.
- **Trial confirm (staff)**: choose instructor + vehicle → creates `Lesson(kind=TRIAL)` at the window time with the course's lesson length, marks request CONFIRMED, enquiry → TRIAL_BOOKED, sends confirmation via `MessageSender`.
- **Trial done (instructor or staff)**: verdict (READY_TO_ENROL / NEEDS_MORE_TIME / NOT_INTERESTED) + note → enquiry TRIAL_DONE, Activity logged.
- **Convert to learner**: creates User (role LEARNER, unusable password until they set one), Learner, and for CHILD also the parent User (role PARENT) + ParentLink; copies pickup address, preferences (female-instructor tag), DOB; enquiry → ENROLLED. Enrollment/course creation is Phase 2.
- **Under-age**: when a CHILD enquiry has a DOB making them under the course's legal age, create a FollowUp due on the eligibility date (and mark tag `AGE_PENDING`).

### 7.3 Access rules

| Action | Owner | Staff | Instructor | Public |
|---|---|---|---|---|
| See inbox, contacts, timelines | all | all | no | no |
| Create/edit enquiry, log activity, follow-ups | yes | yes | no | no |
| Claim / take over overdue | yes | yes | no | no |
| Reassign any enquiry | yes | no | no | no |
| Book / confirm trial | yes | yes | no | request only |
| See own trial learners, mark trial done | yes | yes | own trials only | no |
| Learner phone for instructors | — | — | only on the lesson's day | — |
| Convert to learner | yes | yes | no | no |
| Configure trial windows | yes | no | no | no |
| Reports, export, delete | yes | no | no | no |

The backend enforces all rules; frontend checks are only for display.

### 7.4 API surface (all under `/api/crm/...` unless noted; no trailing slashes)

- `/api/enquiries` kept (compatible fields + new ones).
- Staff: contacts list/detail/search; enquiry actions (log activity, claim, reassign [owner], set status, mark lost, convert); follow-ups; trial requests list/confirm/decline; trial windows (owner); staff duty toggle; reports (owner).
- Instructor: my trial lessons; mark trial done.
- Public (no login, rate-limited, honeypot field, server validation, generic responses that never reveal whether a phone already exists): submit enquiry (with optional trial request); list available trial windows for the next 7 days (times + remaining-capacity yes/no only).
- WhatsApp inbound webhook: accepts messages only with a shared secret header; runs the same intake rule with source WHATSAPP.

### 7.5 Screens (frontend)

- Staff **Inbox**: tabs Waiting for reply / My enquiries / All / Trial requests / Follow-ups due; overdue in red; Quick add (name, phone, course, source) in ≤ 10 seconds.
- **Enquiry detail**: contact info, tags, pipeline status, timeline, follow-ups, trial panel, convert button.
- Public **enquiry + trial request** page (mobile-first; reached from website, WhatsApp link, reception QR, Google listing via `?src=`).
- Instructor **My trials**.
- Owner **CRM report** and **Trial windows** settings.

### 7.5.1 Visual direction (from the user's reference image)

Applies to the whole frontend; strongest on public pages, calmer on staff screens.
- **Colours:** warm off-white canvas (~`#F6F4EE`), near-black text and primary buttons (~`#111111`), one bright **lime/chartreuse accent** (~`#D6F24C`) used sparingly for highlights and key words, deep **olive** (~`#3F5A0E`) as a secondary brand colour. Dark feature bands (`#111`) with the lime accent.
- **Type:** large, tight, two-line sans-serif headlines; small uppercase letter-spaced "eyebrow" labels above section titles; muted grey supporting text.
- **Shapes:** big rounded cards (~24 px radius), fully rounded pill buttons; primary = black pill with a small white circular arrow icon; secondary = outlined pill.
- **Layout:** generous whitespace, image-led cards with a small avatar + label + round arrow button at the bottom, list rows with a circular thumbnail and a round arrow button.
- **Imagery for FirstGear:** AI-generated images are allowed and preferred for speed (user's call), alongside own photos or licensed stock; never the reference image's artwork. Rules: one consistent style across the set (soft studio light, off-white/olive backgrounds, lime accent touches); subjects are learners, dual-control cars, scooters, instructors, Pune streets, road signs; no real identifiable people, no real brand logos or number plates, no text baked into images; compressed WebP, stored in `frontend/public/images/`.
- **Staff screens** (inbox, timeline, tables) reuse the colours, type and radii, but stay data-dense: lime only for status highlights (e.g. "Waiting for reply"), no large imagery.

## 7.6 Decisions from the design review (builder's calls, marked as such)

1. **Trial lessons before a Learner exists** (call): `Lesson.learner` becomes nullable and `Lesson` gains a nullable `enquiry` FK, with a CheckConstraint that exactly one of `learner` / `enquiry` is set. Trials stay real `Lesson` rows so Phase 3 instructor/vehicle overlap constraints cover them. On convert, the trial lesson is re-pointed to the new Learner.
2. **Phones and child users** (call): `User.phone` becomes nullable (still unique when set). Convert: the Contact's phone goes to the learner (SELF) or to the parent (CHILD); a child's user gets a phone only if one was collected. If a User with that phone already exists (e.g. a parent enrolling a second child), it is reused and linked, never duplicated. Generated usernames from name + short suffix; unusable password.
3. **Moving Enquiry** (answered): a real move into `crm`, dropping and recreating demo tables; `seed_demo` and the `learners` tests are updated in the same phase. The frontend enquiries page may be updated in this phase; `/api/enquiries` keeps its existing response fields.
4. **Trial window capacity** (call): counted per window per date; REQUESTED and CONFIRMED hold a seat, DECLINED and CANCELLED release it. Booking horizon: next 7 days. A window is tied to a vehicle type only (no instructor). Requests are created inside a transaction that locks the window row, so two people can't take the last seat.
5. **Working hours** (call): Asia/Kolkata, 06:00–20:00, every day (driving schools work weekends); response window 30 minutes. Both are settings in `settings.py` (env-overridable), not a model. No holiday calendar in Phase 1.
6. **Public channels** (call): public form protected by honeypot + rate limits (5 submissions/hour per IP, 3/day per phone); no CAPTCHA. Webhook contract: `POST /api/crm/whatsapp/inbound` with header `X-Webhook-Secret` and JSON `{from, body, message_id}`; `message_id` is stored so a repeated delivery is ignored. Messages sent via `MessageSender`: an acknowledgement on submit ("we'll call you shortly"; trial requests say "requested, staff will confirm"), and a confirmation when staff confirm the trial.
7. **Staff duty** (call): staff toggle their own duty; the owner can toggle anyone's. Duty is stored with the date and counts only for that day (resets daily). If nobody is on duty, the enquiry stays unassigned until claimed or assigned by the owner.
8. **Roles** (answered): Mechanic has no CRM access. The instructor phone rule is enforced in this phase, on trial lessons (phone visible only on the trial's date).

## 8. Left to the builder

- Exact field lengths, indexes, admin layouts, serializer structure, URL names.
- How the "counts only working hours" overdue calculation is implemented.
- Whether tags are an ArrayField or a small join table (PostgreSQL ArrayField is acceptable).
- Seed data for the CRM (contacts, enquiries across all statuses and sources, activities, trial windows, a couple of trial requests) so the demo inbox looks real.
- Test coverage, with at minimum: phone dedup, intake reusing open enquiries, round-robin assignment, every access rule in §7.3, public endpoint rate limit/honeypot, capacity limit on trial requests, convert-to-learner for SELF and CHILD.
- WhatsApp OpenWA connector details beyond the webhook contract.
