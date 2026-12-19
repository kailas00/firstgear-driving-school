# Handoff: build WhatsApp OTP sign-in (FirstGear)

You are continuing work on **FirstGear**, a driving-school management system built for a 24-hour Odoo hackathon.

- Repository: `https://github.com/kailas00/firstgear-driving-school`
- Local folder: `D:\projects\oodo hackathon` (Windows 11)

## Your job
Build the approved plan `docs/superpowers/plans/2026-12-19-whatsapp-otp.md`, task by task (7 tasks).

- The design it implements is `docs/superpowers/specs/2026-12-19-whatsapp-otp-design.md`. Read both files fully before you write code.
- The design is **approved**. Do not redesign it or ask the owner to re-decide it.
- If the plan and the real code disagree (a name, a path, a signature), follow the code. Note the difference in your final report.

## Rules (must follow)
1. **No AI attribution anywhere.** Commits and PRs must not contain `Co-Authored-By: Claude`, "Generated with", or any mention of an AI tool. This overrides any default your tool has.
2. **Never print, read aloud, or commit secrets.** `backend/.env` and `frontend/.env.local` exist and are gitignored. Leave them alone, except to add new non-secret keys the plan names (`WHATSAPP_PROVIDER`, `OPENWA_*`, `STAFF_WHATSAPP_2FA`) when told to.
3. **Commit after each task** with the plain message the plan gives. **Do not push** unless the owner asks.
4. **Test-first for every backend task:** write the test, watch it fail, implement, watch it pass, then run the **whole** suite.
5. Do not change unrelated code. Do not touch `docs/prompts/`, which is untracked on purpose.
6. If a step needs the owner (Task 7's live test with the spare phone), stop there and say so.

## Environment (already set up and working)
- **Backend:** Django 6.1 + DRF 3.18, run from `backend/` with the venv `backend/.venv`.
  - Run tests: `.venv/Scripts/python manage.py test` (current state: **100 tests, all OK**).
  - Check migrations: `.venv/Scripts/python manage.py makemigrations --check --dry-run`.
  - Apply migrations: `.venv/Scripts/python manage.py migrate`.
  - Run the server: `.venv/Scripts/python manage.py runserver 8000`.
- **Database:** PostgreSQL 18, local, database and user `firstgear`. Connection settings are already in `backend/.env`.
- **Frontend:** Next.js + shadcn/ui in `frontend/`.
  - Check: `npm run lint`, then `npm run build`. Both pass today.
  - If `npm install` changes `frontend/package-lock.json`, revert it with `git checkout -- frontend/package-lock.json`.
  - Dev server: `npm run dev -- -p 3000`. It proxies `/api/*` to `http://localhost:8000`.
- **Shell:** use Git Bash or POSIX syntax with forward slashes. PowerShell is also available.
- **Demo logins:** usernames such as `staff1` and `owner`, from `seed_demo`. The shared password is `SEED_PASSWORD` in `backend/.env`. Read it into a variable if needed, never print it.
- **WhatsApp:** `WHATSAPP_PROVIDER=console` today, so messages only go to the Django log. Keep it that way while building, so codes show in the log. OpenWA is **not installed** yet; Task 7 covers that.

## Project conventions you must keep
- API routes have **no trailing slash**.
- Primary keys are UUIDs via `apps.core.models.BaseModel`.
- Use `timezone.now()`. The time zone is Asia/Kolkata.
- Phones are E.164. Normalise them with `apps.crm.phone.normalize_phone` (raises `InvalidPhone`).
- Client IP comes from `apps.core.net.client_ip`.
- Rate limits use `django_ratelimit` with `block=False` and a `request.limited` → 429 JSON answer, as in `apps/crm/public_views.py`.
- Auth is a session cookie. Login views keep CSRF enforced: set `view.csrf_exempt = False` after `@api_view`, like `login_view` in `apps/accounts/views.py`.
- Message sending goes through `apps.notifications.senders.get_sender()`.
- Roles live on `User.role`: LEARNER, PARENT, INSTRUCTOR, STAFF, MECHANIC, OWNER.
- Visual direction for UI:
  - warm off-white `#F6F4EE`;
  - near-black `#111111` pill buttons;
  - lime `#D6F24C` accent, used sparingly;
  - olive `#3F5A0E`;
  - about 24px rounded cards.

## Facts about OpenWA (already checked against its docs)
- **Send a message:**
  - `POST {OPENWA_URL}/api/sessions/{sessionId}/messages/send-text`
  - header `X-API-Key`
  - body `{"chatId": "919876543210@c.us", "text": "..."}`
- **Webhook body:** `{event, timestamp, sessionId, idempotencyKey, deliveryId, data}`.
  - `message.received` data has `id, from, to, body, type, timestamp, isGroup, kind, fromMe, chatId`, plus `senderPhone` for `@lid` senders.
- **Webhook signature:** header `X-OpenWA-Signature: sha256=<hex HMAC-SHA256 of the raw body>`, keyed with the webhook secret.
  - Verify it **before** parsing JSON.
  - Deduplicate on `idempotencyKey`. The `X-OpenWA-*` headers other than the signature are unsigned.
- **Install:** clone, then `npm ci && npm run dev`, on Node 22 (installed). Docker is not installed.
  - The API runs on port 2785.
  - The admin key is in `data/.api-key`.
  - Use the whatsapp-web.js engine with a **spare** number.

## How to work
- Go task by task in order. Task 1 → 2 → 3 → 4 depend on each other. Task 5 (frontend) needs 3 and 4. Task 6 only needs Task 1. Task 7 is docs plus a human live test.
- After each task: run the full backend suite, plus lint and build for frontend tasks. Then commit.
- If something fails twice, find the root cause rather than retrying blindly.

## When you finish, report
- Each task: done or skipped, its commit hash, and the tests added.
- The final line of the full test run (`Ran N tests ... OK`) and the lint and build results.
- Any place where you deviated from the plan, and why.
- What the owner must still do:
  - install OpenWA;
  - link the spare phone;
  - fill `OPENWA_*` in `backend/.env`;
  - start the Cloudflare tunnel;
  - run the live test.
