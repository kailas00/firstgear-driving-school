"use client";

import { useQuery } from "@tanstack/react-query";
import { codeLabel } from "@/lib/labels";
import { ApiError, apiFetch } from "@/lib/api";
import { CourseDialog } from "@/components/course-dialog";
import { RequireRole, useMe } from "@/lib/auth";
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
  const isOwner = useMe().data?.role === "OWNER";
  const query = useQuery<PaginatedResponse<Course>, ApiError>({
    queryKey: ["courses"],
    queryFn: () => apiFetch<PaginatedResponse<Course>>("/api/courses"),
  });

  const courses = query.data?.results ?? [];
  const columnCount = 8;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Courses</h1>
        <p className="text-sm text-muted-foreground">
          What the school sells, with hours and prices.
        </p>
      </div>

      <div className="overflow-x-auto rounded-lg border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Vehicle</TableHead>
              <TableHead>Price</TableHead>
              <TableHead>Paid</TableHead>
              <TableHead>Lessons</TableHead>
              <TableHead>Extra hour</TableHead>
              <TableHead>Status</TableHead>
              {isOwner && <TableHead className="sr-only">Edit</TableHead>}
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
                  <TableCell>
                    <Badge variant="outline">{codeLabel(course.vehicle_type)}</Badge>
                  </TableCell>
                  <TableCell className="whitespace-nowrap">
                    {formatPaise(course.price_paise)}
                  </TableCell>
                  <TableCell className="whitespace-nowrap text-muted-foreground">
                    {course.pricing === "PER_COURSE" ? "For the course" : "By the hour"}
                  </TableCell>
                  <TableCell className="whitespace-nowrap">
                    {course.lesson_count !== null
                      ? `${course.lesson_count} hours`
                      : "By the hour"}
                  </TableCell>
                  <TableCell className="whitespace-nowrap">
                    {formatPaise(course.extra_lesson_price_paise)}
                  </TableCell>
                  <TableCell>
                    <ActiveBadge isActive={course.is_active} />
                  </TableCell>
                  {isOwner && (
                    <TableCell className="text-right">
                      <CourseDialog course={course} />
                    </TableCell>
                  )}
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
