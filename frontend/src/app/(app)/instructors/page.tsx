"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import { codeLabel } from "@/lib/labels";
import type { Instructor, PaginatedResponse, Vehicle } from "@/lib/types";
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

const SHIFT: Record<string, string> = { MORNING: "Morning", EVENING: "Evening", BOTH: "All day" };

function InstructorsContent() {
  const qc = useQueryClient();
  const query = useQuery<PaginatedResponse<Instructor>, ApiError>({
    queryKey: ["instructors"],
    queryFn: () => apiFetch<PaginatedResponse<Instructor>>("/api/instructors"),
  });
  const vehiclesQuery = useQuery<Vehicle[], ApiError>({
    queryKey: ["fleet-vehicles"],
    queryFn: async () => (await apiFetch<PaginatedResponse<Vehicle>>("/api/vehicles")).results,
  });

  const assignVehicle = useMutation({
    mutationFn: ({ id, vehicleId }: { id: string; vehicleId: string | null }) =>
      apiFetch<Instructor>(`/api/instructors/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ assigned_vehicle: vehicleId }),
      }),
    onSuccess: () => {
      toast.success("Usual car saved");
      qc.invalidateQueries({ queryKey: ["instructors"] });
      qc.invalidateQueries({ queryKey: ["instructor-overview"] });
    },
    onError: (err: ApiError) => toast.error(err.message),
  });

  const instructors = query.data?.results ?? [];
  const vehicles = vehiclesQuery.data ?? [];
  const columnCount = 7;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Instructors</h1>
        <p className="text-sm text-muted-foreground">
          Shifts, what each person teaches, and their usual car.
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
              <TableHead>Usual car</TableHead>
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
                  <TableCell>{codeLabel(instructor.gender)}</TableCell>
                  <TableCell>{instructor.phone}</TableCell>
                  <TableCell>
                    {SHIFT[instructor.shift] ?? instructor.shift}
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
                    <select
                      aria-label={`Assigned vehicle for ${instructor.full_name}`}
                      value={instructor.assigned_vehicle ?? ""}
                      disabled={assignVehicle.isPending}
                      onChange={(e) =>
                        assignVehicle.mutate({
                          id: instructor.id,
                          vehicleId: e.target.value || null,
                        })
                      }
                      className="h-9 rounded-xl border border-input bg-background px-2.5 text-xs"
                    >
                      <option value="">Any free car</option>
                      {vehicles.map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.name}, {v.make_model}
                        </option>
                      ))}
                    </select>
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
