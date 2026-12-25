"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface Row {
  id: string;
  instructor_name: string;
  start: string;
  end: string;
  reason: "SICK" | "LEAVE";
  state: "WAITING" | "APPROVED" | "DECLINED";
  lessons: number;
  moved?: number;
  needs_new_time?: number;
}

const STATE = { WAITING: "Waiting for an answer", APPROVED: "Approved", DECLINED: "Not approved" };
const FIELD = "block h-10 w-full rounded-xl border border-input bg-background px-3 text-sm";
const day = (iso: string) =>
  new Date(iso).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });

function TimeOff() {
  const { data: me } = useMe();
  const office = me?.role !== "INSTRUCTOR";
  const qc = useQueryClient();
  const [who, setWho] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [reason, setReason] = useState("LEAVE");

  const list = useQuery<Row[], ApiError>({ queryKey: ["time-off"], queryFn: () => apiFetch<Row[]>("/api/recovery/time-off") });
  const people = useQuery<{ results: { user_id: string; full_name: string }[] }>({
    queryKey: ["instructors"],
    queryFn: () => apiFetch("/api/instructors"),
    enabled: office,
  });
  const done = (r?: Row) => {
    qc.invalidateQueries();
    const left = r?.needs_new_time ?? 0;
    toast.success(
      r?.moved || left
        ? `Saved. ${r?.moved ?? 0} lessons moved${left ? `, ${left} still need a new time` : ""}.`
        : "Saved."
    );
  };
  const onError = (e: ApiError) => toast.error(e.message);
  const add = useMutation<Row, ApiError>({
    mutationFn: () =>
      apiFetch<Row>("/api/recovery/time-off", {
        method: "POST",
        body: JSON.stringify({
          start: `${from}T00:00:00+05:30`,
          end: `${to || from}T23:59:00+05:30`,
          reason,
          ...(office ? { instructor_id: who } : {}),
        }),
      }),
    onSuccess: (r) => {
      setFrom("");
      setTo("");
      done(r);
    },
    onError,
  });
  const decide = useMutation<Row, ApiError, { id: string; approve: boolean }>({
    mutationFn: ({ id, approve }) =>
      apiFetch<Row>(`/api/recovery/time-off/${id}/decide`, { method: "POST", body: JSON.stringify({ approve }) }),
    onSuccess: done,
    onError,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Time off</h1>
        <p className="text-sm text-muted-foreground">
          {office
            ? "Say yes to leave and the lessons move to another instructor by themselves."
            : "Sick from today or tomorrow, up to 3 days in two weeks, counts straight away and your lessons are moved. Anything else needs a yes from the office."}
        </p>
      </div>
      <form
        className="grid items-end gap-3 rounded-3xl border bg-card p-5 text-sm font-medium sm:grid-cols-2 lg:grid-cols-5"
        onSubmit={(e) => {
          e.preventDefault();
          add.mutate();
        }}
      >
        {office && (
          <label className="space-y-1">
            Instructor
            <select required value={who} onChange={(e) => setWho(e.target.value)} className={FIELD}>
              <option value="">Choose</option>
              {people.data?.results.map((p) => <option key={p.user_id} value={p.user_id}>{p.full_name}</option>)}
            </select>
          </label>
        )}
        <label className="space-y-1">
          Why
          <select value={reason} onChange={(e) => setReason(e.target.value)} className={FIELD}>
            <option value="LEAVE">Leave</option>
            <option value="SICK">Sick</option>
          </select>
        </label>
        <label className="space-y-1">
          First day
          <input type="date" required value={from} onChange={(e) => setFrom(e.target.value)} className={FIELD} />
        </label>
        <label className="space-y-1">
          Last day
          <input type="date" min={from} value={to} onChange={(e) => setTo(e.target.value)} className={FIELD} />
        </label>
        <Button type="submit" className="h-10 rounded-full" disabled={add.isPending}>
          {office ? "Add time off" : reason === "SICK" ? "Report sick" : "Ask for leave"}
        </Button>
      </form>
      {list.isError && <p className="text-sm text-destructive">{list.error.message}</p>}
      {list.data?.length === 0 && <p className="text-sm text-muted-foreground">No time off coming up.</p>}
      {!!list.data?.length && (
        <ul className="divide-y rounded-3xl border bg-card">
          {list.data.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 text-sm">
              <div>
                <p className="font-medium">
                  {office && `${r.instructor_name}: `}{day(r.start)}{day(r.end) !== day(r.start) && ` to ${day(r.end)}`}
                </p>
                <p className="text-xs text-muted-foreground">
                  {r.reason === "SICK" ? "Sick" : "Leave"}{r.lessons > 0 && ` · ${r.lessons} ${r.lessons === 1 ? "lesson" : "lessons"} to move`}
                </p>
              </div>
              {office && r.state === "WAITING" ? (
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" className="rounded-full" disabled={decide.isPending} onClick={() => decide.mutate({ id: r.id, approve: false })}>Say no</Button>
                  <Button size="sm" className="rounded-full" disabled={decide.isPending} onClick={() => decide.mutate({ id: r.id, approve: true })}>Approve</Button>
                </div>
              ) : (
                <Badge variant="secondary">{STATE[r.state]}</Badge>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function TimeOffPage() {
  return <RequireRole roles={["OWNER", "STAFF", "INSTRUCTOR"]}><TimeOff /></RequireRole>;
}
