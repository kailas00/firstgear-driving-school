"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import type { PaginatedResponse } from "@/lib/types";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

interface AuditRow {
  id: string;
  created_at: string;
  actor_name: string | null;
  action: string;
  target_type: string;
  target_id: string;
  ip_address: string | null;
}

function AuditContent() {
  const [action, setAction] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const sp = new URLSearchParams();
  if (action.trim()) sp.set("action", action.trim());
  if (fromDate) sp.set("from", fromDate);
  if (toDate) sp.set("to", toDate);
  const qs = sp.toString();

  const query = useQuery<PaginatedResponse<AuditRow>, ApiError>({
    queryKey: ["audit-logs", qs],
    queryFn: () =>
      apiFetch<PaginatedResponse<AuditRow>>(`/api/audit${qs ? `?${qs}` : ""}`),
  });

  const rows = query.data?.results ?? [];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
          Security &amp; compliance
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Audit log</h1>
        <p className="text-sm text-muted-foreground">
          Append-only record of sensitive actions. Passwords, OTPs, secrets, and
          full Aadhaar numbers are never stored.
        </p>
      </div>

      <div className="grid gap-3 rounded-3xl border bg-card p-4 sm:grid-cols-3">
        <div className="space-y-1">
          <Label htmlFor="aud-action" className="text-xs">
            Action
          </Label>
          <Input
            id="aud-action"
            placeholder="e.g. VAULT_DOWNLOAD"
            value={action}
            onChange={(e) => setAction(e.target.value)}
            className="rounded-xl"
          />
        </div>
        <div className="space-y-1">
          <Label htmlFor="aud-from" className="text-xs">
            From
          </Label>
          <Input
            id="aud-from"
            type="date"
            value={fromDate}
            onChange={(e) => setFromDate(e.target.value)}
            className="rounded-xl"
          />
        </div>
        <div className="space-y-1">
          <Label htmlFor="aud-to" className="text-xs">
            To
          </Label>
          <Input
            id="aud-to"
            type="date"
            value={toDate}
            onChange={(e) => setToDate(e.target.value)}
            className="rounded-xl"
          />
        </div>
      </div>

      <div className="overflow-x-auto rounded-3xl border bg-card">
        {query.isLoading ? (
          <div className="p-6">
            <Skeleton className="h-40 w-full rounded-2xl" />
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Time</TableHead>
                <TableHead>Actor</TableHead>
                <TableHead>Action</TableHead>
                <TableHead>Target</TableHead>
                <TableHead>IP</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.length === 0 ? (
                <TableRow>
                  <TableCell
                    colSpan={5}
                    className="py-8 text-center text-sm text-muted-foreground"
                  >
                    No audit entries match these filters.
                  </TableCell>
                </TableRow>
              ) : (
                rows.map((row) => (
                  <TableRow key={row.id}>
                    <TableCell className="whitespace-nowrap text-xs text-muted-foreground tabular-nums">
                      {new Date(row.created_at).toLocaleString("en-IN")}
                    </TableCell>
                    <TableCell className="text-sm font-medium">
                      {row.actor_name || "System"}
                    </TableCell>
                    <TableCell>
                      <span className="rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium">
                        {row.action}
                      </span>
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground">
                      {row.target_type}
                      {row.target_id ? ` · ${row.target_id.slice(0, 8)}` : ""}
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground tabular-nums">
                      {row.ip_address || "—"}
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        )}
      </div>
    </div>
  );
}

export default function AuditPage() {
  return (
    <RequireRole roles={["OWNER"]}>
      <AuditContent />
    </RequireRole>
  );
}
