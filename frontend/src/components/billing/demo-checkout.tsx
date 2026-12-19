"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { CreditCard, Landmark, Lock, ShieldCheck, Smartphone } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

interface DemoPayResult {
  detail: string;
  gateway_payment_id: string;
  amount_paise: number;
  signature_prefix: string;
}

/**
 * Looks like a payment-gateway test checkout. Confirming it sends a correctly
 * signed "payment captured" event to our own Razorpay webhook, so the real
 * verification path runs (signature, duplicate guard, invoice update).
 */
export function DemoCheckout({
  open,
  onOpenChange,
  invoiceId,
  invoiceNumber,
  amountPaise,
  onPaid,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  invoiceId: string;
  invoiceNumber: string;
  amountPaise: number;
  onPaid: () => void;
}) {
  const [method, setMethod] = useState<"upi" | "card" | "netbanking">("upi");
  const [result, setResult] = useState<DemoPayResult | null>(null);

  const pay = useMutation<DemoPayResult, ApiError>({
    mutationFn: () =>
      apiFetch(`/api/billing/invoices/${invoiceId}/demo-pay`, {
        method: "POST",
        body: JSON.stringify({ amount_paise: amountPaise }),
      }),
    onSuccess: (data) => {
      setResult(data);
      onPaid();
      toast.success("Payment captured and verified");
    },
    onError: (err) => toast.error(err.message),
  });

  const tabs = [
    { id: "upi" as const, label: "UPI", Icon: Smartphone },
    { id: "card" as const, label: "Card", Icon: CreditCard },
    { id: "netbanking" as const, label: "Net banking", Icon: Landmark },
  ];

  return (
    <Dialog
      open={open}
      onOpenChange={(v) => {
        if (!v) setResult(null);
        onOpenChange(v);
      }}
    >
      <DialogContent className="max-w-md rounded-3xl">
        <DialogHeader>
          <DialogTitle>FirstGear · Test checkout</DialogTitle>
          <DialogDescription>
            Demo payment for invoice {invoiceNumber}. No real money moves.
          </DialogDescription>
        </DialogHeader>

        {result ? (
          <div className="space-y-3 text-sm">
            <div className="rounded-2xl bg-accent/40 p-4">
              <p className="font-semibold">Payment successful: {formatPaise(result.amount_paise)}</p>
              <p className="mt-1 text-xs text-muted-foreground">
                Gateway reference <span className="font-mono">{result.gateway_payment_id}</span>
              </p>
            </div>
            <div className="rounded-2xl border p-4 text-xs">
              <p className="flex items-center gap-1.5 font-semibold">
                <ShieldCheck className="size-4 text-brand-olive" />
                What just happened
              </p>
              <ol className="mt-2 list-decimal space-y-1 pl-4 text-muted-foreground">
                <li>The gateway sent a signed &quot;payment captured&quot; event to our webhook.</li>
                <li>
                  We checked its HMAC signature (starts with{" "}
                  <span className="font-mono">{result.signature_prefix}</span>).
                </li>
                <li>A repeat of the same payment id would be ignored.</li>
                <li>Only then was the invoice marked paid, and an audit entry written.</li>
              </ol>
            </div>
            <button
              type="button"
              onClick={() => onOpenChange(false)}
              className="w-full rounded-full bg-primary py-2.5 text-sm font-semibold text-primary-foreground"
            >
              Back to invoice
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="flex items-center justify-between rounded-2xl bg-muted px-4 py-3">
              <span className="text-sm text-muted-foreground">Amount to pay</span>
              <span className="text-xl font-semibold tabular-nums">{formatPaise(amountPaise)}</span>
            </div>
            <div className="grid grid-cols-3 gap-2">
              {tabs.map(({ id, label, Icon }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => setMethod(id)}
                  className={
                    method === id
                      ? "flex flex-col items-center gap-1 rounded-2xl bg-primary px-2 py-3 text-xs font-medium text-primary-foreground"
                      : "flex flex-col items-center gap-1 rounded-2xl border px-2 py-3 text-xs font-medium hover:bg-muted"
                  }
                >
                  <Icon className="size-4" />
                  {label}
                </button>
              ))}
            </div>
            <div className="rounded-2xl border p-4 text-sm text-muted-foreground">
              {method === "upi" && "Pay with any UPI app. In the demo we approve it for you."}
              {method === "card" && "Test card 4111 1111 1111 1111, any future date, any CVV."}
              {method === "netbanking" && "Choose a test bank. The demo approves instantly."}
            </div>
            <button
              type="button"
              disabled={pay.isPending}
              onClick={() => pay.mutate()}
              className="flex w-full items-center justify-center gap-2 rounded-full bg-accent py-3 text-sm font-semibold text-accent-foreground transition hover:brightness-95 disabled:opacity-60"
            >
              <Lock className="size-4" />
              {pay.isPending ? "Processing..." : `Pay ${formatPaise(amountPaise)}`}
            </button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
