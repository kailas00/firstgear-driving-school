"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import {
  BarChart3,
  BookOpen,
  Calendar,
  CalendarClock,
  Car,
  ClipboardCheck,
  Clock,
  FileBadge2,
  GraduationCap,
  History,
  Inbox,
  LayoutDashboard,
  CircleHelp,
  LogOut,
  MapPin,
  Menu,
  ReceiptText,
  RefreshCw,
  ShieldCheck,
  UserCheck,
  UserCog,
  Users,
  Wrench,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { getNavGroupsForRole, type NavIconKey } from "@/config/nav";
import { apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { FirstGearLogo } from "@/components/firstgear-logo";
import { Separator } from "@/components/ui/separator";
import {
  FirstVisitGuide,
  replayGuide,
} from "@/components/tutorial/first-visit-guide";
import { ROLE_STEPS } from "@/components/tutorial/guide-steps";
import { ProfileCard } from "@/components/profile-card";
import { LanguageSwitcher, useT } from "@/lib/i18n";

const ICON_MAP: Record<
  NavIconKey,
  React.ComponentType<{ className?: string }>
> = {
  dashboard: LayoutDashboard,
  inbox: Inbox,
  report: BarChart3,
  trialWindows: CalendarClock,
  myTrials: ClipboardCheck,
  today: Clock,
  schedule: Calendar,
  billing: ReceiptText,
  licences: FileBadge2,
  practice: GraduationCap,
  documents: ShieldCheck,
  tracking: MapPin,
  audit: History,
  learners: Users,
  courses: BookOpen,
  vehicles: Car,
  instructors: UserCheck,
  maintenance: Wrench,
  recovery: RefreshCw,
  reports: BarChart3,
  guardians: Users,
  team: UserCog,
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { data: me } = useMe();
  const [mobileOpen, setMobileOpen] = useState(false);
  const t = useT();
  const [loggingOut, setLoggingOut] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const navGroups = me ? getNavGroupsForRole(me.role) : [];
  const fullName = me
    ? `${me.first_name} ${me.last_name}`.trim() || me.username
    : "";

  async function handleLogout() {
    setLoggingOut(true);
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } catch {
      toast.error("Logout request failed; clearing local session.");
    } finally {
      queryClient.clear();
      setLoggingOut(false);
      router.replace("/login");
    }
  }

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex h-14 items-center justify-between px-4">
        <Link
          href="/dashboard"
          className="flex items-center"
          onClick={() => setMobileOpen(false)}
        >
          <FirstGearLogo size="sm" />
        </Link>
        <Button
          variant="ghost"
          size="icon-sm"
          className="md:hidden"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation menu"
        >
          <X className="size-4" />
        </Button>
      </div>

      <Separator />

      <nav
        className="flex-1 space-y-4 overflow-y-auto p-3"
        aria-label="Main navigation"
      >
        {navGroups.map((group) => (
          <div key={group.title ?? "main"} className="space-y-1">
            {group.title && (
              <p className="px-3.5 pb-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/70">
                {t(group.title)}
              </p>
            )}
            {group.items.map((item) => {
              const Icon = ICON_MAP[item.icon];
              const isActive =
                pathname === item.href ||
                (item.href !== "/dashboard" &&
                  item.href !== "/crm" &&
                  pathname.startsWith(`${item.href}/`)) ||
                (item.href === "/crm" &&
                  pathname.startsWith("/crm/") &&
                  !pathname.startsWith("/crm/report") &&
                  !pathname.startsWith("/crm/trial-windows") &&
                  !pathname.startsWith("/crm/my-trials"));

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  data-nav-href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={cn(
                    "flex items-center gap-2.5 rounded-full px-3.5 py-2 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground",
                  )}
                >
                  <Icon
                    className={cn("size-4 shrink-0", isActive && "text-accent")}
                  />
                  <span>{t(item.label)}</span>
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      <Separator />

      <div className="space-y-3 p-4">
        <LanguageSwitcher />
        {me && (
          <button
            type="button"
            data-guide="profile"
            onClick={() => {
              setMobileOpen(false);
              setProfileOpen(true);
            }}
            className="w-full space-y-1 rounded-2xl p-2 text-left transition-colors hover:bg-muted"
            title={t("Your FirstGear ID")}
          >
            <p className="truncate text-sm font-medium">{fullName}</p>
            <span className="flex items-center gap-2">
              <Badge variant="secondary">
                {t(me.role.charAt(0) + me.role.slice(1).toLowerCase())}
              </Badge>
              <span className="text-[11px] text-muted-foreground underline underline-offset-2">
                {t("View my ID")}
              </span>
            </span>
          </button>
        )}
        {me && (
          <Button
            variant="ghost"
            size="sm"
            className="w-full justify-start gap-2"
            render={<Link href="/account" onClick={() => setMobileOpen(false)} />}
            nativeButton={false}
          >
            <UserCog className="size-4" />
            <span>{t("Your account")}</span>
          </Button>
        )}
        <Button
          variant="ghost"
          size="sm"
          className="w-full justify-start gap-2"
          onClick={() => {
            setMobileOpen(false);
            replayGuide();
          }}
        >
          <CircleHelp className="size-4" />
          <span>{t("Show me around")}</span>
        </Button>
        <Button
          variant="outline"
          size="sm"
          className="w-full justify-start gap-2"
          onClick={handleLogout}
          disabled={loggingOut}
        >
          <LogOut className="size-4" />
          <span>{loggingOut ? t("Logging out...") : t("Logout")}</span>
        </Button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-background">
      {me && <ProfileCard me={me} open={profileOpen} onOpenChange={setProfileOpen} />}
      {me && (
        <FirstVisitGuide
          key={me.role}
          steps={ROLE_STEPS[me.role]}
          storageKey={`fg-guide-${me.role}`}
        />
      )}
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 border-r bg-card md:block">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile overlay drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-black/40"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 max-w-[80vw] border-r bg-card shadow-lg">
            {sidebarContent}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile header */}
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b bg-card px-4 md:hidden">
          <Button
            variant="ghost"
            size="icon-sm"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation menu"
          >
            <Menu className="size-5" />
          </Button>
          <Link
            href="/dashboard"
            className="flex items-center"
          >
            <FirstGearLogo size="sm" />
          </Link>
        </header>

        <main className="flex-1 p-4 md:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
