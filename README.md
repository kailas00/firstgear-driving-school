# FirstGear

Software to run a driving school: enquiries, lessons, cars, fees and licences in one place. It has a separate, simple view for the owner, office staff, instructors, learners and parents.

It started as a 24-hour hackathon build for a school in Pune (12 cars, 6 scooters, 10 instructors, about 120 new learners a month) that ran on WhatsApp chats, a whiteboard and paper folders. I have since reworked it so the parts talk to each other and a real school can set it up.

![Owner's home](screenshots/08-owner-home.jpg)

**Try it on your computer:** follow [How to run it](#how-to-run-it). The login page then has a **Try it as…** box that signs you in as any role with one click.

> **Payments are a demo.** The payment page works from start to finish, but no real money moves. The payment system is **not fully integrated**: the code to connect Razorpay is included, but it has never been used with a live Razorpay account. If you want to use FirstGear in a real school, take this code, connect your own payment account and test it first. See [Adding real payments](#adding-real-payments).

## What each person gets

| | Learner | Parent | Instructor | Staff | Owner |
|---|---|---|---|---|---|
| **Lessons** | Book and cancel their own, pick a new time if the school has to move one | See their child's | See their own, start with a PIN, write the report | Book, move and cancel for anyone | Same as staff |
| **Fees** | Pay their own bills | Pay their child's | – | Take desk payments, make bills | Also undo a payment |
| **Cars** | – | – | Report a breakdown, log fuel | Add cars, service, papers, fines | Same as staff |
| **Time off** | – | – | Ask for leave | Approve leave | Same as staff |
| **Documents** | Upload | Only if the learner allows it | – | Check and approve | Same as staff |
| **Prices, team, pay, income, activity log** | – | – | Own pay only | – | Full control |

These rules are enforced by the server, not only hidden in the menu. [One table](backend/apps/core/tests_access.py) lists who may open each API route. The tests check it for every role and fail if someone adds a route without deciding who may use it.

## Screenshots

| Learner: choose a course | Learner: pay (demo page) |
|---|---|
| ![Choose a course](screenshots/03-learner-choose-course.jpg) | ![Demo payment page](screenshots/04-learner-pay-demo.jpg) |

| Learner: lessons | Instructor: today, with one next step per lesson |
|---|---|
| ![Lessons](screenshots/05-learner-lessons.jpg) | ![Instructor home](screenshots/06-instructor-home.jpg) |

| Staff: schedule | Staff: lessons to move after instructors call in sick |
|---|---|
| ![Schedule](screenshots/09-staff-schedule.jpg) | ![Lessons to move](screenshots/19-lessons-to-move.jpg) |

| Staff: fees | Staff: enquiries |
|---|---|
| ![Fees](screenshots/10-fees.jpg) | ![Enquiries](screenshots/11-enquiries.jpg) |

| Staff: cars | Office: licences |
|---|---|
| ![Cars](screenshots/12-cars.jpg) | ![Licences](screenshots/14-licences.jpg) |

| On a phone: learner | On a phone: instructor |
|---|---|
| <img src="screenshots/17-phone-learner.jpg" width="300" alt="Learner on a phone"> | <img src="screenshots/18-phone-instructor.jpg" width="300" alt="Instructor on a phone"> |

More in [screenshots/](screenshots).

## How the scheduling works

Booking, moving, free trials and breakdowns all ask the same [timetable](backend/apps/lessons/timetable.py) one question: who and what is free at this time?

**What it looks at**

- opening hours (6 am to 8 pm) and each instructor's shift
- what the instructor teaches and what the learner is learning (car or scooter)
- lessons already booked for the learner, the instructor and the car
- leave, sick days, breakdowns and service bookings
- whether the learner asked for a female instructor
- course hours left

**How it chooses.** Among instructors who are free, it takes the one with the fewest hours that day, then the learner's last instructor. For the car, it takes that instructor's usual one, then the one the learner drove last.

**When a car breaks down or an instructor is away**

1. The lessons affected are found. Learners with a driving test coming up go first.
2. A lesson that can keep its time with another car or instructor is moved straight away, and everyone is told.
3. For the rest, up to three new times are offered. Each is scored: same time +40, same instructor +25, a car the learner knows +10, minus 1 for every 15 minutes moved (at most 20) and a little for extra distance.
4. The learner picks a time, or staff decide under **Lessons to move**. If a time is taken meanwhile, nothing is saved and the next best one is shown.

**Two people pressing Book at the same moment.** Changes to the timetable take a database lock, so they go one at a time. Behind that, PostgreSQL itself refuses overlapping lessons for a car or an instructor.

**How it was tested.** Besides tests for each rule, a [simulation](backend/apps/lessons/tests_scenarios.py) runs 12 random weeks of 220 bookings, moves, cancellations, breakdowns and sick days each. After each week it checks that nobody is double booked, nobody works outside their shift, course hours add up, and no blocked lesson was forgotten. Other tests press the same button from two threads at once.

## How to run it

This runs the demo school on your own computer. You need two terminals: one for the backend and one for the frontend.

### Step 1: Install these

| Program | Version | Check it with |
|---|---|---|
| [Python](https://www.python.org/downloads/) | 3.12 or newer | `python --version` |
| [Node.js](https://nodejs.org/) | 20 or newer | `node --version` |
| [PostgreSQL](https://www.postgresql.org/download/) | 14 or newer | It comes with **pgAdmin**, used in step 3 |
| [Git](https://git-scm.com/downloads) | any | `git --version` |

On Windows, tick **Add Python to PATH** in the Python installer. Remember the password you choose while installing PostgreSQL.

### Step 2: Get the code

```bash
git clone https://github.com/kailas00/firstgear-driving-school.git
cd firstgear-driving-school
```

### Step 3: Make a database

Open **pgAdmin** and connect to your server. Right-click the **postgres** database, choose **Query Tool**, and run these two lines one at a time:

```sql
CREATE USER firstgear WITH PASSWORD 'pick-a-password' CREATEDB;
```

```sql
CREATE DATABASE firstgear OWNER firstgear;
```

SQLite will not work. The rule that stops double bookings is a PostgreSQL feature.

### Step 4: Set up the backend

In the first terminal, from the `firstgear-driving-school` folder.

**Windows (PowerShell)**

```powershell
copy .env.example backend\.env
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Mac and Linux**

```bash
cp .env.example backend/.env
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

You should now see `(.venv)` at the start of the line. Make a key for encrypting documents, and copy what it prints:

```bash
python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"
```

Open `backend/.env` in a text editor and change these four lines. Leave the rest as it is.

| Line | Change it to |
|---|---|
| `DATABASE_URL` | the same line with your password from step 3 in place of `pick-a-password` |
| `DJANGO_SECRET_KEY` | any long random text |
| `SEED_PASSWORD` | a password for the sample people |
| `VAULT_MASTER_KEY` | the key you just copied |

### Step 5: Fill the database and start the backend

```bash
python manage.py migrate
python manage.py seed_full_demo
python manage.py runserver 8000
```

The second command ends with `Full demo seed ready`. The third says `Starting development server at http://127.0.0.1:8000/`. **Leave this terminal open.**

### Step 6: Start the frontend

Open a second terminal in the `firstgear-driving-school` folder.

**Windows (PowerShell)**

```powershell
copy frontend\.env.local.example frontend\.env.local
cd frontend
npm install
npm run build
npm start
```

**Mac and Linux**

```bash
cp frontend/.env.local.example frontend/.env.local
cd frontend
npm install
npm run build
npm start
```

When it says `Ready`, leave this terminal open too.

### Step 7: Open it

Go to **http://localhost:3000**, press **Log in**, and pick a role under **Try it as…**. No password is needed.

You can also log in as `owner`, `staff1`, `instructor1`, `learner1` or `parent1` with your `SEED_PASSWORD`. The sample school has 30 learners, two weeks of finished lessons, a week of bookings, a broken-down car and a leave request waiting for an answer.

**A quick tour**

1. As the **learner**, open **Fees** and pay a bill on the demo payment page. Then book a lesson.
2. As the **instructor**, ask for leave under **Time off**.
3. As **staff**, approve it from **Home** and see the lessons move to someone else.
4. As the **owner**, open **Reports** and change a price under **Courses**.

### Next time

Press `Ctrl+C` in both terminals to stop. To start again you only need this:

| Terminal | Commands |
|---|---|
| Backend, Windows | `cd backend`, then `.venv\Scripts\Activate.ps1`, then `python manage.py runserver 8000` |
| Backend, Mac and Linux | `cd backend`, then `source .venv/bin/activate`, then `python manage.py runserver 8000` |
| Frontend | `cd frontend`, then `npm start` |

After downloading a newer version, also run `pip install -r requirements.txt` and `python manage.py migrate` in the backend, and `npm install` and `npm run build` in the frontend.

### If something goes wrong

| What you see | What to do |
|---|---|
| `python` is not recognised | Install Python again with **Add Python to PATH** ticked, then open a new terminal. |
| PowerShell says running scripts is disabled | Run `Set-ExecutionPolicy -Scope Process RemoteSigned`, then the `Activate.ps1` line again. |
| `DJANGO_SECRET_KEY not found` | The settings file is missing. It must be `backend/.env`, not `.env.txt`. |
| `password authentication failed` | The password in `DATABASE_URL` doesn't match step 3. If it contains symbols such as `@` or `#`, use one with only letters and numbers. |
| `connection refused` on port 5432 | PostgreSQL isn't running. Start it from Windows **Services**, or with your system's service command. |
| The page opens but logging in fails | Check that the backend terminal is still running on port 8000. |
| Port 3000 or 8000 is in use | Close the other program that uses it. |
| No **Try it as…** box | `DEMO_MODE` must be `True` in `backend/.env`. Restart the backend after changing it. |
| You changed `frontend/.env.local` and nothing happened | Run `npm run build` again, then `npm start`. |

## Set it up for your own school

Use a new, empty database and follow [How to run it](#how-to-run-it), with two differences.

**1. In `backend/.env`** turn the demo off and add your details:

```env
DEMO_MODE=False
SCHOOL_NAME=Sharma Driving School
SCHOOL_GSTIN=your GST number
SCHOOL_LAT=18.5074
SCHOOL_LNG=73.8077
SCHOOL_UPI_ID=yourschool@upi
```

The name and GST number go on receipts, and the name goes on messages. The location is where the pickup map starts.

**2. In step 5, instead of `seed_full_demo`**, run:

```bash
python manage.py setup_school
```

It asks for the owner's login, and adds four starter courses and the theory questions. It adds no sample people, and it is safe to run again.

**3. Log in as the owner** and go through the menu once:

1. **Courses**: set your prices and hours.
2. **Team**: add staff and instructors, with their shifts.
3. **Cars**: add each car with its insurance and PUC dates.
4. **Courses → Trial times**: choose when free trials can happen.

**On a real server**, also set `DEBUG=False`, serve the site over https, put your address in `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` and `FRONTEND_URL`, and back up the database, the `MEDIA_ROOT` folder and `VAULT_MASTER_KEY`. Without that key, uploaded documents cannot be opened again.

## Adding real payments

**What you get today:** a demo payment page. It shows the bill, takes a pretend payment, makes the receipt and starts the course. No money moves.

**What is included but unproven:** code that opens Razorpay's payment window and records the result. It has been tested only with simulated replies, never with a live account. Treat it as a starting point: connect it, test it, and change it if your account needs something different.

The app chooses what to show from your settings:

| Settings | What learners see |
|---|---|
| No Razorpay keys, `DEMO_MODE=True` | The demo payment page |
| No Razorpay keys, `DEMO_MODE=False` | "Pay at the school desk". Staff record cash or UPI. A school can run like this with no online payments. |
| Razorpay keys added | Razorpay's own payment window |

**To connect Razorpay**

1. Make an account at [razorpay.com](https://razorpay.com) and create an API key in **test mode**.
2. Put it in `backend/.env`:

   ```env
   RAZORPAY_KEY_ID=rzp_test_...
   RAZORPAY_KEY_SECRET=...
   RAZORPAY_WEBHOOK_SECRET=any-long-random-text
   ```

3. In Razorpay, add a webhook for `payment.captured` with the same secret and the address `https://your-site/api/billing/webhooks/razorpay`. This records the payment even if the learner closes the page too early. Razorpay must be able to reach that address, so it won't work on `localhost`.
4. Turn on automatic capture in Razorpay, and restart the backend.
5. In test mode, try a payment that works, one that fails, and one where you close the page early. Check the bill after each.
6. Only when all three are right, swap in the live keys and set `DEMO_MODE=False`.

**To use another payment company**, start with [`billing/gateway.py`](backend/apps/billing/gateway.py). Everything about Razorpay on the server is there and in the webhook in `billing/views.py`. The payment page is `frontend/src/app/(app)/pay/[id]/page.tsx`. Keep calling `capture()` for each successful payment, because it updates the bill and stops a payment from being counted twice.

Each payment is checked by signature and recorded once, even if Razorpay reports it twice. Card details never reach this app.

## Optional extras

**Email reminders.** By default emails are printed in the backend terminal. For Gmail, create an app password and set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and `DEFAULT_FROM_EMAIL`. People get email only after confirming their address.

**Google sign-in.** Create a web OAuth client ID in Google Cloud, add your site's address to its allowed origins, and set `GOOGLE_CLIENT_ID`. New Google users become learners.

**Daily reminders.** Have a scheduler call `/api/cron/lesson-reminders`, `/api/cron/licence-alerts` and `/api/cron/fleet-alerts` with the header `X-Cron-Secret` set to your `CRON_SECRET`.

**Languages.** Learner screens come in English, Hindi and Malayalam. Translations are in `frontend/src/lib/i18n.tsx`.

## How it is built

| Part | Used |
|---|---|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind, shadcn/ui, TanStack Query |
| Backend | Django 6, Django REST Framework |
| Database | PostgreSQL |
| Payments | Demo page, with Razorpay code to connect |
| Maps | Leaflet with OpenStreetMap |

```
browser -> Next.js (/api is forwarded) -> Django -> PostgreSQL
                                            |-> email, Razorpay
```

```
backend/apps/       one folder per area: lessons, billing, fleet, recovery, crm, licensing ...
frontend/src/app/   pages
frontend/src/config/nav.ts   which menu each role sees
```

In the backend, `views.py` handles requests and the rules live in files named after what they do. Good places to start reading:

- [`lessons/timetable.py`](backend/apps/lessons/timetable.py): who and what is free
- [`lessons/booking.py`](backend/apps/lessons/booking.py): booking and cancelling
- [`recovery/engine.py`](backend/apps/recovery/engine.py): finding new times
- [`billing/gateway.py`](backend/apps/billing/gateway.py): online payments

**Course hours are a ledger**, not a number that gets edited. Each booking, cancellation and refund is its own line, so a balance can always be explained. Cancelling less than 3 hours before uses the hour up; a cancellation by the school gives it back.

**Security.** Passwords are hashed with Argon2, and five wrong tries lock the login for a while. Documents are encrypted (AES-256-GCM, with keys wrapped by X25519 and ML-KEM-768), and only the last four Aadhaar digits are stored. Sensitive actions go into an activity log.

## Tests

```bash
cd backend
python manage.py test
```

401 backend tests. For the frontend, run `npm run lint` and `npm run build`. I also clicked through every role's main jobs in a real browser, from signing up and paying to moving lessons after a sick day.

## What it does not do yet

- **Online payments are not fully integrated.** The payment page is a demo, and the Razorpay code has never been used with a live account.
- One school per installation. There are no branches.
- Pickup arrival times are estimated from distance and an average speed, not live traffic.
- The key for encrypted documents is read from the settings file. A large school should keep it in a key service.
- Office screens are in English only.

## Licence

[MIT](LICENSE). You can use, change and share this for free, including in your own business. Keep the copyright notice.
