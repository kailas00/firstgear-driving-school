# FirstGear — Judge Q&A

**Why post-quantum now?**
Identity documents like Aadhaar stay sensitive for decades, so attackers can steal encrypted backups today and decrypt them later ("harvest now, decrypt later"). Wrapping each file key with both X25519 and ML-KEM-768 (NIST FIPS 203) takes milliseconds today and ensures breaking only one algorithm is never enough.

**Why not the official WhatsApp API?**
Meta's Cloud API requires business verification and pre-approved message templates, which cannot finish inside a 24-hour hackathon. All messaging sits behind our `MessageSender` interface, so swapping the OpenWA gateway for Meta Cloud API is a single provider change.

**What if WhatsApp bans the number?**
We run OpenWA on a dedicated spare SIM with send pacing enabled and keep password login working for everyone. If WhatsApp is ever paused or banned, staff switch to the console log or swap in another sender without blocking scheduling or sign-in.

**What if the internet drops at the school?**
FirstGear can run directly on the school's laptop with local PostgreSQL, and sync or expose externally via a Cloudflare tunnel. Staff can keep recording enquiries, lessons, and counter payments even on weak connections.

**How is double-booking really prevented?**
Not just with frontend checks or Python code: PostgreSQL enforces two GiST `ExclusionConstraint`s directly on the `Lesson` table for both instructor and vehicle across `[start, end)` whenever status is `SCHEDULED`. Even two concurrent bookings hitting the database at the exact same millisecond cannot both succeed.

**Is learner data safe if the laptop is stolen?**
Plaintext ID files never touch disk—only AES-256-GCM ciphertext is stored, and every file key is wrapped with the vault's X25519 + ML-KEM-768 secret keys encrypted under `VAULT_MASTER_KEY` from the environment. Aadhaar numbers are masked on upload to the last 4 digits (`XXXX XXXX 1234`).

**How does this follow the DPDP Act?**
We record consent time and version on public enquiries, mask Aadhaar numbers, enforce strict role and object-level access with an immutable audit log, provide one-click personal data JSON export, and implement one-click cryptographic erasure that destroys the wrapped key and deletes the ciphertext file.

**What does it cost the school to run?**
For a single Pune school (~120 learners/month), the stack runs on free tiers of Vercel and Neon PostgreSQL plus a spare SIM for WhatsApp. The only variable fee is Razorpay's standard transaction percentage when learners pay online instead of zero-fee counter UPI or cash.

**How does it scale to 10 branches?**
The backend and frontend are stateless, backed by PostgreSQL. Adding multi-branch support is a clean `branch_id` foreign key scoped in permissions and queries, keeping one deployment for all 10 branches.

**Why not just use Odoo modules?**
Off-the-shelf ERP modules do not ship Pune RTO licence deadlines, dual-control vehicle exclusion constraints, fine-to-driver tracing, or post-quantum document vaults out of the box. A focused Django + Next.js stack lets instructors and learners use a fast mobile-first app with one login.
