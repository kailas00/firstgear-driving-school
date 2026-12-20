"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText, Link2, QrCode, RotateCcw } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { formatPaise } from "@/lib/money";
import { cn } from "@/lib/utils";
import { StatusBadge } from "@/components/status-badge";
import { useT } from "@/lib/i18n";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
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
    received_by_name?: string | null;
    received_at: string;
  }[];
}

const METHOD_LABELS = { CASH: "Cash", UPI: "UPI", CARD: "Card" };
const ONLINE_LABELS: Record<string, string> = { RAZORPAY: "Paid online" };

type FeeFilter = "due" | "paid" | "all";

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
  const [feeFilter, setFeeFilter] = useState<FeeFilter>("due");
  const [search, setSearch] = useState("");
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
    queryFn: () =>
      apiFetch<InvoiceDetail>(`/api/billing/invoices/${selectedId}`),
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

  const [undoTarget, setUndoTarget] = useState<{ id: string; label: string } | null>(null);
  const [undoReason, setUndoReason] = useState("");
  const reversePayment = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      apiFetch(`/api/billing/payments/${id}/reverse`, {
        method: "POST",
        body: JSON.stringify({ reason: reason.trim() || "Owner undo" }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["billing-invoices"] });
      qc.invalidateQueries({ queryKey: ["billing-invoice", selectedId] });
      setUndoTarget(null);
      setUndoReason("");
      toast.success("Payment undone. The bill is open again.");
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const payLink = useMutation<{ razorpay_link_url: string }, ApiError, string>({
    mutationFn: (invoiceId) =>
      apiFetch(`/api/billing/invoices/${invoiceId}/pay-link`, {
        method: "POST",
      }),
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
        `/api/billing/invoices/${invoiceId}/upi`,
      );
      setUpiUri(data.upi_uri);
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Could not load UPI link",
      );
    }
  }

  function handleRecordSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    recordPayment.mutate();
  }

  const invoices = invoicesQuery.data ?? [];
  const detail = detailQuery.data;
  const live = invoices.filter(
    (i) => i.status !== "DRAFT" && i.status !== "VOID",
  );
  const toCollect = live.reduce((s, i) => s + Math.max(0, i.balance_paise), 0);
  const collected = live.reduce((s, i) => s + i.paid_paise, 0);
  const counts: Record<FeeFilter, number> = {
    due: live.filter((i) => i.balance_paise > 0).length,
    paid: live.filter((i) => i.balance_paise <= 0).length,
    all: invoices.length,
  };
  const q = search.trim().toLowerCase();
  const shown = invoices
    .filter((i) =>
      !isStaff
        ? true
        : feeFilter === "due"
        ? i.balance_paise > 0 && i.status !== "VOID"
        : feeFilter === "paid"
          ? i.balance_paise <= 0 && i.status !== "DRAFT"
          : true,
    )
    .filter(
      (i) =>
        !q ||
        i.learner_name.toLowerCase().includes(q) ||
        (i.number ?? "").toLowerCase().includes(q),
    )
    .sort((a, b) => b.balance_paise - a.balance_paise);

  function openBill(inv: InvoiceRow) {
    setSelectedId(inv.id);
    setUpiUri(null);
    setPayAmountRupees(
      inv.balance_paise > 0 ? String(inv.balance_paise / 100) : "",
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">{t("Fees")}</h1>
          <p className="text-sm text-muted-foreground">
            {isStaff
              ? t("Who still owes money, and a quick way to take a payment.")
              : t("Tap a bill to see details or pay.")}
          </p>
        </div>
        {isStaff && (
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t("Search name or bill number")}
            className="w-full max-w-xs rounded-full"
          />
        )}
      </div>

      {isStaff && !invoicesQuery.isLoading && (
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-3xl bg-primary p-5 text-primary-foreground">
            <p className="text-xs uppercase tracking-wider opacity-70">
              {t("Still to collect")}
            </p>
            <p className="mt-1 text-2xl font-semibold tabular-nums">
              {formatPaise(toCollect)}
            </p>
            <p className="text-xs opacity-70">
              {counts.due} {t("bills not fully paid")}
            </p>
          </div>
          <div className="rounded-3xl border bg-card p-5">
            <p className="text-xs uppercase tracking-wider text-muted-foreground">
              {t("Collected so far")}
            </p>
            <p className="mt-1 text-2xl font-semibold tabular-nums">
              {formatPaise(collected)}
            </p>
            <p className="text-xs text-muted-foreground">
              {counts.paid} {t("bills fully paid")}
            </p>
          </div>
          <div className="rounded-3xl border bg-card p-5">
            <p className="text-xs uppercase tracking-wider text-muted-foreground">
              {t("How to take a payment")}
            </p>
            <p className="mt-1 text-sm">
              {t(
                "Press Take payment on a bill, enter the amount and how they paid (cash or UPI). The receipt is made for you.",
              )}
            </p>
          </div>
        </div>
      )}

      {isStaff && (
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["due", t("Not paid yet")],
              ["paid", t("Paid")],
              ["all", t("All bills")],
            ] as [FeeFilter, string][]
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setFeeFilter(key)}
              className={cn(
                "inline-flex items-center gap-2 rounded-full border px-4 py-1.5 text-sm font-medium",
                feeFilter === key
                  ? "border-primary bg-primary text-primary-foreground"
                  : "bg-card hover:bg-muted",
              )}
            >
              {label}
              <span
                className={cn(
                  "rounded-full px-1.5 text-xs tabular-nums",
                  feeFilter === key
                    ? "bg-accent text-accent-foreground"
                    : "bg-muted",
                )}
              >
                {counts[key]}
              </span>
            </button>
          ))}
        </div>
      )}

      {invoicesQuery.isLoading ? (
        <Skeleton className="h-40 w-full rounded-3xl" />
      ) : shown.length === 0 ? (
        <Card className="rounded-3xl">
          <CardContent className="space-y-1.5 py-10 text-center text-sm text-muted-foreground">
            {invoices.length === 0 ? (
              me?.role === "PARENT" ? (
                <>
                  <p className="font-medium text-foreground">No bills visible yet.</p>
                  <p>
                    The learner can share payment access with you from their Guardians page, or bills will appear once enrolled.
                  </p>
                </>
              ) : me?.role === "LEARNER" ? (
                <>
                  <p className="font-medium text-foreground">No bills yet.</p>
                  <p>
                    Bills appear here once FirstGear staff enrolls you in a course. Your free trial has nothing to pay.
                  </p>
                </>
              ) : (
                <p>{t("No bills yet.")}</p>
              )
            ) : feeFilter === "due" ? (
              <p>
                {isStaff
                  ? t("Everyone has paid. Nothing to collect.")
                  : t("You have nothing to pay right now. Choose All to see your paid bills.")}
              </p>
            ) : (
              <p>{t("No bills match.")}</p>
            )}
          </CardContent>
        </Card>
      ) : (
        <ul
          className="divide-y rounded-3xl border bg-card"
          data-tour="invoices"
        >
          {shown.map((inv) => {
            const pct = inv.total_paise
              ? Math.min(100, (inv.paid_paise / inv.total_paise) * 100)
              : 0;
            return (
              <li
                key={inv.id}
                className="grid gap-3 px-5 py-4 sm:grid-cols-[1.4fr_1.2fr_auto] sm:items-center"
              >
                <button
                  type="button"
                  onClick={() => openBill(inv)}
                  className="min-w-0 text-left"
                >
                  <p className="truncate font-medium">
                    {isStaff ? inv.learner_name : inv.number || t("Draft bill")}
                  </p>
                  <p className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span>
                      {isStaff
                        ? inv.number || t("Draft bill")
                        : inv.learner_name}
                    </span>
                    <StatusBadge status={inv.status} />
                  </p>
                </button>
                <div className="text-sm">
                  <p className="tabular-nums">
                    {t("Paid")} {formatPaise(inv.paid_paise)} {t("of")}{" "}
                    {formatPaise(inv.total_paise)}
                  </p>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full bg-brand-olive"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
                <div className="flex items-center justify-end gap-3">
                  {inv.balance_paise > 0 ? (
                    <>
                      <div className="text-right">
                        <p className="font-semibold tabular-nums text-destructive">
                          {formatPaise(inv.balance_paise)}
                        </p>
                        <p className="text-[11px] text-muted-foreground">
                          {t("Still to pay")}
                        </p>
                      </div>
                      <Button
                        size="sm"
                        className="rounded-full"
                        onClick={() => openBill(inv)}
                      >
                        {isStaff ? t("Take payment") : t("Pay")}
                      </Button>
                    </>
                  ) : (
                    <Button
                      size="sm"
                      variant="outline"
                      className="rounded-full"
                      onClick={() => openBill(inv)}
                    >
                      {t("Receipt")}
                    </Button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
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

              {detail.balance_paise > 0 && !isStaff && (
                <div className="space-y-3 rounded-2xl bg-accent/40 p-4">
                  <Button
                    className="w-full rounded-full"
                    data-tour="pay-now"
                    disabled={payLink.isPending}
                    onClick={() =>
                      demoEnabled
                        ? setCheckoutOpen(true)
                        : payLink.mutate(detail.id)
                    }
                  >
                    <Link2 className="size-4" />
                    <span>
                      {t("Pay online (UPI, card)")} · {formatPaise(detail.balance_paise)}
                    </span>
                  </Button>
                  <p className="text-xs text-muted-foreground">
                    {t("Or pay cash/UPI at the school desk. Staff will record it.")}
                  </p>
                  <p className="text-xs font-medium">
                    {demoEnabled
                      ? t("Test mode, no real money moves.")
                      : t("Your receipt is ready as soon as you pay.")}
                  </p>
                </div>
              )}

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
                    {isStaff && (
                    <Button
                      size="sm"
                      className="rounded-full"
                      data-tour="pay-now"
                      disabled={payLink.isPending}
                      onClick={() =>
                        demoEnabled
                          ? setCheckoutOpen(true)
                          : payLink.mutate(detail.id)
                      }
                    >
                      <Link2 className="size-3.5" />
                      <span>
                        {isStaff && !demoEnabled
                          ? t("Send pay link")
                          : t("Pay now")}
                      </span>
                    </Button>
                    )}
                    {demoEnabled && (
                      <DemoCheckout
                        open={checkoutOpen}
                        onOpenChange={setCheckoutOpen}
                        invoiceId={detail.id}
                        invoiceNumber={detail.number || "Draft"}
                        amountPaise={detail.balance_paise}
                        onPaid={() => {
                          qc.invalidateQueries({
                            queryKey: ["billing-invoices"],
                          });
                          qc.invalidateQueries({
                            queryKey: ["billing-invoice", selectedId],
                          });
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
                  <p className="text-xs text-muted-foreground">
                    {t("No payments yet.")}
                  </p>
                ) : (
                  <ul className="space-y-2">
                    {detail.payments.map((p) => {
                      const undone = detail.payments.some((x) => x.reversal_of === p.id);
                      const isUndoEntry = p.amount_paise < 0;
                      const when = new Date(p.received_at).toLocaleString("en-IN", {
                        day: "numeric",
                        month: "short",
                        hour: "numeric",
                        minute: "2-digit",
                      });
                      const method =
                        METHOD_LABELS[p.method as keyof typeof METHOD_LABELS] ??
                        ONLINE_LABELS[p.method] ??
                        p.method;
                      return (
                        <li
                          key={p.id}
                          className={cn(
                            "flex items-center justify-between gap-3 rounded-xl border px-3 py-2 text-xs",
                            (undone || isUndoEntry) && "bg-muted/50",
                          )}
                        >
                          <div className="min-w-0">
                            <p
                              className={cn(
                                "font-medium tabular-nums",
                                undone && "text-muted-foreground line-through",
                              )}
                            >
                              {formatPaise(p.amount_paise)} · {method}
                              {isUndoEntry && (
                                <span className="ml-2 rounded-full bg-destructive/10 px-2 py-0.5 text-[10px] font-semibold uppercase text-destructive">
                                  {t("Undo")}
                                </span>
                              )}
                              {undone && (
                                <span className="ml-2 rounded-full bg-muted px-2 py-0.5 text-[10px] font-semibold uppercase text-muted-foreground">
                                  {t("Undone")}
                                </span>
                              )}
                            </p>
                            <p className="text-muted-foreground">
                              {isStaff && p.received_by_name
                                ? `${isUndoEntry ? t("Undone by") : t("Taken by")} ${p.received_by_name} · `
                                : isStaff && p.method === "RAZORPAY"
                                  ? `${t("Paid online by the learner")} · `
                                  : ""}
                              {when}
                              {p.reference ? ` · ${p.reference}` : ""}
                            </p>
                          </div>
                          {isOwner && p.amount_paise > 0 && !undone && (
                            <Button
                              size="sm"
                              variant="ghost"
                              className="shrink-0 rounded-full text-destructive"
                              onClick={() => {
                                setUndoReason("");
                                setUndoTarget({
                                  id: p.id,
                                  label: `${formatPaise(p.amount_paise)} · ${method}`,
                                });
                              }}
                            >
                              <RotateCcw className="size-3.5" />
                              <span>{t("Undo payment")}</span>
                            </Button>
                          )}
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      <Dialog
        open={undoTarget !== null}
        onOpenChange={(open) => {
          if (!open) setUndoTarget(null);
        }}
      >
        <DialogContent className="rounded-3xl sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t("Undo this payment?")}</DialogTitle>
            <DialogDescription>
              {undoTarget?.label}.{" "}
              {t(
                "The bill opens again for this amount. The payment stays in the list marked Undone, and the activity log records who did it.",
              )}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label htmlFor="undo-reason">{t("Why are you undoing it?")}</Label>
            <Input
              id="undo-reason"
              value={undoReason}
              maxLength={80}
              onChange={(e) => setUndoReason(e.target.value)}
              placeholder={t("For example: entered twice")}
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" className="rounded-full" onClick={() => setUndoTarget(null)}>
              {t("Keep payment")}
            </Button>
            <Button
              variant="destructive"
              className="rounded-full"
              disabled={reversePayment.isPending || !undoReason.trim()}
              onClick={() =>
                undoTarget && reversePayment.mutate({ id: undoTarget.id, reason: undoReason })
              }
            >
              {t("Undo payment")}
            </Button>
          </div>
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
