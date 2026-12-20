"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { Check, Minus, Plus } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { useT } from "@/lib/i18n";
import { formatPaise } from "@/lib/money";
import { cn } from "@/lib/utils";
import { DemoCheckout } from "@/components/billing/demo-checkout";
import { Skeleton } from "@/components/ui/skeleton";
import {
  PURCHASE_KEY,
  type PendingPurchase,
  type PurchaseOption,
  type PurchaseState,
} from "./purchase-types";

type Plan = "FULL" | "TWO_PART";

function totalFor(o: PurchaseOption, hours: number): number | null {
  if (o.pricing === "PER_LESSON") {
    if (o.per_hour_paise == null) return null;
    return Math.round((hours * o.per_hour_paise * (10000 + o.gst_rate_bp)) / 10000);
  }
  return o.total_with_gst_paise;
}

function usePayment(onPaid: () => void) {
  const t = useT();
  const demo = useQuery<{ enabled: boolean }>({
    queryKey: ["demo-enabled"],
    queryFn: () => apiFetch<{ enabled: boolean }>("/api/auth/demo"),
    staleTime: 60_000,
  });
  const [paying, setPaying] = useState<PendingPurchase | null>(null);
  const link = useMutation<{ razorpay_link_url: string }, ApiError, string>({
    mutationFn: (id) => apiFetch(`/api/billing/invoices/${id}/pay-link`, { method: "POST" }),
    onSuccess: (d) => {
      if (d.razorpay_link_url) window.location.href = d.razorpay_link_url;
    },
    onError: (err) => toast.error(err.message),
  });
  function open(p: PendingPurchase) {
    if (demo.data?.enabled === true) setPaying(p);
    else link.mutate(p.invoice_id);
  }
  const dialog = paying ? (
    <DemoCheckout
      open
      onOpenChange={(o) => !o && setPaying(null)}
      invoiceId={paying.invoice_id}
      invoiceNumber={paying.invoice_number}
      amountPaise={paying.due_now_paise}
      onPaid={() => {
        setPaying(null);
        toast.success(t("Payment received. Your course is active."));
        onPaid();
      }}
    />
  ) : null;
  return { open, dialog, busy: link.isPending };
}

function PayButton({ amount, onClick, disabled }: { amount: number; onClick: () => void; disabled?: boolean }) {
  const t = useT();
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className="inline-flex h-11 w-full items-center justify-center rounded-full bg-primary px-6 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-60 sm:w-auto"
    >
      {t("Pay")} {formatPaise(amount)} {t("now")}
    </button>
  );
}

/**
 * The learner picks a course, picks how to pay, and pays: all by themselves.
 * Also shows "Finish your payment" when a bill was made but not paid yet.
 */
export function ChooseCourseCard({
  requested = "",
  onPaid,
}: {
  requested?: string;
  /** Tells the page a payment went through, so it keeps this card on screen for the success state. */
  onPaid?: () => void;
}) {
  const t = useT();
  const qc = useQueryClient();
  const { data: me } = useMe();
  const [courseId, setCourseId] = useState("");
  const [hours, setHours] = useState(10);
  const [plan, setPlan] = useState<Plan>("FULL");
  const [done, setDone] = useState(false);
  const [sentFor, setSentFor] = useState<string | null>(requested || null);

  const state = useQuery<PurchaseState, ApiError>({
    queryKey: PURCHASE_KEY,
    queryFn: () => apiFetch<PurchaseState>("/api/learners/me/purchase"),
  });

  function refresh() {
    for (const key of ["learner-progress", "learner-purchase", "invoices-home", "billing-invoices", "me"]) {
      qc.invalidateQueries({ queryKey: [key] });
    }
    qc.invalidateQueries({ queryKey: ["billing"] });
  }
  const payment = usePayment(() => {
    setDone(true);
    onPaid?.();
    refresh();
  });

  const options = [...(state.data?.options ?? [])].sort(
    (a, b) =>
      Number(a.pricing === "PER_LESSON") - Number(b.pricing === "PER_LESSON") ||
      (a.total_with_gst_paise ?? 0) - (b.total_with_gst_paise ?? 0)
  );
  const chosen = options.find((o) => o.course_id === courseId) ?? null;
  const total = chosen ? totalFor(chosen, hours) : null;
  const firstPart = total != null ? Math.round(total / 2) : null;
  const dueNow = total == null ? null : plan === "FULL" ? total : firstPart;

  const buy = useMutation<{ pending: PendingPurchase }, ApiError>({
    mutationFn: () =>
      apiFetch("/api/learners/me/purchase", {
        method: "POST",
        body: JSON.stringify({
          course_id: courseId,
          plan: chosen?.pricing === "PER_LESSON" ? "FULL" : plan,
          ...(chosen?.pricing === "PER_LESSON" ? { hours } : {}),
        }),
      }),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: PURCHASE_KEY });
      payment.open(d.pending);
    },
    onError: (err) => toast.error(err.message),
  });

  const cancel = useMutation<unknown, ApiError>({
    mutationFn: () => apiFetch("/api/learners/me/purchase/cancel", { method: "POST" }),
    onSuccess: () => {
      toast.success(t("Your choice was cancelled. Pick again."));
      refresh();
    },
    onError: (err) => toast.error(err.message || t("This could not be cancelled. Please ask the school desk.")),
  });

  const ask = useMutation({
    mutationFn: (o: PurchaseOption) =>
      apiFetch("/api/crm/public/enquiry", {
        method: "POST",
        body: JSON.stringify({
          name: [me?.first_name, me?.last_name].filter(Boolean).join(" ") || me?.username,
          phone: me?.phone ?? "",
          course_id: o.course_id,
          consent: true,
          consent_version: "v1",
          website: "",
          src: "app",
        }),
      }),
    onSuccess: (_d, o) => setSentFor(o.name),
    onError: (err: ApiError) => toast.error(err.message),
  });

  if (done) {
    return (
      <div className="space-y-3 rounded-3xl bg-accent/40 p-5 text-sm">
        <p className="flex items-center gap-2 text-base font-semibold">
          <Check className="size-5" /> {t("Payment received. Your course is active.")}
        </p>
        <Link
          href="/schedule"
          className="inline-flex h-11 items-center rounded-full bg-primary px-6 text-sm font-semibold text-primary-foreground hover:bg-primary/90"
        >
          {t("Book your first lesson")}
        </Link>
        {payment.dialog}
      </div>
    );
  }

  if (state.isLoading) return <Skeleton className="h-40 w-full rounded-3xl" />;
  if (state.isError) {
    return <p className="text-sm text-destructive">{state.error.message}</p>;
  }

  const pending = state.data?.pending ?? null;
  if (pending) {
    return (
      <div className="space-y-4 rounded-3xl border bg-card p-5 sm:p-6">
        <div>
          <h3 className="text-lg font-semibold">{t("Finish your payment")}</h3>
          <p className="text-sm text-muted-foreground">
            {pending.course_name} ·{" "}
            {pending.plan === "FULL" ? t("Pay in full") : t("Pay in two parts")}
          </p>
        </div>
        <div className="grid gap-2 text-sm sm:grid-cols-2">
          <div className="rounded-2xl bg-muted px-4 py-3">
            <p className="text-xs text-muted-foreground">{t("Total with GST")}</p>
            <p className="text-lg font-semibold tabular-nums">{formatPaise(pending.total_paise)}</p>
          </div>
          <div className="rounded-2xl bg-accent px-4 py-3 text-accent-foreground">
            <p className="text-xs opacity-80">{t("Due now")}</p>
            <p className="text-lg font-semibold tabular-nums">{formatPaise(pending.due_now_paise)}</p>
          </div>
        </div>
        {pending.instalments.length > 0 && (
          <ul className="divide-y rounded-2xl border text-sm">
            {[...pending.instalments].sort((a, b) => Number(b.due_stage === "ON_JOINING") - Number(a.due_stage === "ON_JOINING")).map((i) => (
              <li key={i.label} className="flex items-center justify-between gap-3 px-4 py-2.5">
                <span className="flex items-center gap-2">
                  {i.is_paid ? (
                    <Check className="size-4 text-green-600" />
                  ) : (
                    <span className="size-4 rounded-full border" />
                  )}
                  {i.label}
                </span>
                <span className="font-medium tabular-nums">{formatPaise(i.amount_paise)}</span>
              </li>
            ))}
          </ul>
        )}
        <div className="flex flex-wrap items-center gap-3">
          <PayButton
            amount={pending.due_now_paise}
            disabled={payment.busy}
            onClick={() => payment.open(pending)}
          />
          <button
            type="button"
            disabled={cancel.isPending}
            onClick={() => {
              if (window.confirm(t("Change your choice? This bill will be cancelled."))) cancel.mutate();
            }}
            className="text-sm font-medium text-muted-foreground underline underline-offset-4 hover:text-foreground"
          >
            {t("Change my choice")}
          </button>
        </div>
        {payment.dialog}
      </div>
    );
  }

  if (sentFor) {
    return (
      <div className="rounded-2xl bg-accent/40 p-4 text-sm">
        <p className="flex items-center gap-2 font-medium">
          <Check className="size-4" /> {t("Request sent for")} {sentFor}
        </p>
        <p className="mt-1 text-muted-foreground">
          {t("The school will call you to start the course and fix your free trial. Once your course is added, you can book times here.")}
        </p>
        <button
          type="button"
          onClick={() => setSentFor(null)}
          className="mt-3 text-sm font-medium underline underline-offset-4"
        >
          {t("Choose and pay myself instead")}
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 rounded-3xl border bg-card p-5 sm:p-6">
      <section className="space-y-3">
        <h3 className="text-base font-semibold">1. {t("Choose your course")}</h3>
        <div className="grid gap-2 sm:grid-cols-2">
          {options.map((o) => {
            const on = o.course_id === courseId;
            const tot = totalFor(o, hours);
            return (
              <button
                key={o.course_id}
                type="button"
                aria-pressed={on}
                onClick={() => setCourseId(o.course_id)}
                className={cn(
                  "rounded-2xl border p-4 text-left transition-colors",
                  on ? "border-primary bg-primary/5 ring-2 ring-primary" : "hover:border-foreground/40"
                )}
              >
                <p className="text-sm font-semibold">{o.name}</p>
                <p className="text-xs text-muted-foreground">
                  {o.vehicle_type === "SCOOTER" ? t("Scooter") : t("Car")}
                  {o.pricing === "PER_COURSE" && o.hours ? ` · ${o.hours} ${t("hours")}` : ""}
                </p>
                <p className="mt-2 text-sm font-semibold tabular-nums">
                  {o.pricing === "PER_LESSON" && o.per_hour_paise != null
                    ? `${formatPaise(Math.round((o.per_hour_paise * (10000 + o.gst_rate_bp)) / 10000))} ${t("per hour with GST")}`
                    : tot != null
                      ? `${formatPaise(tot)} ${t("with GST")}`
                      : ""}
                </p>
              </button>
            );
          })}
        </div>
        {chosen?.pricing === "PER_LESSON" && (
          <div className="flex flex-wrap items-center gap-3 rounded-2xl bg-muted px-4 py-3 text-sm">
            <span className="font-medium">{t("How many hours?")}</span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                aria-label={t("Fewer hours")}
                disabled={hours <= 1}
                onClick={() => setHours((h) => Math.max(1, h - 1))}
                className="inline-flex size-8 items-center justify-center rounded-full border bg-background disabled:opacity-40"
              >
                <Minus className="size-4" />
              </button>
              <span className="w-8 text-center font-semibold tabular-nums">{hours}</span>
              <button
                type="button"
                aria-label={t("More hours")}
                disabled={hours >= 40}
                onClick={() => setHours((h) => Math.min(40, h + 1))}
                className="inline-flex size-8 items-center justify-center rounded-full border bg-background disabled:opacity-40"
              >
                <Plus className="size-4" />
              </button>
            </div>
            {total != null && (
              <span className="ml-auto font-semibold tabular-nums">
                {formatPaise(total)} {t("with GST")}
              </span>
            )}
          </div>
        )}
      </section>

      {chosen && total != null && firstPart != null && (
        <section className="space-y-3">
          <h3 className="text-base font-semibold">2. {t("How do you want to pay?")}</h3>
          <div className="grid gap-2 sm:grid-cols-2" role="radiogroup">
            {(
              [
                {
                  id: "FULL" as const,
                  title: t("Pay in full"),
                  amount: formatPaise(total),
                  note: t("Start learning as soon as you pay"),
                },
                {
                  id: "TWO_PART" as const,
                  title: t("Pay in two parts"),
                  amount: `${t("about")} ${formatPaise(firstPart)} ${t("now")}`,
                  note: `${t("Rest before your licence test")} (${formatPaise(total - firstPart)})`,
                },
              ]
            )
              // Per-hour courses are paid in one go.
              .filter((p) => p.id === "FULL" || chosen.pricing !== "PER_LESSON")
              .map((p) => (
              <button
                key={p.id}
                type="button"
                role="radio"
                aria-checked={plan === p.id}
                onClick={() => setPlan(p.id)}
                className={cn(
                  "rounded-2xl border p-4 text-left transition-colors",
                  plan === p.id ? "border-primary bg-primary/5 ring-2 ring-primary" : "hover:border-foreground/40"
                )}
              >
                <p className="text-sm font-semibold">{p.title}</p>
                <p className="mt-1 text-lg font-semibold tabular-nums">{p.amount}</p>
                <p className="text-xs text-muted-foreground">{p.note}</p>
              </button>
            ))}
          </div>
        </section>
      )}

      <section className="space-y-3">
        {chosen && dueNow != null && total != null ? (
          <>
            <h3 className="text-base font-semibold">3. {t("Pay")}</h3>
            <p className="text-sm text-muted-foreground">
              {chosen.name} · {t("Total")} {formatPaise(total)} {t("with GST")}
              {plan === "TWO_PART" ? ` · ${t("rest before your licence test")}` : ""}
            </p>
            <PayButton amount={dueNow} disabled={buy.isPending} onClick={() => buy.mutate()} />
          </>
        ) : (
          <p className="text-sm text-muted-foreground">{t("Pick a course to see what to pay.")}</p>
        )}
        <div>
          <button
            type="button"
            disabled={ask.isPending || !chosen || !me?.phone}
            onClick={() => chosen && ask.mutate(chosen)}
            className="text-sm text-muted-foreground underline underline-offset-4 hover:text-foreground disabled:opacity-50"
          >
            {t("Not sure yet? Ask the school to call me")}
          </button>
        </div>
      </section>
      {payment.dialog}
    </div>
  );
}
