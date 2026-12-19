"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface BalanceBlock {
  available: number;
  reserved: number;
  completed: number;
  total: number;
}

export function CreditSummary({
  title = "Lesson credits",
  balance,
}: {
  title?: string;
  balance: BalanceBlock;
}) {
  const pct =
    balance.total > 0 ? Math.min(100, Math.round((balance.completed / balance.total) * 100)) : 0;

  return (
    <Card className="rounded-3xl">
      <CardHeader className="pb-2">
        <CardTitle className="text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-3 gap-3 text-center">
          <div className="rounded-2xl bg-[#D6F24C]/35 p-3">
            <p className="text-2xl font-semibold tabular-nums">{balance.available}</p>
            <p className="text-xs text-muted-foreground">Available</p>
          </div>
          <div className="rounded-2xl bg-muted p-3">
            <p className="text-2xl font-semibold tabular-nums">{balance.reserved}</p>
            <p className="text-xs text-muted-foreground">Reserved</p>
          </div>
          <div className="rounded-2xl bg-[#111111] p-3 text-white">
            <p className="text-2xl font-semibold tabular-nums">{balance.completed}</p>
            <p className="text-xs text-white/70">Completed</p>
          </div>
        </div>
        <div className="space-y-1">
          <div className="h-2 overflow-hidden rounded-full bg-muted">
            <div className="h-full rounded-full bg-[#3F5A0E]" style={{ width: `${pct}%` }} />
          </div>
          <p className="text-right text-xs text-muted-foreground tabular-nums">
            {balance.completed} / {balance.total} completed ({pct}%)
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
