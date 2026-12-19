# WhatsApp OTP sign-in via OpenWA: short design

Status: for review, 2026-12-19. Hosting (laptop + Cloudflare tunnel) chosen by the team.

## Why
- Learners and parents mostly live on WhatsApp and forget passwords.
- Accounts made by the CRM's "Convert to learner" have no usable password, so today those people cannot sign in at all.
- The abstract also promises a second verification step for staff.
- One real WhatsApp sender also turns on the trial confirmations and the later reminders, which only go to the server log today.

## Goals
- A real WhatsApp sender through OpenWA, a self-hosted gateway using a spare number. It runs on the team laptop and is reached through a Cloudflare tunnel.
- A "Sign in with WhatsApp" option on the login page: phone number, then a 6-digit code.
- Staff and the owner type their password and then a WhatsApp code, when 2FA is switched on.
- Password login stays for everyone.

## Non-goals
- Meta's official Cloud API.
- Authenticator apps (TOTP).
- SMS fallback.
- Linking the WhatsApp number from inside FirstGear. The phone is linked once, by scanning a QR code in OpenWA's own dashboard.

## Anti-goals
- Never reveal whether a phone number is registered.
- Never store a code in readable form.
- Never lock people out when OpenWA is down: password login must keep working.

## Approaches
1. **OpenWA on the laptop, reached through a Cloudflare tunnel.** Chosen. It is free, the team controls it, and the tunnel is already the demo backup plan. The trade-off is that the laptop must stay on during the demo.
2. **OpenWA on a free cloud server** (for example Oracle's free tier). It would always be on, but setup takes about an hour and it is one more machine to look after. Rejected.
3. **Meta's official Cloud API.** No ban risk, but it needs business verification and approved message templates, which won't happen inside a hackathon. Rejected.

## Design
- **Sender** (`apps/notifications/senders.py`):
  - `OpenWASender` is selected by `WHATSAPP_PROVIDER=openwa`.
  - It sends `POST {OPENWA_URL}/api/sessions/{OPENWA_SESSION_ID}/messages/send-text` with the `X-API-Key: {OPENWA_API_KEY}` header and the body `{chatId: "<E.164 digits without +>@c.us", text}`.
  - Timeout is 10 seconds. A failure raises `SendError`.
  - Callers that are only informing someone (trial confirmations, reminders) log the failure and carry on.
  - The OTP request returns 503 with "WhatsApp is unavailable, sign in with your password".
- **One-time codes** (new model `OtpChallenge` in `accounts`):
  - Fields: user, purpose (LOGIN or STAFF_2FA), code hash, expires_at, attempts, used_at.
  - The code is 6 random digits from `secrets`.
  - Only an HMAC-SHA256 of the code is stored, keyed with SECRET_KEY plus the challenge id.
  - A code lasts 5 minutes and allows 5 wrong attempts.
  - Codes are compared in constant time and can be used once.
  - Issuing a new code cancels the user's earlier open codes.
- **Sign in with a code:**
  - `POST /api/auth/otp/request {phone}`:
    - The phone is normalised with the CRM's `normalize_phone`.
    - It always answers 200 with "If this number is registered, we've sent a code".
    - A code is sent only to an active user with that phone whose role may use code-only sign-in (LEARNER, PARENT, INSTRUCTOR, MECHANIC).
    - Rate limits: 3 per phone per 15 minutes, and 10 per IP per hour (IP from `client_ip`).
  - `POST /api/auth/otp/verify {phone, code}`:
    - On success it logs the user in with a session cookie, the same as password login.
    - Wrong code, expired code, too many attempts and unknown phone all give the same 400, "Invalid or expired code".
    - Limited to 10 per IP per hour.
- **Staff second step:**
  - Applies when `STAFF_WHATSAPP_2FA=True` and the user is STAFF or OWNER.
  - After a correct password, login does not sign the user in. It saves a pending user id in the session, sends a code, and returns `{otp_required: true, phone_hint: "+91 ••••••3210"}`.
  - `POST /api/auth/otp/verify-2fa {code}` finishes the sign-in. The pending state lasts 5 minutes.
  - Staff or owners without a phone are refused while 2FA is on, with "Ask the owner to add your phone number".
  - The setting defaults to False, so local development and tests keep working. It is switched on for the demo.
- **Login page:**
  - Tabs: "Password" and "WhatsApp".
  - The WhatsApp tab asks for the phone number, then shows a code box with "Resend in 30s".
  - The staff password flow shows the code box when the server answers `otp_required`.
- **Incoming messages (bonus, last task):**
  - A small adapter view at `POST /api/crm/webhooks/openwa` checks OpenWA's HMAC signature.
  - It maps `message.received` onto the existing intake, so replies to the spare number appear in the CRM inbox.
- **Setup:**
  - `docs/openwa-setup.md` covers cloning OpenWA to `D:\projects\OpenWA` and `npm ci && npm run dev`.
  - It then covers creating a session, scanning the QR code with the spare phone, and copying the API key and session id into `backend/.env`.
  - Finally it covers `cloudflared tunnel --url http://localhost:2785`.
- **Settings:** `OPENWA_URL`, `OPENWA_API_KEY`, `OPENWA_SESSION_ID`, `OPENWA_WEBHOOK_SECRET`, `STAFF_WHATSAPP_2FA`, with placeholders in `.env.example`.

## Left to the builder
- Exact wording of the messages ("Your FirstGear code is 123456. It expires in 5 minutes. Never share it.").
- Admin registration for `OtpChallenge`.
- Clean-up of expired challenges, which can be a step inside an existing cron endpoint later.
