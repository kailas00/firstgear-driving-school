"use client";

import Link from "next/link";
import { Mail } from "lucide-react";
import { useMe } from "@/lib/auth";
import { useT } from "@/lib/i18n";

/** Small card asking for a confirmed email. Hidden once confirmed with reminders on. */
export function EmailNudge() {
  const { data: me } = useMe();
  const t = useT();
  if (!me) return null;
  if (me.email && me.email_verified && me.email_reminders) return null;
  const text = !me.email
    ? t("Add your email so we can remind you about lessons.")
    : !me.email_verified
      ? t("Confirm your email so we can remind you about lessons.")
      : t("Turn on email reminders so you never miss a lesson.");
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-3xl border bg-card p-5">
      <div className="flex items-start gap-3">
        <Mail className="mt-0.5 size-5 shrink-0 text-brand-olive" />
        <div>
          <p className="font-semibold">{t("Get lesson reminders by email")}</p>
          <p className="text-sm text-muted-foreground">{text}</p>
        </div>
      </div>
      <Link
        href="/account"
        className="inline-flex h-10 items-center rounded-full bg-primary px-5 text-sm font-semibold text-primary-foreground hover:opacity-90"
      >
        {t("Set up reminders")}
      </Link>
    </div>
  );
}
