"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import type { Learner, PaginatedResponse } from "@/lib/types";
import {
  TableEmptyState,
  TableErrorState,
  TableLoadingRows,
} from "@/components/table-states";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

function LearnersContent() {
  const query = useQuery<PaginatedResponse<Learner>, ApiError>({
    queryKey: ["learners"],
    queryFn: () => apiFetch<PaginatedResponse<Learner>>("/api/learners"),
  });

  const learners = query.data?.results ?? [];
  const columnCount = 6;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Learners</h1>
        <p className="text-sm text-muted-foreground">
          Registered learners and pickup preferences.
        </p>
      </div>

      <div className="overflow-x-auto rounded-lg border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Full name</TableHead>
              <TableHead>Username</TableHead>
              <TableHead>Phone</TableHead>
              <TableHead>Date of birth</TableHead>
              <TableHead>Pickup address</TableHead>
              <TableHead>Female instructor</TableHead>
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
                  <TableCell>{learner.phone}</TableCell>
                  <TableCell>{learner.date_of_birth || "—"}</TableCell>
                  <TableCell>{learner.pickup_address || "—"}</TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        learner.prefers_female_instructor
                          ? "default"
                          : "outline"
                      }
                    >
                      {learner.prefers_female_instructor ? "Yes" : "No"}
                    </Badge>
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
