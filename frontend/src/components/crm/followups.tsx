"use client";

import { useState, type FormEvent } from "react";
import { CheckCircle2 } from "lucide-react";
import { toast } from "sonner";
import { useCreateFollowUp, useMarkFollowUpDone } from "@/lib/crm";
import type { FollowUp } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

function formatDue(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}

export function FollowUpsPanel({
  enquiryId,
  followups,
}: {
  enquiryId: string;
  followups: FollowUp[];
}) {
  const [dueAt, setDueAt] = useState("");
  const [note, setNote] = useState("");
  const createMutation = useCreateFollowUp();
  const doneMutation = useMarkFollowUpDone();

  function handleAdd(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!dueAt) return;
    createMutation.mutate(
      {
        enquiry: enquiryId,
        due_at: new Date(dueAt).toISOString(),
        note: note.trim(),
      },
      {
        onSuccess: () => {
          setDueAt("");
          setNote("");
          toast.success("Follow-up scheduled");
        },
        onError: (err) => toast.error(err.message),
      }
    );
  }

  return (
    <div className="space-y-3">
      <form onSubmit={handleAdd} className="space-y-2">
        <Input
          type="datetime-local"
          required
          value={dueAt}
          onChange={(e) => setDueAt(e.target.value)}
          className="rounded-xl"
        />
        <div className="flex gap-2">
          <Input
            placeholder="Call back about evening slot"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            className="flex-1 rounded-xl"
          />
          <Button
            type="submit"
            size="sm"
            className="rounded-full"
            disabled={createMutation.isPending || !dueAt}
          >
            Add
          </Button>
        </div>
      </form>

      {followups.length === 0 ? (
        <p className="text-sm text-muted-foreground">No follow-ups scheduled.</p>
      ) : (
        <ul className="space-y-2">
          {followups.map((fu) => (
            <li
              key={fu.id}
              className="flex items-start justify-between gap-3 rounded-2xl border bg-background px-3 py-2.5 text-sm"
            >
              <div className="min-w-0">
                <p className={fu.done_at ? "line-through text-muted-foreground" : "font-medium"}>
                  {fu.note || "Follow-up"}
                </p>
                <p className="text-xs text-muted-foreground">
                  {formatDue(fu.due_at)} · {fu.assigned_to_name || "Unassigned"}
                </p>
              </div>
              {!fu.done_at && (
                <Button
                  size="sm"
                  variant="outline"
                  className="shrink-0 rounded-full"
                  disabled={doneMutation.isPending}
                  onClick={() =>
                    doneMutation.mutate(fu.id, {
                      onSuccess: () => toast.success("Follow-up completed"),
                      onError: (err) => toast.error(err.message),
                    })
                  }
                >
                  <CheckCircle2 className="size-3.5" />
                  <span>Done</span>
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
