"use client";

import { useState, type DragEvent, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldCheck, Upload } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import type { Learner, PaginatedResponse } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils";

const DOC_TYPES = [
  { value: "AADHAAR", label: "Aadhaar" },
  { value: "ADDRESS_PROOF", label: "Address proof" },
  { value: "PHOTO", label: "Photo" },
  { value: "LEARNER_LICENCE", label: "Learner licence" },
  { value: "OTHER", label: "Other" },
] as const;

const DOC_TYPE_LABELS = Object.fromEntries(
  DOC_TYPES.map((d) => [d.value, d.label])
);

function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith("csrftoken="));
  return match ? decodeURIComponent(match.slice("csrftoken=".length)) : null;
}

export function VaultUploadCard() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const isStaff = me?.role === "OWNER" || me?.role === "STAFF";

  const learnersQuery = useQuery<PaginatedResponse<Learner>, ApiError>({
    queryKey: ["learners"],
    queryFn: () => apiFetch<PaginatedResponse<Learner>>("/api/learners"),
    enabled: isStaff,
  });

  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [docType, setDocType] = useState<string>("AADHAAR");
  const [learnerId, setLearnerId] = useState<string>("");
  const [aadhaarNumber, setAadhaarNumber] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const learners = learnersQuery.data?.results ?? [];
  const learnerLabels = Object.fromEntries(
    learners.map((l) => [l.id, `${l.full_name} (${l.username})`])
  );

  const uploadMutation = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error("Choose a PDF, JPEG, or PNG file.");
      const form = new FormData();
      form.append("file", file);
      form.append("doc_type", docType);
      if (isStaff && learnerId) form.append("learner_id", learnerId);
      if (docType === "AADHAAR" && aadhaarNumber.trim()) {
        form.append("aadhaar_number", aadhaarNumber.replace(/\s+/g, ""));
      }
      const headers = new Headers();
      const csrf = getCsrfToken();
      if (csrf) headers.set("X-CSRFToken", csrf);

      const res = await fetch("/api/vault/documents", {
        method: "POST",
        headers,
        body: form,
        credentials: "include",
      });
      if (!res.ok) {
        let msg = `Upload failed (${res.status})`;
        try {
          const data = await res.json();
          if (data?.detail) msg = String(data.detail);
        } catch {
          // ignore non-JSON
        }
        throw new Error(msg);
      }
      return res.json();
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["vault-documents"] });
      toast.success("Encrypted and stored in vault");
      setFile(null);
      setAadhaarNumber("");
      setError(null);
    },
    onError: (err: Error) => {
      setError(err.message);
    },
  });

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) setFile(dropped);
  }

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    uploadMutation.mutate();
  }

  return (
    <Card className="rounded-3xl">
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle className="text-lg">Upload encrypted document</CardTitle>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-accent/60 px-3 py-1 text-xs font-medium text-foreground">
          <ShieldCheck className="size-3.5 text-brand-olive" />
          AES-256-GCM + ML-KEM-768
        </span>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            className={cn(
              "flex flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed p-6 text-center transition-colors",
              dragging
                ? "border-brand-olive bg-accent/20"
                : "border-border bg-background"
            )}
          >
            <Upload className="size-5 text-muted-foreground" />
            <p className="text-sm font-medium">
              {file ? file.name : "Drop PDF, JPEG or PNG here (max 5 MB)"}
            </p>
            <input
              id="vault-file"
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="text-xs text-muted-foreground"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Document type</Label>
              <Select
                value={docType}
                items={DOC_TYPE_LABELS}
                onValueChange={(v) => {
                  if (v) setDocType(v);
                }}
              >
                <SelectTrigger className="w-full rounded-xl">
                  <SelectValue placeholder="Type" />
                </SelectTrigger>
                <SelectContent>
                  {DOC_TYPES.map((d) => (
                    <SelectItem key={d.value} value={d.value}>
                      {d.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {isStaff && (
              <div className="space-y-1.5">
                <Label>Learner</Label>
                <Select
                  value={learnerId}
                  items={learnerLabels}
                  onValueChange={(v) => setLearnerId(v ?? "")}
                >
                  <SelectTrigger className="w-full rounded-xl">
                    <SelectValue placeholder="Select learner" />
                  </SelectTrigger>
                  <SelectContent>
                    {learners.map((l) => (
                      <SelectItem key={l.id} value={l.id}>
                        {l.full_name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            )}
          </div>

          {docType === "AADHAAR" && (
            <div className="space-y-1.5">
              <Label htmlFor="vault-aadhaar">
                Aadhaar number (only last 4 digits stored)
              </Label>
              <Input
                id="vault-aadhaar"
                inputMode="numeric"
                placeholder="1234 5678 9012"
                maxLength={14}
                value={aadhaarNumber}
                onChange={(e) => setAadhaarNumber(e.target.value)}
                className="rounded-xl"
              />
            </div>
          )}

          {error && (
            <p
              role="alert"
              className="rounded-xl border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
            >
              {error}
            </p>
          )}

          <Button
            type="submit"
            className="rounded-full"
            disabled={!file || uploadMutation.isPending || (isStaff && !learnerId)}
          >
            {uploadMutation.isPending ? "Encrypting..." : "Encrypt & upload"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
