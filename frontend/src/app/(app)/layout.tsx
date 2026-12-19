import { AppShell } from "@/components/app-sidebar";
import { NoticeBell } from "@/components/notice-bell";
import { RequireRole } from "@/lib/auth";
import type { Role } from "@/lib/types";

const ALL_ROLES: readonly Role[] = [
  "LEARNER",
  "PARENT",
  "INSTRUCTOR",
  "STAFF",
  "MECHANIC",
  "OWNER",
];

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireRole roles={ALL_ROLES}>
      <AppShell>{children}</AppShell>
      <NoticeBell />
    </RequireRole>
  );
}
