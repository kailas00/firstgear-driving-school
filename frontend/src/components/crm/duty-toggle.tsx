"use client";

import { toast } from "sonner";
import { useDuty, useToggleDuty } from "@/lib/crm";
import { cn } from "@/lib/utils";

export function DutyToggle() {
  const dutyQuery = useDuty();
  const toggleMutation = useToggleDuty();

  const onDuty = dutyQuery.data?.on_duty ?? false;

  function handleToggle() {
    toggleMutation.mutate(
      { on: !onDuty },
      {
        onSuccess: (res) => {
          toast.success(res.on_duty ? "You are on duty today" : "Marked off duty");
        },
        onError: (err) => toast.error(err.message),
      }
    );
  }

  return (
    <button
      type="button"
      onClick={handleToggle}
      disabled={dutyQuery.isLoading || toggleMutation.isPending}
      className={cn(
        "inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors disabled:opacity-60",
        onDuty
          ? "border-brand-olive/30 bg-accent/70 text-foreground"
          : "border-border bg-card text-muted-foreground hover:bg-muted"
      )}
    >
      <span
        className={cn(
          "size-2 rounded-full",
          onDuty ? "bg-brand-olive" : "bg-muted-foreground/50"
        )}
      />
      <span>{onDuty ? "On duty" : "Off duty"}</span>
    </button>
  );
}
