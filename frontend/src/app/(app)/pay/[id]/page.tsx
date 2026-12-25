"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Check, CreditCard, FileText, Landmark, Lock, Smartphone } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { useT } from "@/lib/i18n";
import { formatPaise } from "@/lib/money";
import { openRazorpay, PaymentClosed, type RazorpayOrder } from "@/lib/razorpay";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { RazorpaySetup } from "@/components/billing/razorpay-setup";

interface Checkout {
  provider: "razorpay" | "demo" | "desk";
  test_mode: boolean;
  due_now_paise: number;
  balance_paise: number;
  invoice: {
    id: string;
    number: string | null;
    learner_name: string;
    gst_paise: number;
    govt_fee_paise: number;
    subtotal_paise: number;
    total_paise: number;
    paid_paise: number;
    lines: { id: string; description: string; quantity: number; unit_price_paise: number }[];
  };
}

type Outcome = { kind: "paid" | "refund" | "waiting"; amount: number; reference: string };

const METHODS = [
  { id: "upi", label: "UPI", Icon: Smartphone, fields: [["UPI ID", "success@razorpay"]] },
  {
    id: "card",
    label: "Card",
    Icon: CreditCard,
    fields: [
      ["Card number", "4100 2800 0000 1007"],
      ["Expiry", "12/30"],
      ["CVV", "123"],
    ],
  },
  { id: "bank", label: "Net banking", Icon: Landmark, fields: [["Bank", "Test Bank of India"]] },
] as const;

function Row({ label, value, strong }: { label: string; value: string; strong?: boolean }) {
  return (
    <div className={cn("flex justify-between gap-4", strong ? "text-base font-semibold" : "text-muted-foreground")}>
      <dt>{label}</dt>
      <dd className="tabular-nums">{value}</dd>
    </div>
  );
}

function PayContent() {
  const t = useT();
  const qc = useQueryClient();
  const { id } = useParams<{ id: string }>();
  const fromHome = useSearchParams().get("from") === "home";
  const backHref = fromHome ? "/dashboard" : "/billing";

  const [method, setMethod] = useState<(typeof METHODS)[number]["id"]>("upi");
  const [payAll, setPayAll] = useState(false);
  const [declined, setDeclined] = useState(false);
  const [outcome, setOutcome] = useState<Outcome | null>(null);

  const url = `/api/billing/invoices/${id}`;
  const checkout = useQuery<Checkout, ApiError>({
    queryKey: ["checkout", id],
    queryFn: () => apiFetch<Checkout>(`${url}/checkout`),
  });
  const data = checkout.data;
  const amount = data ? (payAll ? data.balance_paise : data.due_now_paise) : 0;

  const pay = useMutation<Outcome, Error>({
    mutationFn: async () => {
      const body = JSON.stringify({ amount_paise: amount });
      if (data?.provider === "demo") {
        const res = await apiFetch<{ gateway_payment_id: string }>(`${url}/demo-pay`, { method: "POST", body });
        return { kind: "paid", amount, reference: res.gateway_payment_id };
      }
      const order = await apiFetch<RazorpayOrder>(`${url}/checkout`, { method: "POST", body });
      const reply = await openRazorpay(order, data?.invoice.number ?? "");
      const res = await apiFetch<{ recorded: boolean; needs_refund: boolean }>(`${url}/checkout/verify`, {
        method: "POST",
        body: JSON.stringify(reply),
      });
      return { kind: res.recorded ? "paid" : res.needs_refund ? "refund" : "waiting", amount, reference: reply.razorpay_payment_id };
    },
    onMutate: () => setDeclined(false),
    onSuccess: (result) => {
      setOutcome(result);
      // Fees, lessons and the home screen all change once money is in.
      qc.invalidateQueries({ predicate: (q) => q.queryKey[0] !== "checkout" });
    },
  });

  if (checkout.isLoading) return <Skeleton className="mx-auto h-96 w-full max-w-4xl rounded-3xl" />;
  if (checkout.isError || !data) {
    return (
      <div className="mx-auto max-w-md space-y-4 py-16 text-center">
        <p>{checkout.error?.message}</p>
        <Button nativeButton={false} render={<Link href={backHref} />}>{t("Go back")}</Button>
      </div>
    );
  }

  const { invoice } = data;

  if (outcome) {
    return (
      <div className="mx-auto max-w-md space-y-6 py-10 text-center" role="status">
        <span className="mx-auto inline-flex size-14 items-center justify-center rounded-full bg-accent text-accent-foreground">
          <Check className="size-7" />
        </span>
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold tracking-tight">
            {outcome.kind === "paid" ? t("Payment received") : outcome.kind === "refund" ? t("This bill was already paid") : t("Your bank is confirming the payment")}
          </h1>
          <p className="text-3xl font-semibold tabular-nums">{formatPaise(outcome.amount)}</p>
          <p className="text-sm text-muted-foreground">
            {outcome.kind === "paid"
              ? t("Your receipt is ready.")
              : outcome.kind === "refund"
              ? t("You paid twice. The school has been told to refund this payment.")
              : t("This can take a few minutes. Your bill updates by itself; don't pay again.")}
          </p>
        </div>
        <p className="break-all text-xs text-muted-foreground">
          {t("Payment reference")}: {outcome.reference}
        </p>
        <div className="flex flex-wrap justify-center gap-2">
          <Button nativeButton={false} className="rounded-full" render={<Link href="/schedule" />}>{t("Go to lessons")}</Button>
          <Button nativeButton={false} variant="outline" className="rounded-full" render={<a href={`${url}/pdf`} />}>
            <FileText className="size-4" /> {t("Download receipt")}
          </Button>
        </div>
      </div>
    );
  }

  const chosen = METHODS.find((m) => m.id === method)!;
  const hasParts = data.due_now_paise < data.balance_paise;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link href={backHref} className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground hover:text-foreground">
        <ArrowLeft className="size-4" /> {t("Back")}
      </Link>
      <h1 className="text-3xl font-semibold tracking-tight">{t("Pay your fees")}</h1>

      {data.provider === "demo" && (
        <p className="rounded-2xl bg-accent px-4 py-3 text-sm text-accent-foreground">
          <strong>{t("This is a demo payment page.")}</strong>{" "}
          {t("No money moves and no real card is needed. The bill, receipt and course update exactly as they would for real.")}
        </p>
      )}
      {data.provider === "razorpay" && data.test_mode && (
        <p className="rounded-2xl bg-accent px-4 py-3 text-sm text-accent-foreground">
          <strong>{t("Razorpay test mode.")}</strong> {t("Use a Razorpay test card or success@razorpay. No money moves.")}
        </p>
      )}

      <div className="grid items-start gap-6 md:grid-cols-[1fr_20rem]">
        <section className="order-2 space-y-5 rounded-3xl border bg-card p-5 sm:p-6 md:order-1">
          {data.balance_paise <= 0 ? (
            <p className="flex items-center gap-2 font-medium">
              <Check className="size-5 text-brand-olive" /> {t("This bill is fully paid.")}
            </p>
          ) : data.provider === "desk" ? (
            <div className="space-y-2 text-sm">
              <h2 className="text-lg font-semibold">{t("Pay at the school desk")}</h2>
              <p className="text-muted-foreground">
                {t("Online payment isn't switched on yet. Pay by cash or UPI at the desk and staff will record it here.")}
              </p>
            </div>
          ) : (
            <form
              className="space-y-5"
              onSubmit={(e) => {
                e.preventDefault();
                pay.mutate();
              }}
            >
              {hasParts && (
                <fieldset className="space-y-2">
                  <legend className="mb-2 font-semibold">{t("How much do you want to pay?")}</legend>
                  {[
                    { all: false, label: t("This part only"), paise: data.due_now_paise },
                    { all: true, label: t("Everything left"), paise: data.balance_paise },
                  ].map((o) => (
                    <label
                      key={String(o.all)}
                      className={cn(
                        "flex cursor-pointer items-center gap-3 rounded-2xl border px-4 py-3 text-sm",
                        payAll === o.all && "border-primary bg-muted"
                      )}
                    >
                      <input type="radio" name="amount" checked={payAll === o.all} onChange={() => setPayAll(o.all)} className="accent-current" />
                      <span className="flex-1">{o.label}</span>
                      <span className="font-semibold tabular-nums">{formatPaise(o.paise)}</span>
                    </label>
                  ))}
                </fieldset>
              )}

              {data.provider === "demo" && (
                <fieldset className="space-y-3">
                  <legend className="mb-2 font-semibold">{t("Pay with")}</legend>
                  <div className="grid grid-cols-3 gap-2">
                    {METHODS.map(({ id: mid, label, Icon }) => (
                      <label
                        key={mid}
                        className={cn(
                          "flex cursor-pointer flex-col items-center gap-1.5 rounded-2xl border px-2 py-3 text-center text-xs font-medium has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring",
                          method === mid ? "border-primary bg-primary text-primary-foreground" : "hover:bg-muted"
                        )}
                      >
                        <input type="radio" name="method" className="sr-only" checked={method === mid} onChange={() => setMethod(mid)} />
                        <Icon className="size-5" />
                        {t(label)}
                      </label>
                    ))}
                  </div>
                  <dl className="space-y-2 rounded-2xl bg-muted p-4 text-sm">
                    {chosen.fields.map(([label, value]) => (
                      <div key={label} className="flex justify-between gap-4">
                        <dt className="text-muted-foreground">{t(label)}</dt>
                        <dd className="font-medium tabular-nums">{value}</dd>
                      </div>
                    ))}
                    <p className="pt-1 text-xs text-muted-foreground">{t("Filled in for you with test details.")}</p>
                  </dl>
                </fieldset>
              )}

              {(declined || (pay.isError && !(pay.error instanceof PaymentClosed))) && (
                <p role="alert" className="rounded-2xl bg-destructive/10 px-4 py-3 text-sm text-destructive">
                  {declined
                    ? t("Payment failed. The bank declined it and nothing was charged. Try again or use another way to pay.")
                    : pay.error?.message}
                </p>
              )}
              {pay.error instanceof PaymentClosed && (
                <p className="text-sm text-muted-foreground">{t("You closed the payment window. Nothing was charged.")}</p>
              )}

              <Button type="submit" disabled={pay.isPending} className="h-12 w-full rounded-full text-base">
                <Lock className="size-4" />
                {pay.isPending ? t("Processing…") : `${t("Pay")} ${formatPaise(amount)}`}
              </Button>
              {data.provider === "demo" && (
                <button
                  type="button"
                  onClick={() => setDeclined(true)}
                  className="w-full text-center text-sm text-muted-foreground underline underline-offset-4 hover:text-foreground"
                >
                  {t("See what a failed payment looks like")}
                </button>
              )}
            </form>
          )}
        </section>

        <aside className="order-1 space-y-4 rounded-3xl border bg-card p-5 md:order-2">
          <div>
            <p className="font-semibold">{invoice.learner_name}</p>
            <p className="text-sm text-muted-foreground">
              {t("Bill")} {invoice.number}
            </p>
          </div>
          <ul className="space-y-1 text-sm">
            {invoice.lines.map((l) => (
              <li key={l.id}>
                {l.description}
                {l.quantity > 1 && ` × ${l.quantity}`}
              </li>
            ))}
          </ul>
          <dl className="space-y-1.5 border-t pt-4 text-sm">
            <Row label={t("School fee")} value={formatPaise(invoice.subtotal_paise)} />
            <Row label={t("GST (tax)")} value={formatPaise(invoice.gst_paise)} />
            {invoice.govt_fee_paise > 0 && <Row label={t("Government licence fee")} value={formatPaise(invoice.govt_fee_paise)} />}
            <Row label={t("Total")} value={formatPaise(invoice.total_paise)} />
            {invoice.paid_paise > 0 && <Row label={t("Already paid")} value={formatPaise(invoice.paid_paise)} />}
            <div className="border-t pt-2">
              <Row strong label={t("Left to pay")} value={formatPaise(data.balance_paise)} />
            </div>
          </dl>
        </aside>
      </div>

      {data.provider === "demo" && <RazorpaySetup />}
    </div>
  );
}

export default function PayPage() {
  return (
    <RequireRole roles={["LEARNER", "PARENT", "STAFF", "OWNER"]}>
      <PayContent />
    </RequireRole>
  );
}
