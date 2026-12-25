import type { Role } from "@/lib/types";

export type NavIconKey =
  | "home"
  | "enquiries"
  | "trials"
  | "schedule"
  | "learners"
  | "fees"
  | "cars"
  | "map"
  | "people"
  | "reports"
  | "courses"
  | "practice"
  | "licence"
  | "parents"
  | "timeOff"
  | "pay";

export interface NavTab {
  label: string;
  href: string;
  /** Leave out to show it to everyone who has the section. */
  roles?: readonly Role[];
}

export interface NavItem {
  label: string;
  icon: NavIconKey;
  href: string;
  /** Pages that belong together share one menu entry and show as tabs on the page. */
  tabs?: readonly NavTab[];
}

const HOME: NavItem = { label: "Home", href: "/dashboard", icon: "home" };
const FEES: NavItem = { label: "Fees", href: "/billing", icon: "fees" };
const LESSONS: NavItem = { label: "Lessons", href: "/schedule", icon: "schedule" };
const MAP: NavItem = { label: "Live map", href: "/tracking", icon: "map" };
const LICENCE: NavItem = {
  label: "Licence",
  href: "/licences",
  icon: "licence",
  tabs: [
    { label: "Steps", href: "/licences" },
    { label: "Documents", href: "/documents" },
  ],
};

/** The office menu. The owner and staff share it; tabs only the owner may open carry a role. */
const OFFICE: readonly NavItem[] = [
  HOME,
  { label: "Enquiries", href: "/crm", icon: "enquiries" },
  { label: "Schedule", href: "/schedule", icon: "schedule" },
  {
    label: "Learners",
    href: "/learners",
    icon: "learners",
    tabs: [
      { label: "Learners", href: "/learners" },
      { label: "Licences", href: "/licences" },
      { label: "Documents", href: "/documents" },
    ],
  },
  FEES,
  {
    label: "Cars",
    href: "/vehicles",
    icon: "cars",
    tabs: [
      { label: "Cars", href: "/vehicles" },
      { label: "Service", href: "/maintenance" },
      { label: "Lessons to move", href: "/recovery" },
      { label: "Live map", href: "/tracking" },
    ],
  },
  {
    label: "Team",
    href: "/instructors",
    icon: "people",
    tabs: [
      { label: "Instructors", href: "/instructors" },
      { label: "Time off", href: "/time-off" },
      { label: "Logins", href: "/team", roles: ["OWNER"] },
    ],
  },
  {
    label: "Courses",
    href: "/courses",
    icon: "courses",
    tabs: [
      { label: "Courses", href: "/courses" },
      { label: "Trial times", href: "/crm/trial-windows", roles: ["OWNER"] },
    ],
  },
];

const REPORTS: NavItem = {
  label: "Reports",
  href: "/reports",
  icon: "reports",
  tabs: [
    { label: "Money", href: "/reports" },
    { label: "Enquiries", href: "/crm/report" },
    { label: "Activity log", href: "/audit" },
  ],
};

const NAV_BY_ROLE: Record<Role, readonly NavItem[]> = {
  OWNER: [...OFFICE, REPORTS],
  STAFF: OFFICE,
  INSTRUCTOR: [
    HOME,
    LESSONS,
    { label: "Free trials", href: "/crm/my-trials", icon: "trials" },
    MAP,
    { label: "Cars", href: "/vehicles", icon: "cars" },
    { label: "Time off", href: "/time-off", icon: "timeOff" },
    { label: "My pay", href: "/my-pay", icon: "pay" },
  ],
  // Mechanics are contacts the office calls. They have no login.
  MECHANIC: [],
  LEARNER: [
    HOME,
    LESSONS,
    FEES,
    LICENCE,
    { label: "Practice", href: "/practice", icon: "practice" },
    MAP,
    { label: "Parents", href: "/guardians", icon: "parents" },
  ],
  PARENT: [HOME, LESSONS, FEES, LICENCE, MAP],
};

export function tabsFor(item: NavItem, role: Role): readonly NavTab[] {
  return (item.tabs ?? []).filter((tab) => !tab.roles || tab.roles.includes(role));
}

export function getNavForRole(role: Role): readonly NavItem[] {
  return NAV_BY_ROLE[role];
}

const owns = (href: string, path: string) => path === href || path.startsWith(`${href}/`);

/** The section and tab a page belongs to. The longest address wins, so /crm/report isn't /crm. */
export function locate(role: Role, path: string): { item?: NavItem; tab?: NavTab } {
  let best: { item?: NavItem; tab?: NavTab; length: number } = { length: 0 };
  for (const item of getNavForRole(role)) {
    if (owns(item.href, path) && item.href.length > best.length) best = { item, length: item.href.length };
    for (const tab of tabsFor(item, role)) {
      if (owns(tab.href, path) && tab.href.length >= best.length) best = { item, tab, length: tab.href.length };
    }
  }
  return best;
}
