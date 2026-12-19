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
  | "team";

export interface NavItem {
  label: string;
  href: string;
  description: string;
  icon: NavIconKey;
}

const DASHBOARD: NavItem = {
  label: "Dashboard",
  href: "/dashboard",
  description: "Your main screen.",
  icon: "dashboard",
};

const INBOX: NavItem = {
  label: "Inbox",
  href: "/crm",
  description: "People who asked about lessons. Reply to them here.",
  icon: "inbox",
};

const CRM_REPORT: NavItem = {
  label: "Enquiry report",
  href: "/crm/report",
  description: "How many enquiries became learners, and why others did not.",
  icon: "report",
};

const TRIAL_WINDOWS: NavItem = {
  label: "Trial times",
  href: "/crm/trial-windows",
  description: "Set the times when free trial lessons can be booked.",
  icon: "trialWindows",
};

const MY_TRIALS: NavItem = {
  label: "My trials",
  href: "/crm/my-trials",
  description: "Free trial lessons you are teaching. Say how each went.",
  icon: "myTrials",
};

const TODAY: NavItem = {
  label: "Today",
  href: "/today",
  description: "Your lessons today. Start pickup and mark skills.",
  icon: "today",
};

const SCHEDULE: NavItem = {
  label: "Schedule",
  href: "/schedule",
  description: "Book, move or cancel driving lessons.",
  icon: "schedule",
};

const BILLING: NavItem = {
  label: "Fees",
  href: "/billing",
  description: "Fees: who has paid and who still owes.",
  icon: "billing",
};

const LICENCES: NavItem = {
  label: "Licences",
  href: "/licences",
  description: "Licence steps, test dates and deadlines.",
  icon: "licences",
};

const PRACTICE: NavItem = {
  label: "Practice",
  href: "/practice",
  description: "Practice questions for the licence test.",
  icon: "practice",
};

const DOCUMENTS: NavItem = {
  label: "Documents",
  href: "/documents",
  description: "ID and photos, stored safely.",
  icon: "documents",
};

const TRACKING: NavItem = {
  label: "Live map",
  href: "/tracking",
  description: "See the pickup car on a map.",
  icon: "tracking",
};

const AUDIT: NavItem = {
  label: "Activity log",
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
  label: "Cars",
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
  label: "Breakdowns",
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

const TEAM: NavItem = {
  label: "Team",
  href: "/team",
  description: "Create and manage staff and instructor login IDs.",
  icon: "team",
};

export interface NavGroup {
  title: string | null;
  items: readonly NavItem[];
}

/** Owner and staff have many screens, so the menu is split into short labelled groups. */
const NAV_GROUPS_BY_ROLE: Partial<Record<Role, readonly NavGroup[]>> = {
  OWNER: [
    { title: "Every day", items: [DASHBOARD, INBOX, SCHEDULE, LEARNERS, BILLING] },
    { title: "Cars", items: [VEHICLES, MAINTENANCE, RECOVERY, TRACKING] },
    {
      title: "Setup and reports",
      items: [TEAM, COURSES, INSTRUCTORS, TRIAL_WINDOWS, LICENCES, DOCUMENTS, CRM_REPORT, REPORTS, AUDIT],
    },
  ],
  STAFF: [
    { title: "Every day", items: [DASHBOARD, INBOX, SCHEDULE, LEARNERS, BILLING] },
    { title: "Cars", items: [VEHICLES, MAINTENANCE, RECOVERY, TRACKING] },
    { title: "Setup", items: [COURSES, INSTRUCTORS, LICENCES, DOCUMENTS] },
  ],
};

export const NAV_BY_ROLE: Record<Role, readonly NavItem[]> = {
  OWNER: NAV_GROUPS_BY_ROLE.OWNER!.flatMap((g) => g.items),
  STAFF: NAV_GROUPS_BY_ROLE.STAFF!.flatMap((g) => g.items),
  INSTRUCTOR: [DASHBOARD, TODAY, MY_TRIALS, TRACKING, VEHICLES],
  // Mechanics are external contacts managed by staff and called by instructors (no app login).
  MECHANIC: [],
  LEARNER: [DASHBOARD, SCHEDULE, PRACTICE, TRACKING, BILLING, LICENCES, DOCUMENTS, GUARDIANS],
  PARENT: [DASHBOARD, SCHEDULE, PRACTICE, TRACKING, BILLING, LICENCES, DOCUMENTS],
};

export function getNavForRole(role: Role): readonly NavItem[] {
  return NAV_BY_ROLE[role];
}

export function getNavGroupsForRole(role: Role): readonly NavGroup[] {
  return NAV_GROUPS_BY_ROLE[role] ?? [{ title: null, items: NAV_BY_ROLE[role] }];
}
