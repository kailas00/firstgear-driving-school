"use client";

import Link from "next/link";
import { Copy } from "lucide-react";
import { FirstGearLogo } from "@/components/firstgear-logo";
import { toast } from "sonner";
import type { Me } from "@/lib/types";
import { useT } from "@/lib/i18n";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

const ROLE_WORD: Record<string, string> = {
  OWNER: "Owner",
  STAFF: "Staff",
  INSTRUCTOR: "Instructor",
  MECHANIC: "Mechanic",
  LEARNER: "Learner",
  PARENT: "Parent",
};

function maskPhone(phone: string | null) {
  if (!phone) return "—";
  const digits = phone.replace(/\D/g, "");
  return digits.length < 4 ? phone : `+${digits.slice(0, 2)} ••••• ${digits.slice(-4)}`;
}

/** The person's FirstGear ID card: who they are, their ID and how they log in. */
export function ProfileCard({ me, open, onOpenChange }: { me: Me; open: boolean; onOpenChange: (o: boolean) => void }) {
  const t = useT();
  const name = `${me.first_name} ${me.last_name}`.trim() || me.username;
  const initials = name
    .split(/\s+/)
    .map((w) => w[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
  const since = me.member_since
    ? new Intl.DateTimeFormat("en-IN", { month: "short", year: "numeric" }).format(new Date(me.member_since))
    : "—";

  const rows: [string, string][] = [
    [t("Username"), me.username],
    [t("Role"), t(ROLE_WORD[me.role] ?? me.role)],
    [t("Phone"), maskPhone(me.phone)],
    [t("Email"), me.email || "—"],
    [t("Member since"), since],
  ];

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="rounded-3xl sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{t("Your FirstGear ID")}</DialogTitle>
          <DialogDescription>{t("Show this at the school office or to your instructor.")}</DialogDescription>
        </DialogHeader>

        <div className="overflow-hidden rounded-3xl bg-[#111111] text-[#F6F4EE]">
          <div className="flex items-center justify-between px-5 pt-5">
            <FirstGearLogo size="sm" inverted />
            <span className="rounded-full bg-accent px-2.5 py-0.5 text-[11px] font-semibold text-accent-foreground">
              {t(ROLE_WORD[me.role] ?? me.role)}
            </span>
          </div>
          <div className="flex items-center gap-4 px-5 py-5">
            <span className="flex size-14 shrink-0 items-center justify-center rounded-2xl bg-accent text-lg font-semibold text-accent-foreground">
              {initials}
            </span>
            <div className="min-w-0">
              <p className="truncate text-xl font-semibold tracking-tight">{name}</p>
              <p className="text-[11px] uppercase tracking-[0.18em] text-[#F6F4EE]/60">{t("FirstGear ID")}</p>
              <p className="font-mono text-lg tracking-wider text-accent">{me.member_id ?? "—"}</p>
            </div>
          </div>
        </div>

        <dl className="divide-y rounded-2xl border text-sm">
          {rows.map(([label, value]) => (
            <div key={label} className="flex items-center justify-between gap-3 px-4 py-2.5">
              <dt className="text-muted-foreground">{label}</dt>
              <dd className="truncate font-medium">{value}</dd>
            </div>
          ))}
        </dl>

        <Link
          href="/account"
          onClick={() => onOpenChange(false)}
          className="inline-flex items-center justify-center rounded-full bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:opacity-90"
        >
          {t("Your account")}
        </Link>

        {me.member_id && (
          <button
            type="button"
            onClick={() => {
              navigator.clipboard?.writeText(me.member_id ?? "");
              toast.success(t("ID copied"));
            }}
            className="inline-flex items-center justify-center gap-2 rounded-full border border-input px-4 py-2 text-sm font-medium hover:bg-muted"
          >
            <Copy className="size-4" /> {t("Copy ID")}
          </button>
        )}
      </DialogContent>
    </Dialog>
  );
}
