import type { Role } from "@/lib/types";

export type NavIconKey =
  | "dashboard"
  | "enquiries"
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

const ENQUIRIES: NavItem = {
  label: "Enquiries",
  href: "/enquiries",
  description: "Track incoming enquiries and add new leads.",
  icon: "enquiries",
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
  OWNER: [DASHBOARD, ENQUIRIES, LEARNERS, COURSES, VEHICLES, INSTRUCTORS],
  STAFF: [DASHBOARD, ENQUIRIES, LEARNERS, COURSES, VEHICLES, INSTRUCTORS],
  INSTRUCTOR: [DASHBOARD, VEHICLES],
  MECHANIC: [DASHBOARD, VEHICLES],
  LEARNER: [DASHBOARD],
  PARENT: [DASHBOARD],
};

export function getNavForRole(role: Role): readonly NavItem[] {
  return NAV_BY_ROLE[role];
}
