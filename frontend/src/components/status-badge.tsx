import { Badge } from "@/components/ui/badge";

const DEFAULT_STATUS_SET = new Set([
  "ACTIVE",
  "AVAILABLE",
  "ENROLLED",
  "CONVERTED",
  "COMPLETED",
  "OK",
]);

const DESTRUCTIVE_STATUS_SET = new Set([
  "INACTIVE",
  "LOST",
  "CANCELLED",
  "OUT_OF_SERVICE",
  "BREAKDOWN",
]);

export function StatusBadge({ status }: { status: string }) {
  const normalized = status.toUpperCase();
  const variant = DEFAULT_STATUS_SET.has(normalized)
    ? "default"
    : DESTRUCTIVE_STATUS_SET.has(normalized)
      ? "destructive"
      : "secondary";

  const label = normalized.replace(/_/g, " ");

  return <Badge variant={variant}>{label}</Badge>;
}

export function ActiveBadge({ isActive }: { isActive: boolean }) {
  return (
    <Badge variant={isActive ? "default" : "outline"}>
      {isActive ? "Active" : "Inactive"}
    </Badge>
  );
}
