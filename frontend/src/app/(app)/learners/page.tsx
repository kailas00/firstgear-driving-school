"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Search } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { formatPaise } from "@/lib/money";
import { cn } from "@/lib/utils";
import { useT } from "@/lib/i18n";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

interface LearnerOverview {
  id: string;
  full_name: string;
  phone: string | null;
  area: string;
  prefers_female_instructor: boolean;
  course_name: string;
  hours_done: number;
  hours_booked: number;
  hours_total: number;
  fees_due_paise: number;
  next_session: { start: string; end: string } | null;
}

type Filter = "all" | "owe" | "nosession" | "nocourse";

const when = new Intl.DateTimeFormat("en-IN", {
  weekday: "short",
  day: "numeric",
  month: "short",
});
const hm = new Intl.DateTimeFormat("en-IN", {
  hour: "numeric",
  minute: "2-digit",
});

function LearnersContent() {
  const t = useT();
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<Filter>("all");
  const query = useQuery<LearnerOverview[], ApiError>({
    queryKey: ["learners", "overview"],
    queryFn: () => apiFetch<LearnerOverview[]>("/api/learners/overview"),
  });
  const all = useMemo(() => query.data ?? [], [query.data]);

  const counts: Record<Filter, number> = {
    all: all.length,
    owe: all.filter((l) => l.fees_due_paise > 0).length,
    nosession: all.filter((l) => l.course_name && !l.next_session).length,
    nocourse: all.filter((l) => !l.course_name).length,
  };

  const q = search.trim().toLowerCase();
  const digits = q.replace(/\D/g, "");
  const rows = all.filter((l) => {
    if (filter === "owe" && l.fees_due_paise <= 0) return false;
    if (filter === "nocourse" && l.course_name) return false;
    if (filter === "nosession" && (!l.course_name || l.next_session))
      return false;
    if (!q) return true;
    return (
      l.full_name.toLowerCase().includes(q) ||
      (digits.length >= 3 &&
        (l.phone ?? "").replace(/\D/g, "").includes(digits))
    );
  });

  const tabs: [Filter, string][] = [
    ["all", t("Everyone")],
    ["owe", t("Owe fees")],
    ["nosession", t("Nothing booked")],
    ["nocourse", t("No course yet")],
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">
            {t("Learners")}
          </h1>
          <p className="text-sm text-muted-foreground">
            {t(
              "Everyone learning with us: their course, hours, next session and fees.",
            )}
          </p>
        </div>
        <div className="relative w-full max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t("Search name or phone")}
            className="rounded-full pl-9"
          />
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {tabs.map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setFilter(key)}
            className={cn(
              "inline-flex items-center gap-2 rounded-full border px-4 py-1.5 text-sm font-medium",
              filter === key
                ? "border-primary bg-primary text-primary-foreground"
                : "bg-card hover:bg-muted",
            )}
          >
            {label}
            <span
              className={cn(
                "rounded-full px-1.5 text-xs tabular-nums",
                filter === key
                  ? "bg-accent text-accent-foreground"
                  : "bg-muted",
              )}
            >
              {counts[key]}
            </span>
          </button>
        ))}
      </div>

      {query.isLoading ? (
        <Skeleton className="h-64 w-full rounded-3xl" />
      ) : query.isError ? (
        <p className="text-sm text-destructive">{query.error.message}</p>
      ) : rows.length === 0 ? (
        <p className="rounded-3xl border bg-card px-5 py-8 text-center text-sm text-muted-foreground">
          {t("No learners match.")}
        </p>
      ) : (
        <ul className="divide-y rounded-3xl border bg-card">
          {rows.map((l) => {
            const pct = l.hours_total
              ? Math.min(100, (l.hours_done / l.hours_total) * 100)
              : 0;
            const bookedPct = l.hours_total
              ? Math.min(100 - pct, (l.hours_booked / l.hours_total) * 100)
              : 0;
            return (
              <li key={l.id}>
                <Link
                  href={`/learners/${l.id}`}
                  className="group grid gap-3 px-5 py-4 transition-colors hover:bg-muted/40 md:grid-cols-[1.3fr_1.5fr_1fr_0.9fr_auto] md:items-center"
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium">{l.full_name}</p>
                    <p className="truncate text-xs text-muted-foreground tabular-nums">
                      {l.phone}
                      {l.area ? ` · ${l.area}` : ""}
                      {l.prefers_female_instructor
                        ? ` · ${t("woman instructor")}`
                        : ""}
                    </p>
                  </div>

                  <div className="min-w-0">
                    {l.course_name ? (
                      <>
                        <p className="truncate text-sm">
                          {l.course_name} ·{" "}
                          <span className="tabular-nums">
                            {l.hours_done}/{l.hours_total} {t("hours done")}
                          </span>
                          {l.hours_booked > 0 && (
                            <span className="text-muted-foreground">
                              {" "}
                              · {l.hours_booked} {t("booked")}
                            </span>
                          )}
                        </p>
                        <div className="mt-1.5 flex h-1.5 overflow-hidden rounded-full bg-muted">
                          <div
                            className="bg-primary"
                            style={{ width: `${pct}%` }}
                          />
                          <div
                            className="bg-brand-olive/60"
                            style={{ width: `${bookedPct}%` }}
                          />
                        </div>
                      </>
                    ) : (
                      <p className="text-sm text-muted-foreground">
                        {t("Not joined a course yet")}
                      </p>
                    )}
                  </div>

                  <div className="text-sm">
                    {l.next_session ? (
                      <>
                        <p className="text-xs text-muted-foreground">
                          {t("Next session")}
                        </p>
                        <p className="tabular-nums">
                          {when.format(new Date(l.next_session.start))},{" "}
                          {hm.format(new Date(l.next_session.start))}–
                          {hm.format(new Date(l.next_session.end))}
                        </p>
                      </>
                    ) : (
                      <p className="text-muted-foreground">
                        {l.course_name ? t("Nothing booked") : "—"}
                      </p>
                    )}
                  </div>

                  <div className="text-sm">
                    {l.fees_due_paise > 0 ? (
                      <span className="rounded-full bg-destructive/10 px-2.5 py-1 font-semibold text-destructive tabular-nums">
                        {t("Owes")} {formatPaise(l.fees_due_paise)}
                      </span>
                    ) : l.course_name ? (
                      <span className="text-muted-foreground">
                        {t("Paid up")}
                      </span>
                    ) : null}
                  </div>

                  <span className="hidden size-8 items-center justify-center rounded-full border group-hover:bg-primary group-hover:text-primary-foreground md:inline-flex">
                    <ArrowUpRight className="size-4" />
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

export default function LearnersPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF"]}>
      <LearnersContent />
    </RequireRole>
  );
}
