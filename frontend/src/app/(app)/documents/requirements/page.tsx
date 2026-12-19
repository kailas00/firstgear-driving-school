"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { apiFetch, ApiError } from "@/lib/api";
import { useMe } from "@/lib/auth";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface Course {
  id: string;
  name: string;
  code: string;
}

interface Requirement {
  id: string;
  course: string;
  doc_type: string;
  label: string;
  required: boolean;
  applies_to: string;
  sort_order: number;
}

export default function DocumentRequirementsPage() {
  const { data: me } = useMe();
  const qc = useQueryClient();
  const [course, setCourse] = useState("");
  const [docType, setDocType] = useState("AADHAAR");
  const [label, setLabel] = useState("");
  const [appliesTo, setAppliesTo] = useState("ALL");

  const { data: courses = [] } = useQuery<Course[]>({
    queryKey: ["courses"],
    queryFn: async () => {
      const res = await apiFetch<Course[] | { results: Course[] }>("/api/courses");
      return Array.isArray(res) ? res : res.results;
    },
  });

  const { data: reqs = [] } = useQuery<Requirement[]>({
    queryKey: ["doc-req-config"],
    queryFn: async () => {
      const res = await apiFetch<Requirement[] | { results: Requirement[] }>(
        "/api/vault/requirement-config"
      );
      return Array.isArray(res) ? res : res.results;
    },
    enabled: me?.role === "OWNER",
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/vault/requirement-config", {
        method: "POST",
        body: JSON.stringify({
          course: course || courses[0]?.id,
          doc_type: docType,
          label,
          applies_to: appliesTo,
          required: true,
        }),
      }),
    onSuccess: () => {
      toast.success("Requirement saved.");
      setLabel("");
      qc.invalidateQueries({ queryKey: ["doc-req-config"] });
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Could not save."),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/api/vault/requirement-config/${id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["doc-req-config"] }),
  });

  if (me && me.role !== "OWNER") {
    return (
      <Card>
        <CardContent className="py-8 text-sm text-muted-foreground">
          Only the school owner can edit document requirements.
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
          Owner config
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">Document requirements</h1>
        <p className="text-sm text-muted-foreground">
          Changes apply only to enrolments created afterwards; existing checklists stay unchanged.
        </p>
      </div>

      <Card className="rounded-3xl">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <Plus className="size-4" />
            Add requirement
          </CardTitle>
          <CardDescription>Choose the course, document type, and who it applies to.</CardDescription>
        </CardHeader>
        <CardContent>
          <form
            className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
            onSubmit={(e) => {
              e.preventDefault();
              createMutation.mutate();
            }}
          >
            <div className="space-y-1.5">
              <Label>Course</Label>
              <select
                className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                value={course || courses[0]?.id || ""}
                onChange={(e) => setCourse(e.target.value)}
              >
                {courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <Label>Document type</Label>
              <select
                className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
              >
                <option value="AADHAAR">Aadhaar / ID Proof</option>
                <option value="ADDRESS_PROOF">Address Proof</option>
                <option value="PHOTO">Photograph</option>
                <option value="LEARNER_LICENCE">Learner Licence</option>
                <option value="OTHER">Other (e.g. Guardian consent)</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <Label>Applies to</Label>
              <select
                className="h-9 w-full rounded-md border bg-background px-3 text-sm"
                value={appliesTo}
                onChange={(e) => setAppliesTo(e.target.value)}
              >
                <option value="ALL">All learners</option>
                <option value="UNDER_18">Under 18 only</option>
                <option value="HAS_LL">Has learner licence</option>
                <option value="HAS_DRIVING_LICENCE">Has driving licence</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <Label>Label</Label>
              <Input
                required
                placeholder="Identity proof"
                value={label}
                onChange={(e) => setLabel(e.target.value)}
              />
            </div>
            <div className="sm:col-span-2 lg:col-span-4">
              <Button type="submit" className="rounded-full" disabled={createMutation.isPending}>
                Save requirement
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <div className="space-y-2">
        {reqs.map((r) => (
          <Card key={r.id} className="rounded-3xl">
            <CardContent className="flex items-center justify-between gap-4 py-4">
              <div>
                <p className="font-medium">{r.label}</p>
                <div className="mt-1 flex gap-2">
                  <Badge variant="outline">{r.doc_type}</Badge>
                  <Badge variant="secondary">{r.applies_to}</Badge>
                </div>
              </div>
              <Button
                size="icon-sm"
                variant="ghost"
                onClick={() => deleteMutation.mutate(r.id)}
                aria-label="Delete requirement"
              >
                <Trash2 className="size-4 text-destructive" />
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
