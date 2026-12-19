"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Lock, ShieldAlert, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { VaultUploadCard } from "@/components/vault/vault-upload-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

interface VaultDoc {
  id: string;
  learner: string;
  learner_name: string;
  doc_type: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  alg: string;
  key_version: number | null;
  aadhaar_last4: string;
  masked_aadhaar: string;
  erased_at: string | null;
  is_erased: boolean;
  created_at: string;
}

function DocumentsContent() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const canUpload =
    me?.role === "OWNER" || me?.role === "STAFF" || me?.role === "LEARNER";
  const isOwner = me?.role === "OWNER";

  const docsQuery = useQuery<VaultDoc[], ApiError>({
    queryKey: ["vault-documents"],
    queryFn: () => apiFetch<VaultDoc[]>("/api/vault/documents"),
    retry: (count, err) => (err.status === 403 ? false : count < 1),
  });

  const eraseMutation = useMutation<VaultDoc, ApiError, string>({
    mutationFn: (id) =>
      apiFetch<VaultDoc>(`/api/vault/documents/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["vault-documents"] });
      toast.success("Document cryptographically erased");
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
          <h1 className="text-2xl font-semibold">Access denied</h1>
          <p className="text-sm text-muted-foreground">
            You do not have permission to view encrypted learner documents.
            Every blocked attempt is logged.
          </p>
        </CardContent>
      </Card>
    );
  }

  const docs = docsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
          Security showcase · DPDP 2023
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">
          Encrypted document vault
        </h1>
        <p className="text-sm text-muted-foreground">
          Plaintext never touches disk. Each file is sealed with AES-256-GCM and
          its key is wrapped with hybrid X25519 + ML-KEM-768.
        </p>
      </div>

      {canUpload && <VaultUploadCard />}

      <div className="space-y-3">
        {docsQuery.isLoading ? (
          <Skeleton className="h-28 w-full rounded-3xl" />
        ) : docs.length === 0 ? (
          <p className="rounded-3xl border bg-card p-8 text-center text-sm text-muted-foreground">
            No documents in the vault yet.
          </p>
        ) : (
          docs.map((doc) => (
            <Card key={doc.id} className="rounded-3xl">
              <CardContent className="flex flex-col gap-4 pt-6 sm:flex-row sm:items-center sm:justify-between">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold">{doc.original_filename}</span>
                    <Badge variant="secondary" className="rounded-full">
                      {doc.doc_type.replace(/_/g, " ")}
                    </Badge>
                    {doc.is_erased ? (
                      <Badge variant="destructive" className="rounded-full">
                        Erased
                      </Badge>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full bg-accent px-2.5 py-0.5 text-[11px] font-semibold text-accent-foreground">
                        <Lock className="size-3" />
                        Encrypted · post-quantum protected
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {doc.learner_name} · {(doc.size_bytes / 1024).toFixed(1)} KB
                    {doc.masked_aadhaar ? ` · Aadhaar ${doc.masked_aadhaar}` : ""}
                  </p>
                </div>

                {!doc.is_erased && (
                  <div className="flex items-center gap-2">
                    <a
                      href={`/api/vault/documents/${doc.id}/download`}
                      className="inline-flex items-center gap-1.5 rounded-full border border-border bg-background px-4 py-1.5 text-sm font-medium hover:bg-muted"
                    >
                      <Download className="size-3.5" />
                      <span>Download</span>
                    </a>
                    {isOwner && (
                      <Button
                        size="sm"
                        variant="outline"
                        className="rounded-full text-destructive"
                        disabled={eraseMutation.isPending}
                        onClick={() => eraseMutation.mutate(doc.id)}
                      >
                        <Trash2 className="size-3.5" />
                        <span>Erase</span>
                      </Button>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}

export default function DocumentsPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "LEARNER", "PARENT", "INSTRUCTOR", "MECHANIC"]}>
      <DocumentsContent />
    </RequireRole>
  );
}
