"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CalendarDays, Wallet } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import { useT } from "@/lib/i18n";

interface LessonRow {
  id: string;
  start: string;
  status: string;
  instructor_name: string;
  vehicle_name: string;
}

interface InvoiceRow {
  id: string;
  balance_paise: number;
  status: string;
}

const TASKS: { href: string; text: string; roles: ("LEARNER" | "PARENT")[] }[] = [
  { href: "/schedule", text: "Book or cancel a lesson", roles: ["LEARNER", "PARENT"] },
  { href: "/billing", text: "Pay your fees", roles: ["LEARNER", "PARENT"] },
  { href: "/practice", text: "Practise for the licence test", roles: ["LEARNER", "PARENT"] },
  { href: "/tracking", text: "See where the pickup car is", roles: ["LEARNER", "PARENT"] },
  { href: "/licences", text: "Your licence steps and test dates", roles: ["LEARNER", "PARENT"] },
  { href: "/documents", text: "Upload your ID and photos", roles: ["LEARNER", "PARENT"] },
  { href: "/guardians", text: "Choose what a parent can see", roles: ["LEARNER"] },
];

function isoDate(offsetDays: number) {
  return new Date(Date.now() + offsetDays * 86400000).toISOString().slice(0, 10);
}

export function LearnerHome({ role }: { role: "LEARNER" | "PARENT" }) {
  const t = useT();

  const lessons = useQuery<LessonRow[]>({
    queryKey: ["lessons-home"],
    queryFn: () => apiFetch<LessonRow[]>(`/api/lessons?from=${isoDate(0)}&to=${isoDate(60)}`),
  });
  const invoices = useQuery<InvoiceRow[]>({
    queryKey: ["invoices-home"],
    queryFn: () => apiFetch<InvoiceRow[]>("/api/billing/invoices"),
  });

  const [now] = useState(() => Date.now());
  const next = (lessons.data ?? [])
    .filter((l) => l.status === "SCHEDULED" && new Date(l.start).getTime() > now)
    .sort((a, b) => a.start.localeCompare(b.start))[0];
  const due = (invoices.data ?? []).reduce((sum, i) => sum + Math.max(0, i.balance_paise), 0);

  const when = next
    ? new Intl.DateTimeFormat("en-IN", {
        weekday: "short",
        day: "numeric",
        month: "short",
        hour: "numeric",
        minute: "2-digit",
      }).format(new Date(next.start))
    : null;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <Link href="/schedule" className="group rounded-3xl border bg-card p-6 transition-colors hover:border-foreground/30">
          <p className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
            <CalendarDays className="size-4 text-brand-olive" /> {t("Your next lesson")}
          </p>
          {lessons.isLoading ? (
            <p className="mt-3 text-2xl font-semibold">…</p>
          ) : next ? (
            <>
              <p className="mt-3 text-2xl font-semibold tracking-tight">{when}</p>
              <p className="mt-1 text-sm text-muted-foreground">
                {next.instructor_name} · {next.vehicle_name}
              </p>
            </>
          ) : (
            <>
              <p className="mt-3 text-2xl font-semibold tracking-tight">{t("No lesson booked yet")}</p>
              <p className="mt-1 inline-flex items-center gap-1 text-sm font-medium underline underline-offset-4">
                {t("Book one now")} <ArrowRight className="size-3.5" />
              </p>
            </>
          )}
        </Link>

        <Link
          href="/billing"
          className={`group rounded-3xl border p-6 transition-colors hover:border-foreground/30 ${
            due > 0 ? "bg-accent text-accent-foreground" : "bg-card"
          }`}
        >
          <p className="flex items-center gap-2 text-sm font-medium opacity-80">
            <Wallet className="size-4" /> {t("Fees to pay")}
          </p>
          {invoices.isLoading ? (
            <p className="mt-3 text-2xl font-semibold">…</p>
          ) : due > 0 ? (
            <>
              <p className="mt-3 text-2xl font-semibold tracking-tight tabular-nums">{formatPaise(due)}</p>
              <p className="mt-1 inline-flex items-center gap-1 text-sm font-semibold underline underline-offset-4">
                {t("Pay now")} <ArrowRight className="size-3.5" />
              </p>
            </>
          ) : (
            <p className="mt-3 text-2xl font-semibold tracking-tight">{t("Nothing to pay")}</p>
          )}
        </Link>
      </div>

      <div className="space-y-3">
        <h2 className="text-lg font-semibold">{t("What would you like to do?")}</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          {TASKS.filter((task) => task.roles.includes(role)).map((task) => (
            <Link
              key={task.href}
              href={task.href}
              className="group flex items-center justify-between rounded-2xl border bg-card px-5 py-4 text-sm font-medium transition-colors hover:border-foreground/30"
            >
              <span>{t(task.text)}</span>
              <ArrowRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
