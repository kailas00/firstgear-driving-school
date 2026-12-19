"use client";

import { cn } from "@/lib/utils";

export type StaffInboxTab =
  | "waiting"
  | "mine"
  | "all"
  | "trials"
  | "followups";

const TABS: readonly { key: StaffInboxTab; label: string }[] = [
  { key: "waiting", label: "Waiting for reply" },
  { key: "mine", label: "My enquiries" },
  { key: "all", label: "All" },
  { key: "trials", label: "Trial requests" },
  { key: "followups", label: "Follow-ups due" },
];

export function InboxTabs({
  active,
  onChange,
  counts,
}: {
  active: StaffInboxTab;
  onChange: (tab: StaffInboxTab) => void;
  counts?: Partial<Record<StaffInboxTab, number>>;
}) {
  return (
    <div
      className="flex flex-wrap gap-2"
      role="tablist"
      aria-label="CRM inbox views"
    >
      {TABS.map((tab) => {
        const isActive = active === tab.key;
        const count = counts?.[tab.key];
        return (
          <button
            key={tab.key}
            type="button"
            role="tab"
            aria-selected={isActive}
            onClick={() => onChange(tab.key)}
            className={cn(
              "inline-flex items-center gap-2 rounded-full border px-4 py-1.5 text-sm font-medium transition-colors",
              isActive
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-card text-foreground hover:bg-muted"
            )}
          >
            <span>{tab.label}</span>
            {typeof count === "number" && (
              <span
                className={cn(
                  "rounded-full px-1.5 py-0.5 text-xs font-semibold tabular-nums",
                  isActive && tab.key === "waiting" && count > 0
                    ? "bg-accent text-accent-foreground"
                    : isActive
                      ? "bg-primary-foreground/20 text-primary-foreground"
                      : tab.key === "waiting" && count > 0
                        ? "bg-accent text-accent-foreground"
                        : "bg-muted text-muted-foreground"
                )}
              >
                {count}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
