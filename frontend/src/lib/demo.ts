import { useSyncExternalStore } from "react";
import { apiFetch } from "@/lib/api";
import type { Role } from "@/lib/types";

export interface TourStep {
  chapter: string;
  /** Page to open for this step. */
  path: string;
  /** Sign in as this role first (omit for public pages). */
  role?: Role;
  /** CSS selector of the thing to spotlight. Falls back to the menu item. */
  target?: string;
  title: string;
  what: string;
  why: string;
}

export const ROLE_LABEL: Record<Role, string> = {
  OWNER: "Owner",
  STAFF: "Reception",
  INSTRUCTOR: "Instructor",
  MECHANIC: "Mechanic",
  LEARNER: "Learner",
  PARENT: "Parent",
};

/* ------------------------------------------------------------------ */
/* The full story: one visitor's journey from first click to the owner */
/* ------------------------------------------------------------------ */

const C1 = "First contact";
const C2 = "Reception takes over";
const C3 = "Booking and paperwork";
const C4 = "The learner's life";
const C5 = "Getting paid";
const C6 = "Lesson day";
const C7 = "When things break";
const C8 = "The parent";
const C9 = "The owner's view";
const C10 = "Rules you can change";

export const STORY: readonly TourStep[] = [
  {
    chapter: C1,
    path: "/",
    target: "[data-tour='hero']",
    title: "The public website",
    what: "This is what a visitor sees. Courses, prices, opening hours and one clear way to start.",
    why: "Most driving schools lose people here because nobody answers. Everything below feeds one inbox.",
  },
  {
    chapter: C1,
    path: "/",
    target: "[data-tour='wa']",
    title: "Chat on WhatsApp",
    what: "The green button opens WhatsApp with a ready message. Enquiries that start in chat are logged too.",
    why: "Indian customers prefer WhatsApp to forms, so we meet them there.",
  },
  {
    chapter: C1,
    path: "/",
    target: "#courses",
    title: "Courses at a glance",
    what: "Four packages with prices and a comparison table.",
    why: "Visitors see exactly what each package includes before calling, which cuts repeat questions.",
  },
  {
    chapter: C1,
    path: "/",
    target: "#enquiry",
    title: "Quick enquiry",
    what: "Name, mobile number and course. It is saved instantly with consent and anti-spam protection.",
    why: "Every enquiry gets an owner and a callback timer. Nothing is lost.",
  },
  {
    chapter: C1,
    path: "/enquire",
    target: "[data-tour='free-trial']",
    title: "Free trial lesson",
    what: "The full form lets a visitor pick a free trial slot, say if they need a female instructor, or enquire for a teenager.",
    why: "Trials are free: they use no lesson credits and create no invoice. It lowers the barrier to joining.",
  },
  {
    chapter: C1,
    path: "/signup",
    title: "Sign up with WhatsApp",
    what: "A learner enters a mobile number, receives a 6-digit code on WhatsApp and creates a password.",
    why: "Verifies the number is real without any SMS cost. The role is always Learner, never chosen by the user.",
  },
  {
    chapter: C1,
    path: "/login",
    target: "[role='tablist']",
    title: "Two ways to sign in",
    what: "Password, or a one-time WhatsApp code. Click the WhatsApp tab to see it. Codes are single use and expire.",
    why: "Learners forget passwords. A WhatsApp code needs nothing to remember. Staff sign in with a second step.",
  },

  {
    chapter: C2,
    path: "/crm",
    role: "STAFF",
    title: "Enquiry inbox",
    what: "Every enquiry with a countdown to the first reply, its source and its status.",
    why: "The promise 'callback within 30 working minutes' is tracked, not hoped for.",
  },
  {
    chapter: C2,
    path: "/crm/trial-windows",
    role: "STAFF",
    title: "Trial slots",
    what: "Staff set free trial slots by date, time and capacity. Visitors can only pick from these.",
    why: "Trials never overload the timetable.",
  },
  {
    chapter: C2,
    path: "/enquiries",
    role: "STAFF",
    title: "From enquiry to learner",
    what: "After the trial, one click converts the enquiry into a learner. Nothing is typed twice.",
    why: "Staff save time and the history of the conversation stays attached.",
  },

  {
    chapter: C3,
    path: "/learners",
    role: "STAFF",
    title: "Learners",
    what: "All learners. Open one for the 360 view: lessons, fees, documents, licence dates, progress.",
    why: "One screen answers any question a learner or parent asks on the phone.",
  },
  {
    chapter: C3,
    path: "/schedule",
    role: "STAFF",
    title: "Booking without clashes",
    what: "Book a lesson and the system suggests a free instructor and car. It respects preferences such as a female instructor.",
    why: "The database itself refuses to book the same car or instructor twice, even if two people click together.",
  },
  {
    chapter: C3,
    path: "/documents",
    role: "STAFF",
    title: "Document vault",
    what: "ID and licence papers are uploaded and then verified or rejected by staff. Files are encrypted.",
    why: "No paper copies in cupboards. Aadhaar is stored masked, with only the last 4 digits.",
  },
  {
    chapter: C3,
    path: "/licences",
    role: "STAFF",
    title: "Licence and RTO dates",
    what: "Learner's licence expiry, test eligibility and booked RTO test dates for each learner.",
    why: "A lapsed learner's licence is a lost customer. These dates are watched for you.",
  },

  {
    chapter: C4,
    path: "/dashboard",
    role: "LEARNER",
    title: "Learner dashboard",
    what: "Lessons left, next lesson and progress. For example, 'class 4 of 20, 16 left'.",
    why: "The learner always knows where they stand, so there are fewer calls to the office.",
  },
  {
    chapter: C4,
    path: "/schedule",
    role: "LEARNER",
    title: "Book and cancel",
    what: "Pick a slot. Cancel at least 3 hours ahead and the credit comes back. If the school cancels, the credit is always returned.",
    why: "Clear rules, applied automatically and fairly.",
  },
  {
    chapter: C4,
    path: "/tracking",
    role: "LEARNER",
    title: "Where is my car",
    what: "On lesson morning the learner watches the car approach on a live map, with an ETA, and chooses a pickup stop.",
    why: "No more standing at the roadside or calling to ask where the instructor is. Location is shared only around lesson time.",
  },
  {
    chapter: C4,
    path: "/practice",
    role: "LEARNER",
    title: "Practice test",
    what: "Mock RTO theory tests and a readiness score.",
    why: "Better prepared learners pass first time, which the owner sees in reports.",
  },
  {
    chapter: C4,
    path: "/guardians",
    role: "LEARNER",
    title: "Parent permissions (a setting)",
    what: "The learner decides what a parent may see, and whether the parent gets WhatsApp updates. It can be switched off any time.",
    why: "Consent comes first. A parent sees nothing unless the learner allows it.",
  },

  {
    chapter: C5,
    path: "/billing",
    role: "LEARNER",
    target: "[data-tour='invoices']",
    title: "Invoices",
    what: "GST invoices with instalments. Click an invoice to open it.",
    why: "Fees are transparent. RTO fees are shown separately, with no tax on them.",
  },
  {
    chapter: C5,
    path: "/billing",
    role: "LEARNER",
    target: "[data-tour='pay-now']",
    title: "Pay now: the Razorpay demo",
    what: "Open an invoice, then press Pay now. A test checkout opens (UPI or card). Confirm it and watch the invoice change to Paid.",
    why: "Behind the scenes a signed 'payment captured' event reaches our webhook. We verify the signature, ignore duplicates and only then mark the invoice paid.",
  },
  {
    chapter: C5,
    path: "/billing",
    role: "STAFF",
    title: "Cash and UPI at the desk",
    what: "Staff record cash or UPI payments, share a UPI link or QR, and download a PDF receipt. Mistakes are fixed by a reversal, never by editing.",
    why: "Every rupee has an entry and a name against it.",
  },

  {
    chapter: C6,
    path: "/today",
    role: "INSTRUCTOR",
    title: "Today's lessons",
    what: "The instructor's day. Learner PIN to prove attendance, a safety checklist, skill ratings and notes.",
    why: "Attendance cannot be faked, and each lesson leaves a record of progress.",
  },
  {
    chapter: C6,
    path: "/tracking",
    role: "INSTRUCTOR",
    title: "Start the pickup",
    what: "Tap 'on my way' and the learner and parent see the car moving. A WhatsApp message goes out.",
    why: "Fewer late arrivals and no phone tag.",
  },
  {
    chapter: C6,
    path: "/vehicles",
    role: "INSTRUCTOR",
    title: "Report a breakdown",
    what: "The fleet list. If a car fails, the instructor reports it with a photo and odometer reading.",
    why: "That one report starts the automatic recovery plan you will see next.",
  },

  {
    chapter: C7,
    path: "/maintenance",
    role: "MECHANIC",
    title: "Service countdowns",
    what: "Days left for service, insurance, pollution check and fitness on every vehicle.",
    why: "Cars are fixed before they fail. Reminders go out ahead of time.",
  },
  {
    chapter: C7,
    path: "/recovery",
    role: "OWNER",
    title: "Recovery plans",
    what: "When a car or instructor is unavailable, the system lists affected lessons and ranked replacement options. The owner approves, then everyone is told.",
    why: "A breakdown no longer wrecks the day. Nothing is applied without approval, and credits are restored for cancelled lessons.",
  },

  {
    chapter: C8,
    path: "/dashboard",
    role: "PARENT",
    title: "A parent's view",
    what: "Progress of the linked learner, only what the learner agreed to share.",
    why: "Parents of teenagers stay informed without calling the school.",
  },
  {
    chapter: C8,
    path: "/billing",
    role: "PARENT",
    title: "Parent pays fees",
    what: "The person paying sees the invoices and can pay online.",
    why: "No chasing, and no confusion about who owes what.",
  },

  {
    chapter: C9,
    path: "/dashboard",
    role: "OWNER",
    title: "Owner dashboard",
    what: "Revenue by course, car costs, how busy each vehicle is, and how many enquiries become learners.",
    why: "Decisions come from numbers, not memory.",
  },
  {
    chapter: C9,
    path: "/reports",
    role: "OWNER",
    title: "Reports and payroll",
    what: "Expenses, vehicle cost per kilometre and instructor payroll. The owner approves each payroll run.",
    why: "Fair, transparent pay and clear costs.",
  },
  {
    chapter: C9,
    path: "/audit",
    role: "OWNER",
    title: "Audit log",
    what: "Who did what and when, for payments, document access and logins.",
    why: "Trust and accountability. Anything unusual can be traced.",
  },

  {
    chapter: C10,
    path: "/courses",
    role: "OWNER",
    title: "Courses and prices",
    what: "The owner edits packages, lesson counts, minutes, prices and GST rates.",
    why: "A price change happens here once and flows through the website and invoices.",
  },
  {
    chapter: C10,
    path: "/documents/requirements",
    role: "OWNER",
    title: "Required documents",
    what: "Choose which documents each course needs.",
    why: "Each learner sees their own checklist.",
  },
  {
    chapter: C10,
    path: "/tracking/routes",
    role: "OWNER",
    title: "Pickup routes and stops",
    what: "Define fixed pickup routes and stops across the city.",
    why: "Learners join the car at a nearby stop, like a bus route.",
  },
  {
    chapter: C10,
    path: "/instructors",
    role: "OWNER",
    title: "Instructors",
    what: "Shifts, vehicle types and gender. These feed the booking suggestions.",
    why: "The right instructor is matched automatically.",
  },
];

/** A short tour of one role's own screens. */
export const ROLE_TOURS: Record<Role, readonly TourStep[]> = (() => {
  const out = {} as Record<Role, TourStep[]>;
  (Object.keys(ROLE_LABEL) as Role[]).forEach((r) => {
    out[r] = STORY.filter((s) => s.role === r);
  });
  return out;
})();

export type TourMode = "story" | Role;

export function getSteps(mode: TourMode): readonly TourStep[] {
  return mode === "story" ? STORY : ROLE_TOURS[mode];
}

export const STORY_CHAPTERS: readonly string[] = Array.from(new Set(STORY.map((s) => s.chapter)));

/* ---- persisted state (browser only) ---- */

const KEY = "fg_demo_v2";
const EVENT = "fg-demo-change";

export interface DemoState {
  mode: TourMode;
  step: number;
  tour: boolean;
  welcome: boolean;
}

let cachedRaw: string | null = null;
let cachedValue: DemoState | null = null;

function read(): DemoState | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(KEY);
  if (raw === cachedRaw) return cachedValue;
  cachedRaw = raw;
  try {
    cachedValue = raw ? (JSON.parse(raw) as DemoState) : null;
  } catch {
    cachedValue = null;
  }
  return cachedValue;
}

export function writeDemoState(state: DemoState | null) {
  if (typeof window === "undefined") return;
  if (state) window.localStorage.setItem(KEY, JSON.stringify(state));
  else window.localStorage.removeItem(KEY);
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(cb: () => void) {
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener(EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}

export function useDemoState(): DemoState | null {
  return useSyncExternalStore(subscribe, read, () => null);
}

/** Signs in as the seeded demo user for a role (demo mode must be on). */
export async function demoLoginAs(role: Role): Promise<void> {
  await apiFetch("/api/auth/csrf");
  await apiFetch("/api/auth/demo/login", {
    method: "POST",
    body: JSON.stringify({ role }),
  });
}
