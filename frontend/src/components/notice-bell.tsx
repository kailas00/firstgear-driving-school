"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useT } from "@/lib/i18n";

interface Notices {
  unread: number;
  items: { id: string; body: string; created_at: string; read: boolean }[];
}

function ago(iso: string) {
  const mins = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (mins < 1) return "now";
  if (mins < 60) return `${mins} min`;
  const h = Math.round(mins / 60);
  if (h < 24) return `${h} h`;
  return new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

/** Everything the school tells you, inside FirstGear. Works with or without WhatsApp. */
export function NoticeBell() {
  const t = useT();
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const query = useQuery<Notices>({
    queryKey: ["notices"],
    queryFn: () => apiFetch<Notices>("/api/notices/me"),
    refetchInterval: 30_000,
  });
  const markRead = useMutation({
    mutationFn: () => apiFetch("/api/notices/read", { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notices"] }),
  });

  const unread = query.data?.unread ?? 0;
  const items = query.data?.items ?? [];

  function toggle() {
    const next = !open;
    setOpen(next);
    if (!next && unread > 0) markRead.mutate();
  }

  return (
    <div className="fixed right-4 top-2.5 z-40 md:top-4">
      <button
        type="button"
        onClick={toggle}
        aria-label={unread ? `${unread} ${t("new messages")}` : t("Messages")}
        className="relative grid size-10 place-items-center rounded-full border bg-card shadow-sm hover:bg-muted"
      >
        <Bell className="size-4" />
        {unread > 0 && (
          <span className="absolute -right-1 -top-1 grid min-w-5 place-items-center rounded-full bg-accent px-1 text-[11px] font-semibold tabular-nums text-black">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>
      {open && (
        <>
          <div className="fixed inset-0 -z-10" onClick={toggle} aria-hidden />
          <div className="absolute right-0 mt-2 w-80 overflow-hidden rounded-3xl border bg-card shadow-lg">
            <p className="border-b px-4 py-3 text-sm font-semibold">{t("Messages")}</p>
            {items.length === 0 ? (
              <p className="px-4 py-6 text-center text-sm text-muted-foreground">
                {t("Nothing yet. Booking changes and reminders will show up here.")}
              </p>
            ) : (
              <ul className="max-h-96 divide-y overflow-y-auto">
                {items.map((n) => (
                  <li key={n.id} className={`px-4 py-3 text-sm ${n.read ? "" : "bg-accent/25"}`}>
                    <p>{n.body}</p>
                    <p className="mt-1 text-xs text-muted-foreground">{ago(n.created_at)}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
    </div>
  );
}
