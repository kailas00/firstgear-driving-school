# OpenWA Setup Guide (FirstGear)

Follow these steps in order to connect a spare WhatsApp number to FirstGear for OTP sign-in, staff 2FA, trial confirmations, and inbound CRM messages.

## 1. Clone and start OpenWA

```powershell
git clone https://github.com/rmyndharis/OpenWA D:\projects\OpenWA
cd D:\projects\OpenWA
npm ci
npm run dev
```

- The API runs on `http://localhost:2785`.
- The generated admin API key is stored in `D:\projects\OpenWA\data\.api-key`. Never commit or share this key.

## 2. Create the session and link the spare phone

1. Open the OpenWA dashboard (`http://localhost:2785`).
2. Create a session named `firstgear` using the **whatsapp-web.js** engine (lower ban risk than alternatives).
3. Start the session and scan the QR code from WhatsApp on the **spare** phone (**Linked Devices -> Link a Device**).

## 3. Turn on send pacing

In OpenWA's environment/config, set:

```env
SEND_PACING_ENABLED=true
```

Restart OpenWA if needed so the setting takes effect.

## 4. Configure FirstGear `backend/.env`

Add (or update) these keys in `backend/.env`:

```env
WHATSAPP_PROVIDER=openwa
OPENWA_URL=http://localhost:2785
OPENWA_API_KEY=<contents of D:\projects\OpenWA\data\.api-key>
OPENWA_SESSION_ID=firstgear
OPENWA_WEBHOOK_SECRET=<generate a long random secret>
# Set to True for the live demo once staff1 and owner have valid phones set:
STAFF_WHATSAPP_2FA=False
```

Restart the Django server after editing `backend/.env`.

## 5. Register the inbound webhook in OpenWA

Create a webhook pointing to:

```
{BACKEND_URL}/api/crm/webhooks/openwa
```

- **Events:** `["message.received"]`
- **Secret:** the exact same value as `OPENWA_WEBHOOK_SECRET` in `backend/.env`

FirstGear verifies `X-OpenWA-Signature: sha256=<hex HMAC-SHA256>` against the raw body before parsing JSON and deduplicates on `idempotencyKey`.

## 6. Expose OpenWA for a deployed demo (Cloudflare tunnel)

If the Django backend is deployed remotely (not on this laptop), run:

```powershell
cloudflared tunnel --url http://localhost:2785
```

Set `OPENWA_URL` in the deployed backend environment to the HTTPS tunnel URL printed by `cloudflared`. Keep the laptop awake and OpenWA running during the demo.

## 7. Account safety / warm-up tips

- Use a **dedicated spare phone number**, never a personal or main school number.
- Message saved contacts back and forth normally for a few days before relying on the number for OTPs.
- Keep `SEND_PACING_ENABLED=true` and do **not** send unsolicited bulk blasts.

## Live verification checklist (human)

1. Temporarily set a seeded learner's `phone` to a teammate's real WhatsApp number.
2. Open `/login` -> **WhatsApp** tab, enter that number, click **Send code**, receive the 6-digit code on WhatsApp, and verify sign-in.
3. Send `"hi"` from that phone to the spare WhatsApp number and confirm the new `WHATSAPP` enquiry / `WHATSAPP_IN` activity appears in `/crm`.
4. (Optional for demo) Set `STAFF_WHATSAPP_2FA=True`, confirm `staff1` has a valid WhatsApp phone, sign in on the **Password** tab, and complete the 6-digit code step.
