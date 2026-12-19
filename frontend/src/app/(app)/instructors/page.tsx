"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import type { Instructor, PaginatedResponse } from "@/lib/types";
import { ActiveBadge } from "@/components/status-badge";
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

function InstructorsContent() {
  const query = useQuery<PaginatedResponse<Instructor>, ApiError>({
    queryKey: ["instructors"],
    queryFn: () => apiFetch<PaginatedResponse<Instructor>>("/api/instructors"),
  });

  const instructors = query.data?.results ?? [];
  const columnCount = 6;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Instructors</h1>
        <p className="text-sm text-muted-foreground">
          Instructor roster, shifts, and vehicle capabilities.
        </p>
      </div>

      <div className="overflow-x-auto rounded-lg border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Full name</TableHead>
              <TableHead>Gender</TableHead>
              <TableHead>Phone</TableHead>
              <TableHead>Shift</TableHead>
              <TableHead>Teaches</TableHead>
              <TableHead>Status</TableHead>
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
          ) : instructors.length === 0 ? (
            <TableEmptyState columns={columnCount} />
          ) : (
            <TableBody>
              {instructors.map((instructor) => (
                <TableRow key={instructor.id}>
                  <TableCell className="font-medium">
                    {instructor.full_name}
                  </TableCell>
                  <TableCell>{instructor.gender}</TableCell>
                  <TableCell>{instructor.phone}</TableCell>
                  <TableCell>
                    <Badge variant="outline">{instructor.shift}</Badge>
                  </TableCell>
                  <TableCell>
                    <div className="flex flex-wrap gap-1">
                      {instructor.teaches_car && (
                        <Badge variant="secondary">Car</Badge>
                      )}
                      {instructor.teaches_scooter && (
                        <Badge variant="secondary">Scooter</Badge>
                      )}
                      {!instructor.teaches_car &&
                        !instructor.teaches_scooter && (
                          <span className="text-muted-foreground">—</span>
                        )}
                    </div>
                  </TableCell>
                  <TableCell>
                    <ActiveBadge isActive={instructor.is_active} />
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

export default function InstructorsPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF"]}>
      <InstructorsContent />
    </RequireRole>
  );
}
