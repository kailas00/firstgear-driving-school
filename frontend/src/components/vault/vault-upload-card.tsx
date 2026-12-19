"use client";

import { useState, type DragEvent, type FormEvent } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ShieldCheck, Upload } from "lucide-react";
import { toast } from "sonner";
import { useT } from "@/lib/i18n";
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
  { value: "AADHAAR", label: "Aadhaar card" },
  { value: "ADDRESS_PROOF", label: "Address proof" },
  { value: "PHOTO", label: "Photo" },
  { value: "LEARNER_LICENCE", label: "Learner's licence" },
  { value: "OTHER", label: "Other document" },
] as const;

const DOC_TYPE_LABELS = Object.fromEntries(
  DOC_TYPES.map((d) => [d.value, d.label]),
);

function getCsrfToken(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith("csrftoken="));
  return match ? decodeURIComponent(match.slice("csrftoken=".length)) : null;
}

export function VaultUploadCard() {
  const qc = useQueryClient();
  const t = useT();

  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [docType, setDocType] = useState<string>("AADHAAR");
  const [aadhaarNumber, setAadhaarNumber] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const uploadMutation = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error("Choose a photo or PDF first.");
      const form = new FormData();
      form.append("file", file);
      form.append("doc_type", docType);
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
      toast.success(t("Sent. The school will check it."));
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
        <CardTitle className="text-lg">{t("Send a document")}</CardTitle>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-accent/60 px-3 py-1 text-xs font-medium text-foreground">
          <ShieldCheck className="size-3.5 text-brand-olive" />
          {t("Stored locked")}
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
                : "border-border bg-background",
            )}
          >
            <Upload className="size-5 text-muted-foreground" />
            <p className="text-sm font-medium">
              {file ? file.name : t("Drop a photo or PDF here (up to 5 MB)")}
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
              <Label>{t("Which document is it?")}</Label>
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
                      {t(d.label)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {docType === "AADHAAR" && (
            <div className="space-y-1.5">
              <Label htmlFor="vault-aadhaar">
                {t("Aadhaar number (we only keep the last 4 digits)")}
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
            disabled={!file || uploadMutation.isPending}
          >
            {uploadMutation.isPending
              ? t("Sending...")
              : t("Send to the school")}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
