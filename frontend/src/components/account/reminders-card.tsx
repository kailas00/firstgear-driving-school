"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Bell } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { Me } from "@/lib/types";
import { useT } from "@/lib/i18n";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function RemindersCard({ me }: { me: Me }) {
  const t = useT();
  const qc = useQueryClient();
  const saved = me.email ?? "";
  const [email, setEmail] = useState(saved);
  const verified = Boolean(me.email_verified);
  const hasEmail = saved !== "";

  function done(next: Me) {
    qc.setQueryData(["me"], next);
    qc.invalidateQueries({ queryKey: ["me"] });
  }

  const save = useMutation<Me, ApiError, { email?: string; email_reminders?: boolean }>({
    mutationFn: (body) =>
      apiFetch<Me>("/api/auth/me/preferences", { method: "PATCH", body: JSON.stringify(body) }),
    onSuccess: (next) => {
      done(next);
      toast.success(t("Saved"));
    },
    onError: (err) => toast.error(err.message),
  });

  const resend = useMutation<{ detail: string }, ApiError>({
    mutationFn: () => apiFetch("/api/auth/email/resend", { method: "POST" }),
    onSuccess: (r) => toast.success(r.detail || t("Email sent.")),
    onError: (err) => toast.error(err.message),
  });

  const on = Boolean(me.email_reminders);

  return (
    <section className="space-y-5 rounded-3xl border bg-card p-6">
      <div className="flex items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 text-lg font-semibold">
          <Bell className="size-5 text-brand-olive" /> {t("Reminders")}
        </h2>
        {!hasEmail ? (
          <span className="rounded-full bg-muted px-3 py-1 text-xs font-semibold text-muted-foreground">
            {t("No email")}
          </span>
        ) : verified ? (
          <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-green-800">
            {t("Confirmed")}
          </span>
        ) : (
          <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-800">
            {t("Not confirmed yet")}
          </span>
        )}
      </div>

      <form
        className="space-y-2"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate({ email: email.trim() });
        }}
      >
        <Label htmlFor="acct-email">{t("Email")}</Label>
        <div className="flex flex-wrap gap-2">
          <Input
            id="acct-email"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="h-11 min-w-0 flex-1 rounded-xl"
          />
          <Button
            type="submit"
            className="h-11 rounded-full px-6"
            disabled={save.isPending || email.trim() === saved}
          >
            {save.isPending ? t("Saving...") : t("Save")}
          </Button>
        </div>
      </form>

      {hasEmail && !verified && (
        <div className="space-y-2 rounded-2xl bg-amber-50 p-4 text-sm">
          <p>{t("Open the email we sent and tap the link. Until then you get notices in the bell only.")}</p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="rounded-full"
            disabled={resend.isPending}
            onClick={() => resend.mutate()}
          >
            {resend.isPending ? t("Sending...") : t("Resend email")}
          </Button>
        </div>
      )}

      <div className="flex items-center justify-between gap-4 rounded-2xl border p-4">
        <Label htmlFor="acct-reminders" className="text-sm font-medium">
          {t("Email me lesson reminders and school messages")}
        </Label>
        <button
          id="acct-reminders"
          type="button"
          role="switch"
          aria-checked={on}
          disabled={!hasEmail || save.isPending}
          onClick={() => save.mutate({ email_reminders: !on })}
          className={`relative h-7 w-12 shrink-0 rounded-full transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
            on ? "bg-accent" : "bg-muted-foreground/30"
          }`}
        >
          <span
            className={`absolute top-0.5 size-6 rounded-full bg-[#111111] transition-all ${
              on ? "left-[22px]" : "left-0.5"
            }`}
          />
        </button>
      </div>

      <p className="text-xs text-muted-foreground">
        {t("We email lesson reminders, changes and receipts to this address. We never share it.")}
      </p>
    </section>
  );
}
