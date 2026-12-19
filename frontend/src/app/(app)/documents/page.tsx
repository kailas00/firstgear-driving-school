"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  Eye,
  Lock,
  RotateCcw,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { useT } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import { VaultUploadCard } from "@/components/vault/vault-upload-card";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

interface VaultDoc {
  id: string;
  learner: string;
  learner_name: string;
  doc_type: string;
  original_filename: string;
  size_bytes: number;
  masked_aadhaar: string;
  is_erased: boolean;
  status: string;
  review_note: string;
  opened_by_me: boolean;
  created_at: string;
}

type Filter = "tocheck" | "checked" | "newcopy" | "all";

const DOC_LABEL: Record<string, string> = {
  AADHAAR: "Aadhaar card",
  ADDRESS_PROOF: "Address proof",
  PHOTO: "Photo",
  LEARNER_LICENCE: "Learner's licence",
  OTHER: "Other document",
};

function bucket(d: VaultDoc): Exclude<Filter, "all"> {
  if (d.status === "VERIFIED") return "checked";
  if (d.status === "REJECTED" || d.status === "REPLACEMENT_REQUIRED")
    return "newcopy";
  return "tocheck";
}

const sentOn = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
});

function StatusPill({ doc }: { doc: VaultDoc }) {
  const t = useT();
  if (doc.is_erased)
    return (
      <span className="rounded-full bg-muted px-2.5 py-0.5 text-[11px] text-muted-foreground">
        {t("Erased")}
      </span>
    );
  const b = bucket(doc);
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold",
        b === "checked" && "bg-accent text-accent-foreground",
        b === "tocheck" && "bg-muted text-foreground",
        b === "newcopy" && "bg-destructive/10 text-destructive",
      )}
    >
      {b === "checked" && <CheckCircle2 className="size-3" />}
      {b === "checked"
        ? t("Checked")
        : b === "tocheck"
          ? t("Waiting to be checked")
          : t("New copy needed")}
    </span>
  );
}

function DocumentsContent() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const t = useT();
  const isStaff = me?.role === "OWNER" || me?.role === "STAFF";
  const isLearner = me?.role === "LEARNER";
  const isOwner = me?.role === "OWNER";

  const [filter, setFilter] = useState<Filter>("tocheck");
  const [search, setSearch] = useState("");
  const [opened, setOpened] = useState<Set<string>>(() => new Set());
  const [askingFor, setAskingFor] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const [last4, setLast4] = useState<Record<string, string>>({});

  const docsQuery = useQuery<VaultDoc[], ApiError>({
    queryKey: ["vault-documents"],
    queryFn: () => apiFetch<VaultDoc[]>("/api/vault/documents"),
    retry: (count, err) => (err.status === 403 ? false : count < 1),
  });

  const setStatus = useMutation<
    unknown,
    ApiError,
    { id: string; status: string; note?: string; aadhaar_last4?: string }
  >({
    mutationFn: ({ id, status, note, aadhaar_last4 }) =>
      apiFetch(`/api/vault/documents/${id}/status`, {
        method: "POST",
        body: JSON.stringify({ status, note: note ?? "", aadhaar_last4: aadhaar_last4 ?? "" }),
      }),
    onSuccess: (_d, vars) => {
      qc.invalidateQueries({ queryKey: ["vault-documents"] });
      setAskingFor(null);
      setReason("");
      toast.success(
        vars.status === "VERIFIED"
          ? "Marked as checked"
          : "Asked the learner for a new copy",
      );
    },
    onError: (err) => toast.error(err.message),
  });

  const eraseMutation = useMutation<VaultDoc, ApiError, string>({
    mutationFn: (id) =>
      apiFetch<VaultDoc>(`/api/vault/documents/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["vault-documents"] });
      toast.success("Document erased for good");
    },
    onError: (err) => toast.error(err.message),
  });

  if (docsQuery.error?.status === 403) {
    return (
      <Card className="mx-auto max-w-lg rounded-3xl border-destructive/40">
        <CardContent className="flex flex-col items-center gap-3 py-10 text-center">
          <div className="flex size-12 items-center justify-center rounded-full bg-destructive/10 text-destructive">
            <ShieldAlert className="size-6" />
          </div>
          <h1 className="text-3xl font-semibold tracking-tight">
            Access denied
          </h1>
          <p className="text-sm text-muted-foreground">
            You can&apos;t see learner documents. Every blocked attempt is
            logged.
          </p>
        </CardContent>
      </Card>
    );
  }

  // A learner who re-sends a document replaces the older copy of the same kind;
  // the older one only stays visible under "All".
  const raw = docsQuery.data ?? [];
  const isReplaced = (d: VaultDoc) =>
    raw.some(
      (o) =>
        o.id !== d.id &&
        !o.is_erased &&
        o.learner === d.learner &&
        o.doc_type === d.doc_type &&
        new Date(o.created_at) > new Date(d.created_at),
    );
  const all = raw.filter((d) => !isReplaced(d));
  const counts: Record<Filter, number> = {
    tocheck: all.filter((d) => !d.is_erased && bucket(d) === "tocheck").length,
    checked: all.filter((d) => !d.is_erased && bucket(d) === "checked").length,
    newcopy: all.filter((d) => !d.is_erased && bucket(d) === "newcopy").length,
    all: raw.length,
  };
  const q = search.trim().toLowerCase();
  const docs = isStaff
    ? (filter === "all"
        ? raw
        : all.filter((d) => !d.is_erased && bucket(d) === filter)
      ).filter((d) => !q || d.learner_name.toLowerCase().includes(q))
    : all;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">
            {isStaff ? t("Learner documents") : t("Your documents")}
          </h1>
          <p className="max-w-2xl text-sm text-muted-foreground">
            {isStaff
              ? t(
                  "Learners send their ID and licence here. Open each one, look at it, then mark it as checked or ask for a new copy.",
                )
              : t(
                  "Send your ID and licence here. The school checks them and you'll see the result below.",
                )}
          </p>
          <p className="mt-1 inline-flex items-center gap-1.5 text-xs text-muted-foreground">
            <Lock className="size-3.5 text-brand-olive" />
            {t(
              "Files are stored locked (encrypted). Only you and the school office can open them.",
            )}
          </p>
        </div>
        {isStaff && (
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t("Search learner name")}
            className="w-full max-w-xs rounded-full"
          />
        )}
      </div>

      {isLearner && <VaultUploadCard />}

      {isStaff && (
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["tocheck", t("To check")],
              ["newcopy", t("Waiting for a new copy")],
              ["checked", t("Checked")],
              ["all", t("All")],
            ] as [Filter, string][]
          ).map(([key, label]) => (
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
      )}

      {docsQuery.isLoading ? (
        <Skeleton className="h-28 w-full rounded-3xl" />
      ) : docs.length === 0 ? (
        <p className="rounded-3xl border bg-card p-8 text-center text-sm text-muted-foreground">
          {isStaff
            ? filter === "tocheck"
              ? t("Nothing to check right now.")
              : t("No documents here.")
            : t("You haven't sent any documents yet.")}
        </p>
      ) : (
        <ul className="divide-y rounded-3xl border bg-card">
          {docs.map((doc) => {
            const b = bucket(doc);
            const wasOpened = doc.opened_by_me || opened.has(doc.id);
            return (
              <li key={doc.id} className="space-y-3 px-5 py-4">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-medium">
                        {isStaff
                          ? doc.learner_name
                          : t(DOC_LABEL[doc.doc_type] ?? doc.doc_type)}
                      </span>
                      <StatusPill doc={doc} />
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {isStaff
                        ? `${DOC_LABEL[doc.doc_type] ?? doc.doc_type} · `
                        : ""}
                      {t("sent")} {sentOn.format(new Date(doc.created_at))} ·{" "}
                      {doc.original_filename}
                      {doc.masked_aadhaar
                        ? ` · Aadhaar ${doc.masked_aadhaar}`
                        : ""}
                    </p>
                    {doc.review_note && b === "newcopy" && (
                      <p className="text-sm text-destructive">
                        {t("Reason")}: {doc.review_note}
                      </p>
                    )}
                  </div>

                  {!doc.is_erased && (
                    <div className="flex flex-wrap items-center justify-end gap-2">
                      <a
                        href={`/api/vault/documents/${doc.id}/download?inline=1`}
                        target="_blank"
                        rel="noopener noreferrer"
                        onClick={() => {
                          setOpened((s) => new Set(s).add(doc.id));
                          setTimeout(
                            () =>
                              qc.invalidateQueries({
                                queryKey: ["vault-documents"],
                              }),
                            1500,
                          );
                        }}
                        className="inline-flex h-8 items-center gap-1.5 rounded-full border bg-background px-3.5 text-xs font-medium hover:bg-muted"
                      >
                        <Eye className="size-3.5" /> {t("Open")}
                      </a>
                      {isStaff && b !== "checked" && doc.doc_type === "AADHAAR" && !doc.masked_aadhaar && (
                        <input
                          aria-label={t("Last 4 digits on the card")}
                          placeholder={t("Last 4 digits")}
                          inputMode="numeric"
                          maxLength={4}
                          value={last4[doc.id] ?? ""}
                          onChange={(e) =>
                            setLast4((m) => ({ ...m, [doc.id]: e.target.value.replace(/\D/g, "") }))
                          }
                          className="h-8 w-28 rounded-full border bg-background px-3 text-xs"
                        />
                      )}
                      {isStaff && b !== "checked" && (
                        <Button
                          size="sm"
                          className="h-8 rounded-full text-xs"
                          disabled={
                            !wasOpened ||
                            setStatus.isPending ||
                            (doc.doc_type === "AADHAAR" && !doc.masked_aadhaar && (last4[doc.id] ?? "").length !== 4)
                          }
                          title={wasOpened ? undefined : t("Open it first")}
                          onClick={() =>
                            setStatus.mutate({ id: doc.id, status: "VERIFIED", aadhaar_last4: last4[doc.id] })
                          }
                        >
                          <CheckCircle2 className="size-3.5" />{" "}
                          {t("Looks fine, mark as checked")}
                        </Button>
                      )}
                      {isStaff && b !== "newcopy" && (
                        <Button
                          size="sm"
                          variant="outline"
                          className="h-8 rounded-full text-xs"
                          onClick={() => {
                            setAskingFor(askingFor === doc.id ? null : doc.id);
                            setReason("");
                          }}
                        >
                          <RotateCcw className="size-3.5" />{" "}
                          {t("Ask for a new copy")}
                        </Button>
                      )}
                      {isOwner && (
                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-8 rounded-full text-xs text-destructive"
                          disabled={eraseMutation.isPending}
                          onClick={() => {
                            if (
                              window.confirm(
                                t(
                                  "Erase this file for good? It can't be opened again.",
                                ),
                              )
                            )
                              eraseMutation.mutate(doc.id);
                          }}
                        >
                          <Trash2 className="size-3.5" /> {t("Erase")}
                        </Button>
                      )}
                    </div>
                  )}
                </div>
                {isStaff && !wasOpened && b === "tocheck" && !doc.is_erased && (
                  <p className="text-xs text-muted-foreground">
                    {t(
                      "Open it first to look at it, then you can mark it as checked.",
                    )}
                  </p>
                )}

                {askingFor === doc.id && (
                  <form
                    className="flex flex-col gap-2 rounded-2xl bg-muted p-3 sm:flex-row"
                    onSubmit={(e) => {
                      e.preventDefault();
                      setStatus.mutate({
                        id: doc.id,
                        status:
                          doc.status === "VERIFIED"
                            ? "REPLACEMENT_REQUIRED"
                            : "REJECTED",
                        note: reason.trim(),
                      });
                    }}
                  >
                    <Input
                      autoFocus
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                      placeholder={t(
                        "What's wrong? e.g. photo is blurry, name doesn't match",
                      )}
                      className="rounded-full bg-background"
                    />
                    <Button
                      type="submit"
                      size="sm"
                      className="rounded-full"
                      disabled={!reason.trim() || setStatus.isPending}
                    >
                      {t("Send to learner")}
                    </Button>
                  </form>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

export default function DocumentsPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "LEARNER", "PARENT"]}>
      <DocumentsContent />
    </RequireRole>
  );
}
