# FirstGear — 6–8 Minute Live Demo Script

## Logins
- Use `SEED_PASSWORD` from `backend/.env` (never show `.env` on screen).
- `owner` (Owner), `staff1` (Office staff), `instructor1` (Instructor), `learner1` (Learner), `parent1` (Parent of `learner1`), `mechanic1` (Mechanic).

## Scenes

1. **Public enquiry → one-click convert (1 min)**
   - Open `/enquire?src=google`, submit a new enquiry with a trial slot.
   - Sign in as `staff1` → `/crm` → see it in **Waiting for reply** (lime badge) and **Trial requests**.
   - Click in, log a call (status -> Contacted), confirm trial (instructor + car), click **Convert to learner**.

2. **Double-booking blocked by PostgreSQL (1 min)**
   - Open `/schedule`, book a Car lesson for `learner1`.
   - Try booking the exact same car/time again -> refused with `409` ("That slot is already taken."). Explain the GiST `ExclusionConstraint`.

3. **Instructor day + parent progress (1 min)**
   - Sign in as `instructor1` → `/today` → click **Start**, rate skills 1–5, **Save report**.
   - Sign in as `parent1` → `/schedule` / `/learners/[id]` → see updated lessons-left and progress.

4. **GST billing & untaxed RTO fee (1 min)**
   - Sign in as `staff1` → `/billing` → open an invoice -> show 18% GST on school fee and 0% GST on RTO fee.
   - Record a UPI payment -> status turns **PAID**; download **Receipt PDF**.

5. **Post-quantum encrypted vault + blocked demo (1 min)**
   - Sign in as `staff1` → `/documents` → upload an Aadhaar PDF/PNG with a 12-digit number -> shows `XXXX XXXX 1234` and `"Encrypted · post-quantum protected"`.
   - Sign in as an unlinked parent or `instructor1` → `/documents` → clear **Access denied** (403).

6. **Breakdown + fine-to-driver tracing (1 min)**
   - As `instructor1` → `/vehicles` → **Breakdowns** tab → report breakdown with photo -> vehicle marked `BROKEN_DOWN`, affected lessons listed.
   - As `staff1` → **Fines** tab → show traced challan: `"Driver at the time: ... with learner ..."`.

7. **Owner dashboard (30 sec)**
   - Sign in as `owner` → `/dashboard` -> revenue by course, first-try pass rate, conversion funnel, vehicle utilisation.

8. **WhatsApp OTP sign-in (30 sec)**
   - On `/login` → **WhatsApp** tab → enter phone -> show code (from phone if OpenWA linked, or Django server log with `WHATSAPP_PROVIDER=console`) -> sign in.

## Likely judge Q&A (one-liners)
- **Why post-quantum?** "Harvest now, decrypt later" targets long-lived ID scans like Aadhaar; hybrid X25519 + ML-KEM-768 (FIPS 203) adds negligible latency today and protects files for decades.
- **Why an unofficial WhatsApp gateway?** Meta Cloud API requires business verification and template approval that takes longer than a 24h hackathon; `OpenWASender` sits behind a swappable `MessageSender` interface.
- **What if the internet drops?** The school can run entirely on a local laptop + PostgreSQL, and sync via Cloudflare tunnel when connectivity returns.
- **How does it scale?** Stateless Django/Next.js + Postgres exclusion constraints add a `branch_id` FK cleanly for multi-branch schools.

## Backup plan
- If Vercel/Neon is slow: run `cloudflared tunnel --url http://localhost:3000`.
- If WhatsApp/OpenWA is down: switch `WHATSAPP_PROVIDER=console` and show OTP + reminder messages in the Django terminal log; password login keeps working for everyone.
