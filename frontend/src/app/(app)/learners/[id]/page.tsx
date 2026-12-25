"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Download } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole, useMe } from "@/lib/auth";
import { formatPaise } from "@/lib/money";
import { StatusBadge } from "@/components/status-badge";
import { statusLabel, lessonKind, codeLabel } from "@/lib/labels";
import { EnrollPanel } from "@/components/learner/enroll-panel";
import { PickupPicker } from "@/components/learner/pickup-picker";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

interface OverviewResponse {
  profile: {
    id: string;
    username: string;
    full_name: string;
    phone_masked: string;
    phone?: string;
    email?: string;
    email_reminders?: boolean;
    email_verified?: boolean;
    date_of_birth: string | null;
    pickup_address: string;
    prefers_female_instructor: boolean;
  };
  parents?: { id: string; name: string; phone_masked: string; phone?: string }[];
  enrollments?: {
    id: string;
    course_name: string;
    status: string;
    lessons_used: number;
    lessons_total: number;
    start_date: string;
  }[];
  lessons: {
    id: string;
    start: string;
    end: string;
    kind: string;
    status: string;
    instructor_name: string;
    vehicle_name: string;
  }[];
  licence?: {
    stage: string;
    ll_number: string;
    ll_issued_on: string | null;
    ll_expires_on: string | null;
    dl_test_date: string | null;
  } | null;
  documents?: {
    id: string;
    doc_type: string;
    original_filename: string;
    aadhaar_masked: string;
    erased_at: string | null;
    created_at: string;
  }[];
  invoices?: {
    id: string;
    number: string | null;
    status: string;
    total_paise: number;
  }[];
  history?: {
    enquiry_id: string;
    source: string;
    status: string;
    notes: string;
    activities: { kind: string; summary: string; created_at: string }[];
  }[];
}

function Learner360Content() {
  const params = useParams<{ id: string }>();
  const id = params?.id ?? "";
  const { data: me } = useMe();
  const isStaffViewer = me?.role === "OWNER" || me?.role === "STAFF";
  const canExport =
    me?.role === "OWNER" || me?.role === "LEARNER" || me?.role === "PARENT";

  const query = useQuery<OverviewResponse, ApiError>({
    queryKey: ["learner-360", id],
    queryFn: () => apiFetch<OverviewResponse>(`/api/privacy/learners/${id}/overview`),
    enabled: Boolean(id),
    retry: (c, err) => (err.status === 403 ? false : c < 1),
  });

  if (query.isLoading) {
    return <Skeleton className="h-64 w-full rounded-3xl" />;
  }

  if (query.isError || !query.data) {
    return (
      <Card className="mx-auto max-w-lg rounded-3xl border-destructive/40">
        <CardContent className="py-10 text-center text-sm text-destructive">
          {query.error?.message ?? "Access denied."}
        </CardContent>
      </Card>
    );
  }

  const d = query.data;

  return (
    <div className="space-y-6">
      <Link
        href="/learners"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" />
        <span>Back to learners</span>
      </Link>

      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">
            {d.profile.full_name}
          </h1>
          <p className="text-sm text-muted-foreground">
            {d.profile.phone ? (
              <a href={`tel:${d.profile.phone}`} className="underline underline-offset-2">
                {d.profile.phone}
              </a>
            ) : (
              d.profile.phone_masked || "No phone"
            )}{" "}
            · {d.profile.pickup_address || "No pickup set"}
          </p>
          {d.profile.email !== undefined && (
            <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
              {d.profile.email ? (
                <>
                  <span>{d.profile.email}</span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                      !d.profile.email_verified
                        ? "bg-amber-100 text-amber-800"
                        : d.profile.email_reminders === false
                          ? "bg-muted text-muted-foreground"
                          : "bg-green-100 text-green-800"
                    }`}
                  >
                    {!d.profile.email_verified
                      ? "Not confirmed"
                      : d.profile.email_reminders === false
                        ? "Reminders off"
                        : "Confirmed"}
                  </span>
                </>
              ) : (
                <span>No email on file</span>
              )}
            </p>
          )}
        </div>

        {canExport && (
          <a
            href={`/api/privacy/learners/${id}/export`}
            className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <Download className="size-4" />
            <span>Export data (DPDP)</span>
          </a>
        )}
      </div>

      <Tabs defaultValue="overview">
        <TabsList className="flex-wrap">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="lessons">Lessons</TabsTrigger>
          <TabsTrigger value="licence">Licence</TabsTrigger>
          <TabsTrigger value="documents">Documents</TabsTrigger>
          <TabsTrigger value="payments">Payments</TabsTrigger>
          <TabsTrigger value="history">History</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <Card className="rounded-3xl">
            <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
              <div>
                <p className="text-xs text-muted-foreground">Date of birth</p>
                <p className="font-medium">{d.profile.date_of_birth || "—"}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Female instructor preference</p>
                <Badge variant="secondary" className="rounded-full">
                  {d.profile.prefers_female_instructor ? "Yes" : "No"}
                </Badge>
              </div>
              {(d.parents ?? []).map((p) => (
                <div key={p.id}>
                  <p className="text-xs text-muted-foreground">Linked parent</p>
                  <p className="font-medium">
                    {p.name} ({p.phone || p.phone_masked})
                  </p>
                </div>
              ))}
              {isStaffViewer && (() => {
                const enr = d.enrollments ?? [];
                const waiting = enr.find((e) => e.status === "PENDING_PAYMENT");
                if (waiting) {
                  return (
                    <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900 sm:col-span-2">
                      Waiting for first payment of {waiting.course_name}. Take the payment on the bill, or ask them to cancel it.
                    </div>
                  );
                }
                return enr.some((e) => e.status === "ACTIVE") ? null : (
                  <div className="sm:col-span-2">
                    <EnrollPanel learnerId={d.profile.id} />
                  </div>
                );
              })()}
              {(d.enrollments ?? []).map((e) => (
                <div key={e.id}>
                  <p className="text-xs text-muted-foreground">{e.course_name}</p>
                  <p className="font-medium tabular-nums">
                    {e.lessons_used}/{e.lessons_total} hours used · {statusLabel(e.status)}
                  </p>
                </div>
              ))}
            </CardContent>
          </Card>
        {isStaffViewer && (
          <div className="space-y-3 rounded-3xl border bg-card p-5">
            <div>
              <p className="text-sm font-semibold">Pickup spot</p>
              <p className="text-xs text-muted-foreground">
                Where the car picks this learner up. The shortest pickup round is planned from these pins.
              </p>
            </div>
            <PickupPicker learnerId={d.profile.id} />
          </div>
        )}
        </TabsContent>

        <TabsContent value="lessons" className="space-y-2.5">
          {d.lessons.length === 0 ? (
            <p className="text-sm text-muted-foreground">No lessons yet.</p>
          ) : (
            d.lessons.map((l) => (
              <Card key={l.id} className="rounded-2xl">
                <CardContent className="flex items-center justify-between py-4 text-sm">
                  <div>
                    <p className="font-medium">
                      {new Date(l.start).toLocaleString("en-IN")}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {l.instructor_name} · {l.vehicle_name} · {lessonKind(l.kind)}
                    </p>
                  </div>
                  <StatusBadge status={l.status} />
                </CardContent>
              </Card>
            ))
          )}
        </TabsContent>

        <TabsContent value="licence">
          <Card className="rounded-3xl">
            <CardContent className="space-y-1.5 text-sm">
              {d.licence ? (
                <>
                  <p className="font-semibold">{d.licence.stage.replace(/_/g, " ")}</p>
                  <p className="text-muted-foreground">LL: {d.licence.ll_number || "—"}</p>
                  <p className="text-muted-foreground">Issued: {d.licence.ll_issued_on || "—"}</p>
                  <p className="text-muted-foreground">Expires: {d.licence.ll_expires_on || "—"}</p>
                </>
              ) : (
                <p className="text-muted-foreground">No licence record yet.</p>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="documents" className="space-y-2.5">
          {(d.documents ?? []).length === 0 ? (
            <p className="text-sm text-muted-foreground">No documents uploaded.</p>
          ) : (
            (d.documents ?? []).map((doc) => (
              <Card key={doc.id} className="rounded-2xl">
                <CardContent className="flex items-center justify-between py-4 text-sm">
                  <div>
                    <p className="font-medium">{doc.original_filename}</p>
                    <p className="text-xs text-muted-foreground">
                      {doc.doc_type}
                      {doc.aadhaar_masked ? ` · ${doc.aadhaar_masked}` : ""}
                    </p>
                  </div>
                  <Badge variant={doc.erased_at ? "destructive" : "secondary"} className="rounded-full">
                    {doc.erased_at ? "Erased" : "Encrypted"}
                  </Badge>
                </CardContent>
              </Card>
            ))
          )}
        </TabsContent>

        <TabsContent value="payments" className="space-y-2.5">
          {(d.invoices ?? []).length === 0 ? (
            <p className="text-sm text-muted-foreground">No invoices yet.</p>
          ) : (
            (d.invoices ?? []).map((inv) => (
              <Card key={inv.id} className="rounded-2xl">
                <CardContent className="flex items-center justify-between py-4 text-sm">
                  <span className="font-medium">{inv.number || "Draft"}</span>
                  <div className="flex items-center gap-2">
                    <span className="tabular-nums">{formatPaise(inv.total_paise)}</span>
                    <StatusBadge status={inv.status} />
                  </div>
                </CardContent>
              </Card>
            ))
          )}
        </TabsContent>

        <TabsContent value="history" className="space-y-2.5">
          {(d.history ?? []).length === 0 ? (
            <p className="text-sm text-muted-foreground">No CRM history linked.</p>
          ) : (
            (d.history ?? []).map((h) => (
              <Card key={h.enquiry_id} className="rounded-2xl">
                <CardContent className="space-y-2 py-4 text-sm">
                  <p className="font-semibold">
                    {h.source} · {h.status}
                  </p>
                  {h.notes && <p className="text-xs text-muted-foreground">{h.notes}</p>}
                  <ul className="space-y-1 text-xs text-muted-foreground">
                    {h.activities.map((a, i) => (
                      <li key={i}>
                        {codeLabel(a.kind)}: {a.summary}
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            ))
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default function Learner360Page() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "LEARNER", "PARENT", "INSTRUCTOR"]}>
      <Learner360Content />
    </RequireRole>
  );
}
