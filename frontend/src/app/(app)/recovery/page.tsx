"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface RecoveryOption {
  id: string;
  rank: number;
  new_start: string;
  new_vehicle: string;
  new_instructor: string;
  score: number;
  reasons: string[];
  stale: boolean;
}

interface RecoveryPlan {
  id: string;
  reason: string;
  status: string;
  created_at: string;
  lessons?: { lesson_id: string; options: RecoveryOption[] }[];
}

export default function RecoveryPage() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [choices, setChoices] = useState<Record<string, string>>({});

  const { data: plans = [] } = useQuery<RecoveryPlan[]>({
    queryKey: ["recovery-plans"],
    queryFn: () => apiFetch("/api/recovery/plans"),
    enabled: !!me && ["OWNER", "STAFF", "MECHANIC"].includes(me.role),
  });

  const { data: detail } = useQuery<RecoveryPlan>({
    queryKey: ["recovery-plan", selectedId],
    queryFn: () => apiFetch(`/api/recovery/plans/${selectedId}`),
    enabled: !!selectedId,
  });

  const approveMutation = useMutation({
    mutationFn: () =>
      apiFetch(`/api/recovery/plans/${selectedId}/approve`, {
        method: "POST",
        body: JSON.stringify({ choices }),
      }),
    onSuccess: () => {
      toast.success("Recovery plan approved and notifications queued.");
      qc.invalidateQueries({ queryKey: ["recovery-plans"] });
      qc.invalidateQueries({ queryKey: ["recovery-plan", selectedId] });
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Approval failed."),
  });

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
          Smart rescheduling
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Recovery plans</h1>
        <p className="text-sm text-muted-foreground">
          No plan is applied automatically. Staff or owner reviews and approves each option.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-2">
          {plans.length === 0 && (
            <Card className="rounded-3xl">
              <CardContent className="py-6 text-sm text-muted-foreground">
                No recovery plans yet.
              </CardContent>
            </Card>
          )}
          {plans.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => {
                setSelectedId(p.id);
                setChoices({});
              }}
              className={`w-full rounded-3xl border bg-card p-4 text-left transition-colors ${
                selectedId === p.id ? "border-foreground" : "hover:border-foreground/40"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-medium">{p.reason}</span>
                <Badge variant={p.status === "DRAFT" ? "destructive" : "secondary"}>
                  {p.status}
                </Badge>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">
                {new Date(p.created_at).toLocaleString("en-IN")}
              </p>
            </button>
          ))}
        </div>

        <div className="lg:col-span-2">
          {!detail ? (
            <Card className="rounded-3xl">
              <CardContent className="py-10 text-center text-sm text-muted-foreground">
                Select a plan to inspect proposed replacements.
              </CardContent>
            </Card>
          ) : (
            <Card className="rounded-3xl">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="text-lg">
                  {detail.reason} ({detail.status})
                </CardTitle>
                {detail.status === "DRAFT" &&
                  me &&
                  (me.role === "OWNER" || me.role === "STAFF") && (
                    <Button
                      className="rounded-full"
                      disabled={approveMutation.isPending}
                      onClick={() => approveMutation.mutate()}
                    >
                      Approve plan
                    </Button>
                  )}
              </CardHeader>
              <CardContent className="space-y-4">
                {(detail.lessons || []).map((group) => (
                  <div key={group.lesson_id} className="space-y-2 rounded-2xl border p-4">
                    <p className="text-xs font-mono text-muted-foreground">
                      Lesson {group.lesson_id.slice(0, 8)}
                    </p>
                    {group.options.map((opt) => (
                      <label
                        key={opt.id}
                        className="flex cursor-pointer items-center justify-between gap-3 rounded-xl border p-3 text-sm"
                      >
                        <div className="flex items-center gap-2">
                          <input
                            type="radio"
                            name={group.lesson_id}
                            checked={choices[group.lesson_id] === opt.id}
                            onChange={() =>
                              setChoices((prev) => ({ ...prev, [group.lesson_id]: opt.id }))
                            }
                          />
                          <div>
                            <p className="font-medium">
                              {new Date(opt.new_start).toLocaleString("en-IN")} · {opt.new_vehicle} ·{" "}
                              {opt.new_instructor}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              {opt.reasons.join(", ") || "Alternative slot"}
                            </p>
                          </div>
                        </div>
                        <Badge variant={opt.stale ? "destructive" : "secondary"}>
                          {opt.stale ? "Stale" : `Score ${opt.score}`}
                        </Badge>
                      </label>
                    ))}
                    <label className="flex cursor-pointer items-center gap-2 text-xs text-destructive">
                      <input
                        type="radio"
                        name={group.lesson_id}
                        checked={choices[group.lesson_id] === "cancel"}
                        onChange={() =>
                          setChoices((prev) => ({ ...prev, [group.lesson_id]: "cancel" }))
                        }
                      />
                      Cancel lesson and restore credit
                    </label>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
