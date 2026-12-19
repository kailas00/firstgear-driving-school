# FirstGear — 12-Slide Pitch Deck Outline (<=25 words body copy per slide)

1. **Title** — *Eyebrow:* PUNE · DRIVING SCHOOL OS  
   **FirstGear.** Calm control from first enquiry to driving licence.  
   *Notes:* Introduce team, problem statement, 120 learners/month, 12 cars, 6 scooters, 10 instructors.

2. **The Problem** — *Eyebrow:* TODAY'S PAIN  
   Enquiries disappear in WhatsApp. Cars get double-booked. Fines go untraced.  
   *Notes:* Paper folders, whiteboards, missed 30-day/6-month LL deadlines, unclear GST vs RTO fees.

3. **Six Roles, One App** — *Eyebrow:* BUILT FOR EVERYONE  
   Learner, parent, instructor, office staff, mechanic, and owner—each sees only their job.  
   *Notes:* Mention object-level isolation: parents see linked children only; instructors see phone only on lesson day.

4. **Enquiry to Licence** — *Eyebrow:* LEARNER JOURNEY  
   Enquiry → trial → enrolment → 20 lessons → mock tests → licence.  
   *Notes:* Highlight no re-typing data on convert; parent accounts linked automatically for minors.

5. **Hero 1: No Double-Booking** — *Eyebrow:* DATABASE GUARANTEE  
   PostgreSQL GiST exclusion constraints block overlapping cars and instructors automatically.  
   *Notes:* 45m car / 30m scooter, 3-hour late cancel rule, ₹450 extra lessons, female-instructor filter.

6. **Hero 2: Post-Quantum Vault** — *Eyebrow:* SECURITY SHOWCASE  
   AES-256-GCM per file, wrapped with X25519 + ML-KEM-768. Plaintext never touches disk.  
   *Notes:* Show `vault-flow.svg`; Aadhaar masked to last 4; DPDP erasure returns HTTP 410 Gone.

7. **Hero 3: One Inbox** — *Eyebrow:* ZERO LOST LEADS  
   WhatsApp, calls, web and Google flow into one queue with 30-minute timers.  
   *Notes:* Phone dedup, daily-reset round-robin, working-hours timer (06:00–20:00 IST), one-click convert.

8. **Security in Plain Words** — *Eyebrow:* PRIVACY BY DESIGN  
   WhatsApp codes, staff 2FA, login lockout, signed webhooks, immutable audit log.  
   *Notes:* Explain audit sanitization (never logs passwords, OTPs, secrets, or full Aadhaar) and DPDP export.

9. **Architecture** — *Eyebrow:* SIMPLE & FREE TO RUN  
   Next.js + Django REST + PostgreSQL on Vercel and Neon, with tunnel backup.  
   *Notes:* Show `architecture.svg`; OpenWA gateway swappable behind `MessageSender` interface.

10. **Expected Impact** — *Eyebrow:* OUTCOMES (EXPECTED)  
    Faster callbacks, zero booking clashes, fewer expired licences, clear money every day.  
    *Notes:* Frame clearly as expected operational effects, not measured post-launch results.

11. **What's Next** — *Eyebrow:* ROADMAP  
    Multi-branch support, Meta Cloud API switch, visual live map tiles, automated reminders.  
    *Notes:* Highlight clean modular Django apps ready for `branch_id` scaling.

12. **Thank You** — *Eyebrow:* FIRSTGEAR · PUNE  
    Ready for your questions and live demo.  
    *Notes:* Transition cleanly into the 8-scene demo script.
