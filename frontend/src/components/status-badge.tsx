"use client";

import { Badge } from "@/components/ui/badge";
import { useT } from "@/lib/i18n";

export { statusLabel as plainStatus } from "@/lib/labels";
import { statusLabel } from "@/lib/labels";

const DEFAULT_STATUS_SET = new Set(["ACTIVE", "AVAILABLE", "ENROLLED", "CONVERTED", "COMPLETED", "PAID", "OK"]);

const DESTRUCTIVE_STATUS_SET = new Set(["INACTIVE", "LOST", "CANCELLED", "OUT_OF_SERVICE", "BREAKDOWN"]);

export function StatusBadge({ status }: { status: string }) {
  const normalized = status.toUpperCase();
  const variant = DEFAULT_STATUS_SET.has(normalized)
    ? "default"
    : DESTRUCTIVE_STATUS_SET.has(normalized)
      ? "destructive"
      : "secondary";

  const t = useT();
  return <Badge variant={variant}>{t(statusLabel(normalized))}</Badge>;
}

export function ActiveBadge({ isActive }: { isActive: boolean }) {
  return (
    <Badge variant={isActive ? "default" : "outline"}>
      {isActive ? "Active" : "Inactive"}
    </Badge>
  );
}
