"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { formatPaise } from "@/lib/money";
import type { Course, PaginatedResponse } from "@/lib/types";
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

function CoursesContent() {
  const query = useQuery<PaginatedResponse<Course>, ApiError>({
    queryKey: ["courses"],
    queryFn: () => apiFetch<PaginatedResponse<Course>>("/api/courses"),
  });

  const courses = query.data?.results ?? [];
  const columnCount = 8;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Courses</h1>
        <p className="text-sm text-muted-foreground">
          Driving packages, lesson counts, and pricing.
        </p>
      </div>

      <div className="overflow-x-auto rounded-lg border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Code</TableHead>
              <TableHead>Vehicle</TableHead>
              <TableHead>Price</TableHead>
              <TableHead>Pricing</TableHead>
              <TableHead>Lessons</TableHead>
              <TableHead>Extra lesson</TableHead>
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
          ) : courses.length === 0 ? (
            <TableEmptyState columns={columnCount} />
          ) : (
            <TableBody>
              {courses.map((course) => (
                <TableRow key={course.id}>
                  <TableCell className="font-medium">{course.name}</TableCell>
                  <TableCell className="font-mono text-xs text-muted-foreground">
                    {course.code}
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline">{course.vehicle_type}</Badge>
                  </TableCell>
                  <TableCell className="whitespace-nowrap">
                    {formatPaise(course.price_paise)}
                  </TableCell>
                  <TableCell className="whitespace-nowrap text-muted-foreground">
                    {course.pricing.replace(/_/g, " ")}
                  </TableCell>
                  <TableCell className="whitespace-nowrap">
                    {course.lesson_count !== null
                      ? `${course.lesson_count} × ${course.lesson_minutes} min`
                      : `${course.lesson_minutes} min`}
                  </TableCell>
                  <TableCell className="whitespace-nowrap">
                    {formatPaise(course.extra_lesson_price_paise)}
                  </TableCell>
                  <TableCell>
                    <ActiveBadge isActive={course.is_active} />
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

export default function CoursesPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF"]}>
      <CoursesContent />
    </RequireRole>
  );
}
