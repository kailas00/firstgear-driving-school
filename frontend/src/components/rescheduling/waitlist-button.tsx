"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { Button } from "@/components/ui/button";

interface WaitlistEntry {
  id: string;
  on_date: string;
  hours: number;
  place: number;
}

/** For a learner on a full day: wait for a time to free up and get booked by itself. */
export function WaitlistButton({ date, hours }: { date: string; hours: number }) {
  const t = useT();
  const qc = useQueryClient();
  const query = useQuery<WaitlistEntry[], ApiError>({
    queryKey: ["waitlist"],
    queryFn: () => apiFetch<WaitlistEntry[]>("/api/lessons/waitlist"),
  });
  const refresh = () => qc.invalidateQueries({ queryKey: ["waitlist"] });
  const join = useMutation({
    mutationFn: () =>
      apiFetch("/api/lessons/waitlist", {
        method: "POST",
        body: JSON.stringify({ on_date: date, hours }),
      }),
    onSuccess: () => {
      toast.success(t("You're on the waitlist. We'll book you as soon as a time frees up."));
      refresh();
    },
    onError: (err: ApiError) => toast.error(err.message),
  });
  const leave = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/lessons/waitlist/${id}`, { method: "DELETE" }),
    onSuccess: refresh,
    onError: (err: ApiError) => toast.error(err.message),
  });

  const mine = (query.data ?? []).find((e) => e.on_date === date);
  if (mine) {
    return (
      <span className="mt-3 flex flex-wrap items-center gap-3 rounded-2xl bg-brand-lime/30 px-4 py-3 text-sm text-foreground">
        <span>
          {t("You're number")} <b className="tabular-nums">{mine.place}</b>{" "}
          {t("on the waitlist for this day. If a time frees up, we book it for you and message you.")}
        </span>
        <Button
          size="sm"
          variant="outline"
          className="rounded-full"
          disabled={leave.isPending}
          onClick={() => leave.mutate(mine.id)}
        >
          {t("Leave waitlist")}
        </Button>
      </span>
    );
  }
  return (
    <Button
      size="sm"
      className="mt-3 flex rounded-full"
      disabled={join.isPending || query.isLoading}
      onClick={() => join.mutate()}
    >
      {t("Join the waitlist for this day")}
    </Button>
  );
}
