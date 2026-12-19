# WhatsApp OTP Sign-in Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Send real WhatsApp messages through a self-hosted OpenWA gateway, and use them for code-only sign-in, a staff second step, and incoming CRM messages.

**Architecture:**
- A new `OpenWASender` sits behind the existing `get_sender()`.
- Codes live in an `OtpChallenge` model, with a small service module `apps/accounts/otp.py` and three new auth endpoints.
- The Next.js login page gets a WhatsApp tab and a code step.
- A signed OpenWA webhook feeds the existing CRM `intake()`.

**Tech Stack:**
- Django 6.1 + DRF 3.18, PostgreSQL.
- `requests` 2.34.2 (already installed via razorpay; pin it).
- django-ratelimit 4.1 with DatabaseCache.
- Next.js + shadcn/ui.

**Spec:** `docs/superpowers/specs/2026-12-19-whatsapp-otp-design.md`

## Global Constraints

- **Running things:**
  - Run backend commands from `backend/` as `.venv/Scripts/python manage.py ...` (Windows, Git Bash).
  - Never print or commit `backend/.env`.
  - API routes have no trailing slash.
- **Commits:** plain messages. **No `Co-Authored-By` or any AI attribution.** Do not push.
- **OpenWA send call:**
  - `POST {OPENWA_URL}/api/sessions/{OPENWA_SESSION_ID}/messages/send-text` with header `X-API-Key: {OPENWA_API_KEY}`.
  - Body: `{"chatId": "<E.164 digits without +>@c.us", "text": ...}`.
  - Timeout 10 s.
- **Codes:**
  - 6 digits from `secrets.randbelow`.
  - Only stored as HMAC-SHA256(key = `SECRET_KEY` + challenge id, msg = code), hex.
  - 5-minute lifetime, 5 wrong attempts, single use, constant-time compare.
  - A new code cancels the user's earlier open codes for the same purpose.
- **Code-only sign-in roles:** LEARNER, PARENT, INSTRUCTOR, MECHANIC. STAFF and OWNER never sign in with a code alone.
- **Copy (exact):**
  - Request answer: `"If this number is registered, we've sent a code."`
  - Verify failure: `"Invalid or expired code."`
  - Sender down: `"WhatsApp is unavailable right now. Please sign in with your password."`
  - Staff without phone: `"Ask the owner to add your phone number."`
  - Message: `"Your FirstGear code is {code}. It expires in 5 minutes. Never share it."`
- **Rate limits:**
  - Request: 3 per phone per 15 min, 10 per IP per hour.
  - Verify: 10 per IP per hour.
  - The IP comes from `apps.core.net.client_ip`.
  - Over the limit: the same JSON shape with status 429.
- **Staff 2FA:**
  - `STAFF_WHATSAPP_2FA` (bool, default False) applies to STAFF and OWNER.
  - The pending state lives in the session for 5 minutes.
  - Phone hint format: `+91 ••••••3210` (country code, six bullets, last 4 digits).
- **Phones:** always normalise with `apps.crm.phone.normalize_phone` (raises `InvalidPhone`).

## Review Focus

1. **Phone typed differently from how it's stored** (`98765 43210`, `+91 98765-43210`, `09876543210`): it must still find the `+919876543210` user. Test in Task 3.
2. **Deactivated user** (`is_active=False`): gets no code and cannot verify. The answer is the same as for an unknown number. Test in Task 3.
3. **OpenWA down while someone asks for a code:** 503 with the sender-down copy, and password login still works right after. Test in Task 3.
4. **Code from before a resend:** it must be refused once a new code is issued. Test in Task 2.
5. **Staff pending sign-in older than 5 minutes, or a code sent to the wrong role:** refused. Test in Task 4.

---

### Task 1: OpenWA sender

**Files:**
- Modify: `backend/apps/notifications/senders.py`, `backend/config/settings.py`, `.env.example`, `backend/requirements.txt` (add `requests==2.34.2`)
- Modify: `backend/apps/crm/trials.py:255`, `backend/apps/crm/public_views.py:219`. Wrap the on_commit lambdas so a `SendError` is logged, not raised.
- Test: `backend/apps/notifications/tests.py`

**Interfaces:**
- Produces:
  - `class SendError(Exception)`
  - `class OpenWASender(MessageSender)` with `send(to: str, body: str) -> None`, which raises `SendError` on a network error or a non-2xx answer.
  - `get_sender()` returns it when `WHATSAPP_PROVIDER == "openwa"`.
  - `def send_quietly(to: str, body: str) -> bool`: logs a `SendError` and returns False.
- Settings: `OPENWA_URL` (default `http://localhost:2785`), `OPENWA_API_KEY` (default ""), `OPENWA_SESSION_ID` (default ""), `OPENWA_WEBHOOK_SECRET` (default ""), `STAFF_WHATSAPP_2FA` (bool, default False). Add the same keys to `.env.example` with empty or placeholder values.

- [ ] **Step 1: Write failing tests** (patch `apps.notifications.senders.requests.post`, use `override_settings(WHATSAPP_PROVIDER="openwa", OPENWA_URL="http://wa.test", OPENWA_API_KEY="k", OPENWA_SESSION_ID="s1")`):
  - `test_openwa_posts_text`: the call URL is `"http://wa.test/api/sessions/s1/messages/send-text"`, `headers["X-API-Key"] == "k"`, `json == {"chatId": "919876543210@c.us", "text": "hi"}`, `timeout == 10`.
  - `test_openwa_non_2xx_raises`: response `status_code=500` makes `SendError` raise.
  - `test_openwa_network_error_raises`: `requests.ConnectionError` makes `SendError` raise.
  - `test_send_quietly_swallows`: returns False and does not raise when `send` raises `SendError`.
  - `test_console_still_default`: `isinstance(get_sender(), ConsoleSender)`.
- [ ] **Step 2: Run** `.venv/Scripts/python manage.py test apps.notifications`. Expected: FAIL (import errors).
- [ ] **Step 3: Implement** the sender, `send_quietly` and the settings. Switch the two CRM `on_commit` lambdas to `send_quietly`.
- [ ] **Step 4: Run** `.venv/Scripts/python manage.py test`. Expected: all OK.
- [ ] **Step 5: Commit** `git commit -m "Add OpenWA WhatsApp sender"`

### Task 2: One-time code model and service

**Files:**
- Modify: `backend/apps/accounts/models.py`, `backend/apps/accounts/admin.py` (read-only admin, never shows the hash)
- Create: `backend/apps/accounts/otp.py`, plus a migration via `makemigrations accounts`
- Test: `backend/apps/accounts/tests/test_otp.py`. First move the existing `tests.py` to `tests/test_accounts.py` and add an empty `tests/__init__.py`; run the suite to confirm the count is unchanged.

**Interfaces:**
- Produces:
  - `OtpChallenge(BaseModel)` with fields `user` (FK User, CASCADE), `purpose` (TextChoices `LOGIN`, `STAFF_2FA`), `code_hash` (CharField 64), `expires_at`, `attempts` (PositiveSmallInteger, default 0), `used_at` (null).
  - `otp.issue_code(user, purpose) -> None`: cancels open challenges for the same user and purpose by setting `used_at=now`, creates a new one, and sends the copy through `get_sender().send(user.phone, ...)`. It lets `SendError` propagate.
  - `otp.verify_code(user, purpose, code: str) -> bool`: checks the newest open challenge. On a wrong code it increments attempts. On success it sets `used_at`.
  - `otp.phone_hint(phone: str) -> str`.
  - `otp.OTP_TTL = timedelta(minutes=5)`, `otp.MAX_ATTEMPTS = 5`.

- [ ] **Step 1: Write failing tests.** Patch `apps.accounts.otp.get_sender`; capture the code from the sent text with `re.search(r"\b(\d{6})\b", body)`.
  - `test_issue_sends_six_digit_code_and_stores_only_hash`: `code not in challenge.code_hash` and `len(challenge.code_hash) == 64`.
  - `test_verify_correct_code_once`: first call True, second call with the same code False.
  - `test_wrong_code_counts_attempts_and_locks_after_five`: 5 wrong codes, then the right code gives False.
  - `test_expired_code_refused`: move `expires_at` into the past, right code gives False.
  - `test_resend_invalidates_old_code` (Review Focus 4): issue, capture the old code, issue again, old code gives False, new code gives True.
  - `test_purposes_do_not_mix`: a LOGIN code is refused for STAFF_2FA.
  - `test_phone_hint`: `phone_hint("+919876543210") == "+91 ••••••3210"`.
- [ ] **Step 2: Run** `.venv/Scripts/python manage.py test apps.accounts`. Expected: FAIL.
- [ ] **Step 3: Implement** the model, migration, service and admin. Use `hmac.new(...).hexdigest()` and `hmac.compare_digest`. Wrap verify in `transaction.atomic()` with `select_for_update()` on the challenge.
- [ ] **Step 4: Run** `.venv/Scripts/python manage.py makemigrations --check` (no changes) and `.venv/Scripts/python manage.py test`. Expected: all OK.
- [ ] **Step 5: Commit** `git commit -m "Add one-time code model and service"`

### Task 3: Sign in with a WhatsApp code

**Files:**
- Modify: `backend/apps/accounts/views.py`, `backend/apps/accounts/urls.py`, `backend/apps/accounts/serializers.py`
- Test: `backend/apps/accounts/tests/test_otp_login.py`

**Interfaces:**
- Consumes: `otp.issue_code`, `otp.verify_code` (Task 2), `SendError` (Task 1), `normalize_phone`, `client_ip`.
- Produces:
  - `POST /api/auth/otp/request {phone}`: 200 with the request copy, 429 when rate-limited, 503 with the sender-down copy on `SendError`.
  - `POST /api/auth/otp/verify {phone, code}`: 200 with the `UserMeSerializer` body and the session logged in, or 400 with the verify-failure copy.
  - Both keep CSRF enforced (`view.csrf_exempt = False`, as `login_view` does).
  - Log in with `login(request, user, backend="django.contrib.auth.backends.ModelBackend")`.
  - An invalid phone gets the same 200 (request) or 400 (verify), never a different message.
  - Phone rate key: callable returning `normalize_phone(phone)`, falling back to the raw value. Rate `3/15m`. IP rate `10/h`. Use `block=False` and `request.limited` → 429, like `apps/crm/public_views.py`.

- [ ] **Step 1: Write failing tests** (APIClient with `enforce_csrf_checks=False`; `cache.clear()` in setUp; patch `apps.accounts.otp.get_sender`):
  - `test_learner_gets_code_and_signs_in`: after verify, `GET /api/auth/me` is 200 with the learner's username.
  - `test_unknown_number_same_answer_and_nothing_sent`: status and JSON match the known-number case, and `send` is not called.
  - `test_staff_and_owner_get_no_code`: same 200, `send` not called.
  - `test_phone_formats_match` (Review Focus 1): user `+919876543210`; requests with `"98765 43210"`, `"+91 98765-43210"`, `"09876543210"` all send a code.
  - `test_inactive_user_gets_nothing` (Review Focus 2): same 200, nothing sent, and verify with any code is 400.
  - `test_sender_down_returns_503_and_password_still_works` (Review Focus 3): `send` raises `SendError`, the response is 503 with the copy, then `POST /api/auth/login` with the password is 200.
  - `test_fourth_request_in_15_minutes_is_429`.
  - `test_wrong_code_400_with_copy`.
- [ ] **Step 2: Run** `.venv/Scripts/python manage.py test apps.accounts`. Expected: FAIL (404s).
- [ ] **Step 3: Implement** the views, serializers (`OtpRequestSerializer{phone}`, `OtpVerifySerializer{phone, code: 6 digits}`) and routes `auth/otp/request` and `auth/otp/verify`.
- [ ] **Step 4: Run** `.venv/Scripts/python manage.py test`. Expected: all OK.
- [ ] **Step 5: Commit** `git commit -m "Add WhatsApp code sign-in endpoints"`

### Task 4: Staff second step

**Files:**
- Modify: `backend/apps/accounts/views.py` (`login_view`), `backend/apps/accounts/urls.py`
- Test: `backend/apps/accounts/tests/test_staff_2fa.py`

**Interfaces:**
- Consumes: Task 2 service.
- Produces:
  - With `STAFF_WHATSAPP_2FA=True` and a STAFF or OWNER user, a correct password **does not** log in.
  - Instead it sets `request.session["pending_2fa"] = {"user_id": str, "at": iso}`, calls `issue_code(user, STAFF_2FA)`, and returns 200 `{"otp_required": true, "phone_hint": ...}`.
  - No phone: 400 with the staff-without-phone copy. Sender down: 503 with the sender-down copy.
  - `POST /api/auth/otp/verify-2fa {code}`: needs a pending entry younger than `OTP_TTL`. On success it clears the entry, logs in and returns the `UserMeSerializer` body. Otherwise 400 with the verify-failure copy. IP rate `10/h`.

- [ ] **Step 1: Write failing tests** (`override_settings(STAFF_WHATSAPP_2FA=True)` unless stated):
  - `test_staff_password_then_code_signs_in`: login gives `otp_required` and `/api/auth/me` is 403. After verify-2fa, `/api/auth/me` is 200.
  - `test_switch_off_keeps_plain_password_login`: `STAFF_WHATSAPP_2FA=False` means login logs straight in.
  - `test_learner_unaffected_by_switch`: learner password login logs straight in.
  - `test_staff_without_phone_refused`: 400 with the copy, not logged in.
  - `test_verify_2fa_without_pending_400`.
  - `test_pending_older_than_five_minutes_refused` (Review Focus 5): patch `django.utils.timezone.now` forward 6 minutes and the right code gives 400.
  - `test_login_code_not_accepted_for_2fa` (Review Focus 5): a LOGIN-purpose code gives 400.
- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `.venv/Scripts/python manage.py test`. Expected: all OK.
- [ ] **Step 5: Commit** `git commit -m "Add WhatsApp second step for staff sign-in"`

### Task 5: Login page

**Files:**
- Modify: `frontend/src/app/login/page.tsx`
- Create: `frontend/src/components/auth/whatsapp-login.tsx`, `frontend/src/components/auth/code-input.tsx`

**Interfaces:**
- Consumes: Task 3 and Task 4 endpoints through `apiFetch` from `@/lib/api`. Call `GET /api/auth/csrf` before posting, as the current page does.
- Produces: no new exports beyond the components.

**Behaviour:**
- **Layout:** shadcn `Tabs` "Password" | "WhatsApp", styled to the existing visual direction (off-white, black pill buttons, lime accent used sparingly).
- **WhatsApp tab:** a phone field (`inputMode="tel"`, placeholder `98765 43210`) and a "Send code" button. After 200, show the request copy and a 6-digit `CodeInput` (`inputMode="numeric"`, `autoComplete="one-time-code"`). "Resend in 30s" is disabled with a countdown. On success, redirect as the password flow does.
- **Errors:** show the server `detail` text. A 429 shows "Too many tries. Please wait a few minutes."
- **Password tab:** if the login answer has `otp_required`, swap to the `CodeInput` with "We sent a code to {phone_hint} on WhatsApp", then post to `/api/auth/otp/verify-2fa`.

- [ ] **Step 1:** Implement.
- [ ] **Step 2:** Run `npm run lint` and `npm run build` in `frontend/`. Expected: no lint output, build succeeds. Then run `git checkout -- frontend/package-lock.json` if it changed.
- [ ] **Step 3: Manual check** with `WHATSAPP_PROVIDER=console`: the code appears in the Django log. Sign in as a seeded learner (needs a phone; use `seed_demo` data) through the WhatsApp tab. With `STAFF_WHATSAPP_2FA=True`, sign in as `staff1` and see the code step.
- [ ] **Step 4: Commit** `git commit -m "Add WhatsApp sign-in to the login page"`

### Task 6: OpenWA incoming messages into the CRM

**Files:**
- Modify: `backend/apps/crm/public_views.py` (new `OpenWAInboundView`), `backend/apps/crm/urls.py` (route `crm/webhooks/openwa`)
- Test: `backend/apps/crm/tests/test_openwa_webhook.py`

**Interfaces:**
- Consumes: `intake(...)`, the same as `WhatsAppInboundView` at `public_views.py:233`.
- OpenWA body: `{"event", "timestamp", "sessionId", "idempotencyKey", "deliveryId", "data": {...}}`. Header `X-OpenWA-Signature: sha256=<hex HMAC-SHA256 of the raw body with OPENWA_WEBHOOK_SECRET>`.
- Produces:
  - Verify against `request.body` **before** parsing. Missing, wrong or malformed signature, or an empty secret setting: 401.
  - Act only when `event == "message.received"` and `data.fromMe` is false and `data.isGroup` is false and `data.kind == "individual"`. Anything else: 200 `{"detail": "Ignored."}`.
  - Phone: `data.from` minus the `@c.us` suffix, prefixed with `+`. If `from` ends with `@lid`, use `data.senderPhone` instead, or ignore the message when it is absent.
  - Dedupe on `idempotencyKey` stored as `Activity.external_id`. Duplicate: 200.
  - Summary: `data.body[:500]` or "Inbound WhatsApp message".
  - CSRF-exempt (no auth classes), like the existing webhook.

- [ ] **Step 1: Write failing tests:**
  - `test_valid_signed_message_creates_enquiry`: source WHATSAPP, activity WHATSAPP_IN.
  - `test_bad_signature_401`.
  - `test_missing_signature_401`.
  - `test_group_and_own_messages_ignored`.
  - `test_duplicate_idempotency_key_ignored`: the second post gives 200 and a single activity.
  - `test_non_message_event_ignored`.
- [ ] **Step 2: Run** the tests. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `.venv/Scripts/python manage.py test`. Expected: all OK.
- [ ] **Step 5: Commit** `git commit -m "Accept OpenWA incoming messages into the CRM"`

### Task 7: Setup guide and live check

**Files:**
- Create: `docs/openwa-setup.md`

**Content, in order:**
1. Clone `https://github.com/rmyndharis/OpenWA` to `D:\projects\OpenWA`, run `npm ci`, then `npm run dev`. The API is on `http://localhost:2785`; the API key is in `data/.api-key`.
2. In the dashboard, create session `firstgear` with engine **whatsapp-web.js** (the lower ban risk). Start it and scan the QR code with the **spare** phone.
3. Turn on `SEND_PACING_ENABLED=true`.
4. Put `WHATSAPP_PROVIDER=openwa`, `OPENWA_URL`, `OPENWA_API_KEY` and `OPENWA_SESSION_ID` in `backend/.env`.
5. Register a webhook pointing at `{backend}/api/crm/webhooks/openwa`:
   - events `["message.received"]`;
   - a secret, which is the same as `OPENWA_WEBHOOK_SECRET`.
6. For the deployed demo, run `cloudflared tunnel --url http://localhost:2785` and set `OPENWA_URL` to the tunnel address.
7. Warm-up advice from OpenWA's guide: use a dedicated number, message saved contacts for a few days, and don't cold-blast.

- [ ] **Step 1:** Write the guide.
- [ ] **Step 2: Live check (human, with the spare phone linked):** request a code for a seeded learner whose phone is a team member's real WhatsApp, receive it and sign in. Then send "hi" to the spare number and see it in the CRM inbox.
- [ ] **Step 3: Commit** `git commit -m "Add OpenWA setup guide"`
