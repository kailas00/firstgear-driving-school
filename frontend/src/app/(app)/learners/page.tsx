"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import type { Learner } from "@/lib/types";
import {
  TableEmptyState,
  TableErrorState,
  TableLoadingRows,
} from "@/components/table-states";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

function LearnersContent() {
  const [search, setSearch] = useState("");
  const q = search.trim();

  const query = useQuery<Learner[], ApiError>({
    queryKey: ["learners-search", q],
    queryFn: () =>
      apiFetch<Learner[]>(
        `/api/privacy/learners/search${q ? `?q=${encodeURIComponent(q)}` : ""}`
      ),
  });

  const learners = query.data ?? [];
  const columnCount = 7;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand-olive">
            Directory
          </p>
          <h1 className="text-3xl font-semibold tracking-tight">Learners</h1>
          <p className="text-sm text-muted-foreground">
            Search by name or phone number (any format).
          </p>
        </div>
        <Input
          placeholder="Search name or 98765 43210"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="max-w-xs rounded-full bg-card px-4"
        />
      </div>

      <div className="overflow-x-auto rounded-3xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Full name</TableHead>
              <TableHead>Username</TableHead>
              <TableHead>Phone</TableHead>
              <TableHead>Date of birth</TableHead>
              <TableHead>Pickup address</TableHead>
              <TableHead>Female instructor</TableHead>
              <TableHead className="text-right">Action</TableHead>
            </TableRow>
          </TableHeader>

          {query.isLoading ? (
            <TableLoadingRows columns={columnCount} />
          ) : query.isError ? (
            <TableErrorState
              columns={columnCount}
              message={query.error?.message}
              onRetry={() => query.refetch()}
            />
          ) : learners.length === 0 ? (
            <TableEmptyState columns={columnCount} />
          ) : (
            <TableBody>
              {learners.map((learner) => (
                <TableRow key={learner.id}>
                  <TableCell className="font-medium">
                    {learner.full_name}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {learner.username}
                  </TableCell>
                  <TableCell>{learner.phone || "—"}</TableCell>
                  <TableCell>{learner.date_of_birth || "—"}</TableCell>
                  <TableCell>{learner.pickup_address || "—"}</TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        learner.prefers_female_instructor
                          ? "default"
                          : "outline"
                      }
                      className="rounded-full"
                    >
                      {learner.prefers_female_instructor ? "Yes" : "No"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <Link
                      href={`/learners/${learner.id}`}
                      className="rounded-full border border-border px-3 py-1 text-xs font-medium hover:bg-muted"
                    >
                      View
                    </Link>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          )}
        </Table>
      </div>
    </div>
  );
}

export default function LearnersPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF"]}>
      <LearnersContent />
    </RequireRole>
  );
}
