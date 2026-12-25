"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { formatPaise } from "@/lib/money";
import { Badge } from "@/components/ui/badge";

interface PayLine {
  id: string;
  period_start: string;
  period_end: string;
  status: string;
  completed_lessons: number;
  trial_lessons: number;
  amount_paise: number;
}

function MyPay() {
  const { data, error } = useQuery<PayLine[], ApiError>({
    queryKey: ["my-pay"],
    queryFn: () => apiFetch<PayLine[]>("/api/reports/payroll/mine"),
  });
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">My pay</h1>
        <p className="text-sm text-muted-foreground">Each pay period, once the owner has approved it.</p>
      </div>
      {error && <p className="text-sm text-destructive">{error.message}</p>}
      {data?.length === 0 && <p className="rounded-3xl border bg-card p-5 text-sm text-muted-foreground">No approved pay yet.</p>}
      {!!data?.length && (
        <ul className="divide-y rounded-3xl border bg-card">
          {data.map((l) => (
            <li key={l.id} className="flex items-center justify-between gap-4 px-5 py-4 text-sm">
              <div>
                <p className="font-medium">{l.period_start} to {l.period_end}</p>
                <p className="text-xs text-muted-foreground">{l.completed_lessons} lessons · {l.trial_lessons} free trials</p>
              </div>
              <div className="flex items-center gap-3">
                <Badge variant="secondary">{l.status === "PAID" ? "Paid" : "Approved"}</Badge>
                <span className="font-semibold tabular-nums">{formatPaise(l.amount_paise)}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function MyPayPage() {
  return <RequireRole roles={["INSTRUCTOR"]}><MyPay /></RequireRole>;
}
