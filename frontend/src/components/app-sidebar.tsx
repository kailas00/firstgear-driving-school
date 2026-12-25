"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import {
  BarChart3,
  BookOpen,
  Calendar,
  CalendarOff,
  Car,
  CircleHelp,
  ClipboardCheck,
  FileBadge2,
  GraduationCap,
  House,
  Inbox,
  LogOut,
  MapPin,
  Menu,
  ReceiptText,
  UserCog,
  Users,
  UsersRound,
  Wallet,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { getNavForRole, locate, tabsFor, type NavIconKey } from "@/config/nav";
import { apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { FirstGearLogo } from "@/components/firstgear-logo";
import { Separator } from "@/components/ui/separator";
import {
  FirstVisitGuide,
  replayGuide,
} from "@/components/tutorial/first-visit-guide";
import { ROLE_STEPS } from "@/components/tutorial/guide-steps";
import { NoticeBell } from "@/components/notice-bell";
import { ProfileCard } from "@/components/profile-card";
import { LanguageSwitcher, useT } from "@/lib/i18n";

const ICON_MAP: Record<
  NavIconKey,
  React.ComponentType<{ className?: string }>
> = {
  home: House,
  enquiries: Inbox,
  trials: ClipboardCheck,
  schedule: Calendar,
  learners: Users,
  fees: ReceiptText,
  cars: Car,
  map: MapPin,
  people: UsersRound,
  reports: BarChart3,
  courses: BookOpen,
  practice: GraduationCap,
  licence: FileBadge2,
  parents: UsersRound,
  timeOff: CalendarOff,
  pay: Wallet,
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

  const items = me ? getNavForRole(me.role) : [];
  const here = me ? locate(me.role, pathname) : {};
  const tabs = me && here.item ? tabsFor(here.item, me.role) : [];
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
      router.replace("/");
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
        className="flex-1 space-y-1 overflow-y-auto p-3"
        aria-label="Main navigation"
      >
        {items.map((item) => {
          const Icon = ICON_MAP[item.icon];
          const isActive = here.item === item;
          return (
            <Link
              key={item.href}
              href={item.href}
              data-nav-href={item.href}
              aria-current={isActive ? "page" : undefined}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "flex items-center gap-3 rounded-full px-3.5 py-2.5 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground",
              )}
            >
              <Icon className={cn("size-4 shrink-0", isActive && "text-accent")} />
              <span>{t(item.label)}</span>
            </Link>
          );
        })}
      </nav>

      <Separator />

      <div className="space-y-2 p-3">
        {me && (
          <button
            type="button"
            data-guide="profile"
            onClick={() => {
              setMobileOpen(false);
              setProfileOpen(true);
            }}
            className="flex w-full items-center gap-3 rounded-2xl p-2 text-left transition-colors hover:bg-muted"
          >
            <span className="grid size-9 shrink-0 place-items-center rounded-full bg-accent text-sm font-semibold text-accent-foreground">
              {fullName.charAt(0).toUpperCase()}
            </span>
            <span className="min-w-0">
              <span className="block truncate text-sm font-medium">{fullName}</span>
              <span className="block text-xs text-muted-foreground">
                {t(me.role.charAt(0) + me.role.slice(1).toLowerCase())} · {t("View my ID")}
              </span>
            </span>
          </button>
        )}
        <div className="flex items-center justify-between px-1">
          <LanguageSwitcher />
          <div className="flex">
            <Button
              variant="ghost"
              size="icon-sm"
              nativeButton={false}
              render={<Link href="/account" onClick={() => setMobileOpen(false)} />}
              aria-label={t("Your account")}
              title={t("Your account")}
            >
              <UserCog className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={() => {
                setMobileOpen(false);
                replayGuide();
              }}
              aria-label={t("Show me around")}
              title={t("Show me around")}
            >
              <CircleHelp className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={handleLogout}
              disabled={loggingOut}
              aria-label={t("Logout")}
              title={t("Logout")}
            >
              <LogOut className="size-4" />
            </Button>
          </div>
        </div>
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
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b bg-card px-4 md:h-12 md:justify-end md:border-0 md:bg-background/90 md:px-6 md:backdrop-blur lg:px-8">
          <Button
            variant="ghost"
            size="icon-sm"
            className="md:hidden"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation menu"
          >
            <Menu className="size-5" />
          </Button>
          <Link href="/dashboard" className="mr-auto flex items-center md:hidden">
            <FirstGearLogo size="sm" />
          </Link>
          <NoticeBell />
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 md:px-6 md:pb-10 md:pt-2 lg:px-8">
          {tabs.length > 1 && (
            <nav aria-label={here.item ? t(here.item.label) : undefined} className="-mx-4 mb-6 overflow-x-auto px-4">
              <ul className="flex w-max gap-6 border-b">
                {tabs.map((tab) => {
                  const on = here.tab === tab;
                  return (
                    <li key={tab.href}>
                      <Link
                        href={tab.href}
                        aria-current={on ? "page" : undefined}
                        className={cn(
                          "-mb-px block whitespace-nowrap border-b-2 py-2.5 text-sm font-medium transition-colors",
                          on
                            ? "border-foreground text-foreground"
                            : "border-transparent text-muted-foreground hover:text-foreground",
                        )}
                      >
                        {t(tab.label)}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </nav>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
