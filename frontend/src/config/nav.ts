import type { Role } from "@/lib/types";

export type NavIconKey =
  | "dashboard"
  | "inbox"
  | "report"
  | "trialWindows"
  | "myTrials"
  | "learners"
  | "courses"
  | "vehicles"
  | "instructors"
  | "schedule"
  | "today"
  | "billing"
  | "documents"
  | "licences"
  | "practice"
  | "tracking"
  | "audit";

export interface NavItem {
  label: string;
  href: string;
  description: string;
  icon: NavIconKey;
}

const DASHBOARD: NavItem = {
  label: "Dashboard",
  href: "/dashboard",
  description: "Overview and quick links for your role.",
  icon: "dashboard",
};

const INBOX: NavItem = {
  label: "Inbox",
  href: "/crm",
  description: "Every enquiry, reply timer, trial request and follow-up.",
  icon: "inbox",
};

const CRM_REPORT: NavItem = {
  label: "CRM report",
  href: "/crm/report",
  description: "Conversion by source, staff performance and lost reasons.",
  icon: "report",
};

const TRIAL_WINDOWS: NavItem = {
  label: "Trial times",
  href: "/crm/trial-windows",
  description: "Configure daily trial windows and capacity.",
  icon: "trialWindows",
};

const MY_TRIALS: NavItem = {
  label: "My trials",
  href: "/crm/my-trials",
  description: "View assigned trial lessons and record verdicts.",
  icon: "myTrials",
};

const LEARNERS: NavItem = {
  label: "Learners",
  href: "/learners",
  description: "View enrolled learners and preferences.",
  icon: "learners",
};

const COURSES: NavItem = {
  label: "Courses",
  href: "/courses",
  description: "Browse driving packages, lessons, and pricing.",
  icon: "courses",
};

const VEHICLES: NavItem = {
  label: "Vehicles",
  href: "/vehicles",
  description: "View fleet status, registration, and odometer.",
  icon: "vehicles",
};

const INSTRUCTORS: NavItem = {
  label: "Instructors",
  href: "/instructors",
  description: "View instructor shifts and vehicle capabilities.",
  icon: "instructors",
};

const SCHEDULE: NavItem = {
  label: "Schedule",
  href: "/schedule",
  description: "Lesson calendar and booking.",
  icon: "schedule",
};

const TODAY: NavItem = {
  label: "Today",
  href: "/today",
  description: "Today's lessons, skill ratings and reports.",
  icon: "today",
};

const BILLING: NavItem = {
  label: "Billing",
  href: "/billing",
  description: "Invoices, instalments and payments.",
  icon: "billing",
};

const DOCUMENTS: NavItem = {
  label: "Documents",
  href: "/documents",
  description: "Encrypted document vault.",
  icon: "documents",
};

const LICENCES: NavItem = {
  label: "Licences",
  href: "/licences",
  description: "Learner's licence deadlines and test eligibility.",
  icon: "licences",
};

const PRACTICE: NavItem = {
  label: "Practice test",
  href: "/practice",
  description: "Mock theory tests and readiness score.",
  icon: "practice",
};

const TRACKING: NavItem = {
  label: "Live pickup",
  href: "/tracking",
  description: "Live location of the pickup car.",
  icon: "tracking",
};

const AUDIT: NavItem = {
  label: "Audit log",
  href: "/audit",
  description: "Who did what, and when.",
  icon: "audit",
};

export const NAV_BY_ROLE: Record<Role, readonly NavItem[]> = {
  OWNER: [
    DASHBOARD,
    INBOX,
    CRM_REPORT,
    TRIAL_WINDOWS,
    SCHEDULE,
    LEARNERS,
    COURSES,
    BILLING,
    DOCUMENTS,
    LICENCES,
    VEHICLES,
    INSTRUCTORS,
    AUDIT,
  ],
  STAFF: [
    DASHBOARD,
    INBOX,
    SCHEDULE,
    LEARNERS,
    COURSES,
    BILLING,
    DOCUMENTS,
    LICENCES,
    VEHICLES,
    INSTRUCTORS,
  ],
  INSTRUCTOR: [DASHBOARD, TODAY, MY_TRIALS, TRACKING, VEHICLES],
  MECHANIC: [DASHBOARD, VEHICLES],
  LEARNER: [DASHBOARD, SCHEDULE, PRACTICE, TRACKING, BILLING, DOCUMENTS],
  PARENT: [DASHBOARD, SCHEDULE, TRACKING, BILLING],
};

export function getNavForRole(role: Role): readonly NavItem[] {
  return NAV_BY_ROLE[role];
}
