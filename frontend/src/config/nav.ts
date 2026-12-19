import type { Role } from "@/lib/types";

export type NavIconKey =
  | "dashboard"
  | "inbox"
  | "report"
  | "trialWindows"
  | "myTrials"
  | "today"
  | "schedule"
  | "billing"
  | "licences"
  | "practice"
  | "documents"
  | "tracking"
  | "audit"
  | "learners"
  | "courses"
  | "vehicles"
  | "instructors"
  | "maintenance"
  | "recovery"
  | "reports"
  | "guardians"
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

const TODAY: NavItem = {
  label: "Today",
  href: "/today",
  description: "Today's lessons and skill reports.",
  icon: "today",
};

const SCHEDULE: NavItem = {
  label: "Schedule",
  href: "/schedule",
  description: "Book and manage conflict-free driving lessons.",
  icon: "schedule",
};

const BILLING: NavItem = {
  label: "Billing",
  href: "/billing",
  description: "GST invoices, instalments, UPI links and receipts.",
  icon: "billing",
};

const LICENCES: NavItem = {
  label: "Licences",
  href: "/licences",
  description: "30-day wait and 6-month LL expiry board.",
  icon: "licences",
};

const PRACTICE: NavItem = {
  label: "Practice",
  href: "/practice",
  description: "RTO mock tests and readiness score.",
  icon: "practice",
};

const DOCUMENTS: NavItem = {
  label: "Documents",
  href: "/documents",
  description: "Post-quantum encrypted document vault.",
  icon: "documents",
};

const TRACKING: NavItem = {
  label: "Tracking",
  href: "/tracking",
  description: "Live pickup location and ETA.",
  icon: "tracking",
};

const AUDIT: NavItem = {
  label: "Audit log",
  href: "/audit",
  description: "Owner-only security audit trail.",
  icon: "audit",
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

const MAINTENANCE: NavItem = {
  label: "Maintenance",
  href: "/maintenance",
  description: "Vehicle service timers and countdowns.",
  icon: "maintenance",
};

const RECOVERY: NavItem = {
  label: "Recovery",
  href: "/recovery",
  description: "Draft and approved rescheduling plans.",
  icon: "recovery",
};

const REPORTS: NavItem = {
  label: "Reports",
  href: "/reports",
  description: "Revenue by course, vehicle costs, and payroll.",
  icon: "reports",
};

const GUARDIANS: NavItem = {
  label: "Guardians",
  href: "/guardians",
  description: "Parent/guardian view permissions and WhatsApp consent.",
  icon: "guardians",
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
    VEHICLES,
    MAINTENANCE,
    RECOVERY,
    LICENCES,
    BILLING,
    REPORTS,
    DOCUMENTS,
    TRACKING,
    AUDIT,
    INSTRUCTORS,
  ],
  STAFF: [
    DASHBOARD,
    INBOX,
    SCHEDULE,
    LEARNERS,
    COURSES,
    VEHICLES,
    MAINTENANCE,
    RECOVERY,
    LICENCES,
    BILLING,
    DOCUMENTS,
    TRACKING,
    INSTRUCTORS,
  ],
  INSTRUCTOR: [DASHBOARD, TODAY, MY_TRIALS, TRACKING, VEHICLES],
  MECHANIC: [DASHBOARD, VEHICLES, MAINTENANCE, RECOVERY],
  LEARNER: [DASHBOARD, SCHEDULE, PRACTICE, TRACKING, BILLING, LICENCES, DOCUMENTS, GUARDIANS],
  PARENT: [DASHBOARD, SCHEDULE, PRACTICE, TRACKING, BILLING, LICENCES, DOCUMENTS],
};

export function getNavForRole(role: Role): readonly NavItem[] {
  return NAV_BY_ROLE[role];
}
