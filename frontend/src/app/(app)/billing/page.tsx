"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Link2, QrCode, RotateCcw } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { formatPaise } from "@/lib/money";
import { StatusBadge } from "@/components/status-badge";
import { useT } from "@/lib/i18n";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { DemoCheckout } from "@/components/billing/demo-checkout";

interface InvoiceRow {
  id: string;
  number: string | null;
  learner_name: string;
  status: string;
  subtotal_paise: number;
  gst_paise: number;
  govt_fee_paise: number;
  total_paise: number;
  paid_paise: number;
  balance_paise: number;
  razorpay_link_url: string;
  created_at: string;
}

interface InvoiceDetail extends InvoiceRow {
  lines: {
    id: string;
    description: string;
    kind: string;
    quantity: number;
    unit_price_paise: number;
    gst_rate_bp: number;
  }[];
  payments: {
    id: string;
    amount_paise: number;
    method: string;
    reference: string;
    reversal_of: string | null;
    received_at: string;
  }[];
}

const METHOD_LABELS = { CASH: "Cash", UPI: "UPI", CARD: "Card" };

function BillingContent() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const isStaff = me?.role === "OWNER" || me?.role === "STAFF";
  const t = useT();
  const isOwner = me?.role === "OWNER";

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [payAmountRupees, setPayAmountRupees] = useState("");
  const [payMethod, setPayMethod] = useState<"CASH" | "UPI" | "CARD">("CASH");
  const [payRef, setPayRef] = useState("");
  const [upiUri, setUpiUri] = useState<string | null>(null);
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const demoStatus = useQuery<{ enabled: boolean }>({
    queryKey: ["demo-enabled"],
    queryFn: () => apiFetch<{ enabled: boolean }>("/api/auth/demo"),
    staleTime: 60_000,
  });
  const demoEnabled = demoStatus.data?.enabled === true;

  const invoicesQuery = useQuery<InvoiceRow[], ApiError>({
    queryKey: ["billing-invoices"],
    queryFn: () => apiFetch<InvoiceRow[]>("/api/billing/invoices"),
  });

  const detailQuery = useQuery<InvoiceDetail, ApiError>({
    queryKey: ["billing-invoice", selectedId],
    queryFn: () => apiFetch<InvoiceDetail>(`/api/billing/invoices/${selectedId}`),
    enabled: Boolean(selectedId),
  });

  const recordPayment = useMutation({
    mutationFn: () => {
      if (!selectedId) throw new Error("No invoice selected");
      const paise = Math.round(Number(payAmountRupees) * 100);
      return apiFetch(`/api/billing/invoices/${selectedId}/payments`, {
        method: "POST",
        body: JSON.stringify({
          amount_paise: paise,
          method: payMethod,
          reference: payRef.trim(),
        }),
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["billing-invoices"] });
      qc.invalidateQueries({ queryKey: ["billing-invoice", selectedId] });
      toast.success("Payment recorded");
      setPayAmountRupees("");
      setPayRef("");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const reversePayment = useMutation({
    mutationFn: (paymentId: string) =>
      apiFetch(`/api/billing/payments/${paymentId}/reverse`, {
        method: "POST",
        body: JSON.stringify({ reason: "Owner reversal" }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["billing-invoices"] });
      qc.invalidateQueries({ queryKey: ["billing-invoice", selectedId] });
      toast.success("Payment reversed");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const payLink = useMutation<{ razorpay_link_url: string }, ApiError, string>({
    mutationFn: (invoiceId) =>
      apiFetch(`/api/billing/invoices/${invoiceId}/pay-link`, { method: "POST" }),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ["billing-invoice", selectedId] });
      toast.success("Payment link ready");
      if (data.razorpay_link_url) {
        window.open(data.razorpay_link_url, "_blank", "noopener,noreferrer");
      }
    },
    onError: (err) => toast.error(err.message),
  });

  async function loadUpi(invoiceId: string) {
    try {
      const data = await apiFetch<{ upi_uri: string }>(
        `/api/billing/invoices/${invoiceId}/upi`
      );
      setUpiUri(data.upi_uri);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not load UPI link");
    }
  }

  function handleRecordSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    recordPayment.mutate();
  }

  const invoices = invoicesQuery.data ?? [];
  const detail = detailQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">{t("Fees")}</h1>
        <p className="text-sm text-muted-foreground">
          {t("Tap a bill to see details or pay.")}
        </p>
      </div>

      {invoicesQuery.isLoading ? (
        <Skeleton className="h-40 w-full rounded-3xl" />
      ) : invoices.length === 0 ? (
        <Card className="rounded-3xl">
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            {t("No bills yet.")}
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3" data-tour="invoices">
          {invoices.map((inv) => (
            <button
              key={inv.id}
              type="button"
              onClick={() => {
                setSelectedId(inv.id);
                setUpiUri(null);
              }}
              className="flex w-full flex-col gap-3 rounded-3xl border bg-card p-5 text-left transition-colors hover:border-foreground/30 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold">
                    {inv.number || t("Draft bill")}
                  </span>
                  <StatusBadge status={inv.status} />
                </div>
                <p className="text-xs text-muted-foreground">
                  {inv.learner_name} · {t("Paid")} {formatPaise(inv.paid_paise)} / {formatPaise(inv.total_paise)}
                </p>
              </div>
              <div className="flex items-center gap-4 sm:text-right">
                <div>
                  <p className="text-lg font-semibold tabular-nums">
                    {formatPaise(inv.balance_paise)}
                  </p>
                  <p className="text-[11px] uppercase tracking-wider text-muted-foreground">
                    {t("Still to pay")}
                  </p>
                </div>
                {inv.balance_paise > 0 && (
                  <span className="rounded-full bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground">
                    {isStaff ? t("Open") : t("Pay")}
                  </span>
                )}
              </div>
            </button>
          ))}
        </div>
      )}

      <Dialog
        open={Boolean(selectedId)}
        onOpenChange={(open) => {
          if (!open) setSelectedId(null);
        }}
      >
        <DialogContent className="max-h-[90vh] overflow-y-auto rounded-3xl sm:max-w-xl">
          <DialogHeader>
            <DialogTitle>{detail?.number || t("Bill details")}</DialogTitle>
          </DialogHeader>

          {!detail ? (
            <Skeleton className="h-40 w-full rounded-2xl" />
          ) : (
            <div className="space-y-5 text-sm">
              <div className="space-y-2 rounded-2xl border bg-background p-4">
                {detail.lines.map((line) => (
                  <div key={line.id} className="flex justify-between gap-2">
                    <span>
                      {line.description}{" "}
                      <span className="text-xs text-muted-foreground">
                        {line.kind === "GOVT_FEE"
                          ? "(RTO · 0% GST)"
                          : `(${line.gst_rate_bp / 100}% GST)`}
                      </span>
                    </span>
                    <span className="font-medium tabular-nums">
                      {formatPaise(line.unit_price_paise * line.quantity)}
                    </span>
                  </div>
                ))}
                <div className="space-y-1 border-t pt-2 text-xs text-muted-foreground">
                  <div className="flex justify-between">
                    <span>{t("School fee")}</span>
                    <span className="tabular-nums">
                      {formatPaise(detail.subtotal_paise)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span>{t("GST (tax)")}</span>
                    <span className="tabular-nums">
                      {formatPaise(detail.gst_paise)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span>{t("Government licence fee")}</span>
                    <span className="tabular-nums">
                      {formatPaise(detail.govt_fee_paise)}
                    </span>
                  </div>
                </div>
                <div className="flex justify-between border-t pt-2 text-base font-semibold">
                  <span>{t("Total")}</span>
                  <span className="tabular-nums">
                    {formatPaise(detail.total_paise)}
                  </span>
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                <a
                  href={`/api/billing/invoices/${detail.id}/pdf`}
                  className="inline-flex items-center gap-1.5 rounded-full border border-border px-4 py-1.5 font-medium hover:bg-muted"
                >
                  <FileText className="size-3.5" />
                  <span>{t("Download receipt")}</span>
                </a>
                <Button
                  size="sm"
                  variant="outline"
                  className="rounded-full"
                  onClick={() => loadUpi(detail.id)}
                >
                  <QrCode className="size-3.5" />
                  <span>{t("Pay by UPI QR")}</span>
                </Button>
                {detail.balance_paise > 0 && (
                  <>
                    <Button
                      size="sm"
                      className="rounded-full"
                      data-tour="pay-now"
                      disabled={payLink.isPending}
                      onClick={() =>
                        demoEnabled ? setCheckoutOpen(true) : payLink.mutate(detail.id)
                      }
                    >
                      <Link2 className="size-3.5" />
                      <span>{isStaff && !demoEnabled ? t("Send pay link") : t("Pay now")}</span>
                    </Button>
                    {demoEnabled && (
                      <DemoCheckout
                        open={checkoutOpen}
                        onOpenChange={setCheckoutOpen}
                        invoiceId={detail.id}
                        invoiceNumber={detail.number || "Draft"}
                        amountPaise={detail.balance_paise}
                        onPaid={() => {
                          qc.invalidateQueries({ queryKey: ["billing-invoices"] });
                          qc.invalidateQueries({ queryKey: ["billing-invoice", selectedId] });
                        }}
                      />
                    )}
                  </>
                )}
              </div>

              {upiUri && (
                <div className="space-y-1.5 rounded-2xl bg-accent/35 p-3 text-xs">
                  <p className="font-semibold">UPI Counter URI</p>
                  <p className="break-all font-mono">{upiUri}</p>
                  <div className="flex gap-2 pt-1">
                    <a
                      href={upiUri}
                      className="rounded-full bg-primary px-3 py-1 text-primary-foreground"
                    >
                      Open UPI app
                    </a>
                    <button
                      type="button"
                      className="rounded-full border px-3 py-1"
                      onClick={() => {
                        navigator.clipboard?.writeText(upiUri);
                        toast.success("UPI URI copied");
                      }}
                    >
                      Copy
                    </button>
                  </div>
                </div>
              )}

              {isStaff && (
                <Card className="rounded-2xl">
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm">
                      Record cash / UPI payment
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <form onSubmit={handleRecordSubmit} className="space-y-2.5">
                      <div className="grid grid-cols-2 gap-2">
                        <div className="space-y-1">
                          <Label className="text-xs">Amount (₹)</Label>
                          <Input
                            type="number"
                            min="1"
                            step="0.01"
                            required
                            value={payAmountRupees}
                            onChange={(e) => setPayAmountRupees(e.target.value)}
                            className="rounded-xl"
                          />
                        </div>
                        <div className="space-y-1">
                          <Label className="text-xs">Method</Label>
                          <Select
                            value={payMethod}
                            items={METHOD_LABELS}
                            onValueChange={(v) => {
                              if (v === "CASH" || v === "UPI" || v === "CARD") {
                                setPayMethod(v);
                              }
                            }}
                          >
                            <SelectTrigger className="w-full rounded-xl">
                              <SelectValue placeholder="Method" />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="CASH">Cash</SelectItem>
                              <SelectItem value="UPI">UPI</SelectItem>
                              <SelectItem value="CARD">Card</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>
                      <Input
                        placeholder="UTR / receipt reference (optional)"
                        value={payRef}
                        onChange={(e) => setPayRef(e.target.value)}
                        className="rounded-xl"
                      />
                      <Button
                        type="submit"
                        size="sm"
                        className="rounded-full"
                        disabled={recordPayment.isPending}
                      >
                        Record payment
                      </Button>
                    </form>
                  </CardContent>
                </Card>
              )}

              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  {t("Payments made")}
                </p>
                {detail.payments.length === 0 ? (
                  <p className="text-xs text-muted-foreground">{t("No payments yet.")}</p>
                ) : (
                  <ul className="space-y-2">
                    {detail.payments.map((p) => (
                      <li
                        key={p.id}
                        className="flex items-center justify-between rounded-xl border px-3 py-2 text-xs"
                      >
                        <div>
                          <p className="font-medium tabular-nums">
                            {formatPaise(p.amount_paise)} · {p.method}
                          </p>
                          <p className="text-muted-foreground">
                            {p.reference || "—"}
                          </p>
                        </div>
                        {isOwner && p.amount_paise > 0 && !p.reversal_of && (
                          <Button
                            size="sm"
                            variant="ghost"
                            className="rounded-full text-destructive"
                            disabled={reversePayment.isPending}
                            onClick={() => reversePayment.mutate(p.id)}
                          >
                            <RotateCcw className="size-3.5" />
                            <span>Reverse</span>
                          </Button>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function BillingPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "LEARNER", "PARENT"]}>
      <BillingContent />
    </RequireRole>
  );
}
