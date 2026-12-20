"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ArrowRight, CalendarDays, CheckCircle2, Receipt, Wallet } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { DemoCheckout } from "@/components/billing/demo-checkout";
import { AttendancePin } from "@/components/credits/attendance-pin";
import { formatPaise } from "@/lib/money";
import { useT } from "@/lib/i18n";
import { EmailNudge } from "@/components/account/email-nudge";
import { ChooseCourseCard } from "@/components/learner/choose-course-card";
import { PURCHASE_KEY, type PurchaseState } from "@/components/learner/purchase-types";

interface LessonRow {
  id: string;
  start: string;
  status: string;
  instructor_name: string;
  vehicle_name: string;
}

interface InvoiceRow {
  id: string;
  number: string | null;
  balance_paise: number;
  total_paise: number;
  paid_paise: number;
  status: string;
  created_at: string;
}

const TASKS: { href: string; text: string; roles: ("LEARNER" | "PARENT")[] }[] = [
  { href: "/schedule", text: "Book or cancel a lesson", roles: ["LEARNER", "PARENT"] },
  { href: "/tracking/pickup", text: "Set where the car picks you up", roles: ["LEARNER"] },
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
  const progress = useQuery<{ has_course?: boolean; course_requested?: string }>({
    queryKey: ["learner-progress", "me"],
    queryFn: () => apiFetch("/api/learners/me/progress"),
    enabled: role === "LEARNER",
  });
  const noCourse = role === "LEARNER" && progress.data?.has_course === false;
  const [justPaid, setJustPaid] = useState(false);
  const purchase = useQuery<PurchaseState>({
    queryKey: PURCHASE_KEY,
    queryFn: () => apiFetch<PurchaseState>("/api/learners/me/purchase"),
    enabled: noCourse,
  });
  const pendingInvoiceId = noCourse ? purchase.data?.pending?.invoice_id : undefined;
  const invoicesAll = useQuery<InvoiceRow[]>({
    queryKey: ["invoices-home"],
    queryFn: () => apiFetch<InvoiceRow[]>("/api/billing/invoices"),
  });
  // The pending course bill is paid inside the "Finish your payment" card, so keep it out of Fees.
  const invoices = {
    ...invoicesAll,
    data: invoicesAll.data?.filter((i) => i.id !== pendingInvoiceId),
  };

  const qc = useQueryClient();
  const nextScheduled = (lessons.data ?? []).find((l) => l.status === "SCHEDULED");
  const nextPinQuery = useQuery<{ pin: string }, ApiError>({
    queryKey: ["lesson-pin", nextScheduled?.id],
    queryFn: () => apiFetch<{ pin: string }>(`/api/lessons/${nextScheduled!.id}/pin`),
    enabled: role === "LEARNER" && Boolean(nextScheduled?.id),
    retry: false,
  });
  const demo = useQuery<{ enabled: boolean }>({
    queryKey: ["demo-status"],
    queryFn: () => apiFetch<{ enabled: boolean }>("/api/auth/demo"),
  });
  const [paying, setPaying] = useState<InvoiceRow | null>(null);
  const payLink = useMutation<{ razorpay_link_url: string }, ApiError, string>({
    mutationFn: (id) => apiFetch(`/api/billing/invoices/${id}/pay-link`, { method: "POST" }),
    onSuccess: (data) => {
      if (data.razorpay_link_url) window.open(data.razorpay_link_url, "_blank", "noopener,noreferrer");
      toast.success(t("Payment page opened in a new tab."));
    },
    onError: (err) => toast.error(err.message),
  });
  function pay(inv: InvoiceRow) {
    if (demo.data?.enabled) setPaying(inv);
    else payLink.mutate(inv.id);
  }
  const unpaid = (invoices.data ?? []).filter((i) => i.balance_paise > 0);
  const paidCount = (invoices.data ?? []).filter((i) => i.balance_paise <= 0 && i.total_paise > 0).length;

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
      {(noCourse || justPaid) && (
        <section className="space-y-3">
          {!justPaid && (
            <h2 className="text-xl font-semibold tracking-tight">
              {purchase.data?.pending ? t("Finish your payment") : t("Start your course")}
            </h2>
          )}
          <ChooseCourseCard
            requested={progress.data?.course_requested ?? ""}
            onPaid={() => setJustPaid(true)}
          />
        </section>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        {!noCourse && <Link href="/schedule" className="group rounded-3xl border bg-card p-6 transition-colors hover:border-foreground/30">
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
              {role === "LEARNER" && nextPinQuery.data?.pin && (
                <div className="mt-3">
                  <AttendancePin pin={nextPinQuery.data.pin} />
                </div>
              )}
            </>
          ) : (
            <>
              <p className="mt-3 text-2xl font-semibold tracking-tight">
                {noCourse ? t("No course yet") : t("No lesson booked yet")}
              </p>
              <p className="mt-1 inline-flex items-center gap-1 text-sm font-medium underline underline-offset-4">
                {noCourse
                  ? progress.data?.course_requested
                    ? t("Request sent. The school will call you.")
                    : t("Choose your course")
                  : t("Book one now")}{" "}
                <ArrowRight className="size-3.5" />
              </p>
            </>
          )}
        </Link>}

        {!(noCourse && !purchase.data?.pending) && <a
          href="#pay-fees"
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
            <>
              <p className="mt-3 text-2xl font-semibold tracking-tight">
                {paidCount > 0 ? t("All fees paid") : t("Nothing to pay")}
              </p>
              {paidCount === 0 && (
                <p className="mt-1 text-sm text-muted-foreground">
                  {t("Your bill appears here after the school sets up your course.")}
                </p>
              )}
            </>
          )}
        </a>}
      </div>

      <EmailNudge />

      {!(noCourse && !purchase.data?.pending) && <section id="pay-fees" className="space-y-3 rounded-3xl border bg-card p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <Receipt className="size-5 text-brand-olive" /> {t("Pay your fees")}
          </h2>
          <Link href="/billing" className="text-sm font-medium underline underline-offset-4">
            {t("See all bills")}
          </Link>
        </div>
        {invoices.isLoading ? (
          <p className="text-sm text-muted-foreground">…</p>
        ) : unpaid.length === 0 ? (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <CheckCircle2 className="size-4 text-green-600" /> {t("All paid. Nothing to pay right now.")}
            {paidCount > 0 && <span>· {paidCount} {t("paid bills")}</span>}
          </p>
        ) : (
          <ul className="divide-y rounded-2xl border">
            {unpaid.map((inv) => (
              <li key={inv.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <div>
                  <p className="font-medium">{inv.number || t("Bill")}</p>
                  <p className="text-xs text-muted-foreground">
                    {inv.paid_paise > 0
                      ? `${t("Paid")} ${formatPaise(inv.paid_paise)} ${t("of")} ${formatPaise(inv.total_paise)}`
                      : `${t("Total")} ${formatPaise(inv.total_paise)}`}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-semibold tabular-nums">{formatPaise(inv.balance_paise)}</span>
                  <button
                    type="button"
                    onClick={() => pay(inv)}
                    disabled={payLink.isPending}
                    className="inline-flex items-center gap-2 rounded-full bg-primary py-1.5 pl-4 pr-1.5 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-60"
                  >
                    <span>{t("Pay now")}</span>
                    <span className="inline-flex size-6 items-center justify-center rounded-full bg-accent text-accent-foreground">
                      <ArrowRight className="size-3.5" />
                    </span>
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
        {paying && (
          <DemoCheckout
            open={Boolean(paying)}
            onOpenChange={(open) => !open && setPaying(null)}
            invoiceId={paying.id}
            invoiceNumber={paying.number || "Bill"}
            amountPaise={paying.balance_paise}
            onPaid={() => {
              qc.invalidateQueries({ queryKey: ["invoices-home"] });
              qc.invalidateQueries({ queryKey: ["billing-invoices"] });
            }}
          />
        )}
      </section>}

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
