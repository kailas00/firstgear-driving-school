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
  | "instructors";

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

export const NAV_BY_ROLE: Record<Role, readonly NavItem[]> = {
  OWNER: [
    DASHBOARD,
    INBOX,
    CRM_REPORT,
    TRIAL_WINDOWS,
    LEARNERS,
    COURSES,
    VEHICLES,
    INSTRUCTORS,
  ],
  STAFF: [DASHBOARD, INBOX, LEARNERS, COURSES, VEHICLES, INSTRUCTORS],
  INSTRUCTOR: [DASHBOARD, MY_TRIALS, VEHICLES],
  MECHANIC: [DASHBOARD, VEHICLES],
  LEARNER: [DASHBOARD],
  PARENT: [DASHBOARD],
};

export function getNavForRole(role: Role): readonly NavItem[] {
  return NAV_BY_ROLE[role];
}
