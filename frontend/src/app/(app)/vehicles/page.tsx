"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import { RequireRole } from "@/lib/auth";
import type { PaginatedResponse, Vehicle } from "@/lib/types";
import { StatusBadge } from "@/components/status-badge";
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

function VehiclesContent() {
  const query = useQuery<PaginatedResponse<Vehicle>, ApiError>({
    queryKey: ["vehicles"],
    queryFn: () => apiFetch<PaginatedResponse<Vehicle>>("/api/vehicles"),
  });

  const vehicles = query.data?.results ?? [];
  const columnCount = 7;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Vehicles</h1>
        <p className="text-sm text-muted-foreground">
          Fleet vehicles, registration details, and current status.
        </p>
      </div>

      <div className="overflow-x-auto rounded-lg border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Registration</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Make / Model</TableHead>
              <TableHead>Dual control</TableHead>
              <TableHead>Odometer</TableHead>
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
          ) : vehicles.length === 0 ? (
            <TableEmptyState columns={columnCount} />
          ) : (
            <TableBody>
              {vehicles.map((vehicle) => (
                <TableRow key={vehicle.id}>
                  <TableCell className="font-medium">{vehicle.name}</TableCell>
                  <TableCell className="font-mono text-xs">
                    {vehicle.registration_number}
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline">{vehicle.vehicle_type}</Badge>
                  </TableCell>
                  <TableCell>{vehicle.make_model}</TableCell>
                  <TableCell>
                    <Badge variant={vehicle.is_dual_control ? "secondary" : "outline"}>
                      {vehicle.is_dual_control ? "Yes" : "No"}
                    </Badge>
                  </TableCell>
                  <TableCell className="whitespace-nowrap">
                    {vehicle.odometer_km.toLocaleString("en-IN")} km
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={vehicle.status} />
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

export default function VehiclesPage() {
  return (
    <RequireRole roles={["OWNER", "STAFF", "INSTRUCTOR", "MECHANIC"]}>
      <VehiclesContent />
    </RequireRole>
  );
}
