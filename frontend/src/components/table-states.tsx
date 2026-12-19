import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  TableBody,
  TableCell,
  TableRow,
} from "@/components/ui/table";

export function TableLoadingRows({
  columns,
  rows = 5,
}: {
  columns: number;
  rows?: number;
}) {
  return (
    <TableBody>
      {Array.from({ length: rows }).map((_, rowIdx) => (
        <TableRow key={rowIdx}>
          {Array.from({ length: columns }).map((__, colIdx) => (
            <TableCell key={colIdx}>
              <Skeleton className="h-4 w-full max-w-32" />
            </TableCell>
          ))}
        </TableRow>
      ))}
    </TableBody>
  );
}

export function TableEmptyState({ columns }: { columns: number }) {
  return (
    <TableBody>
      <TableRow>
        <TableCell
          colSpan={columns}
          className="h-24 text-center text-muted-foreground"
        >
          No records yet
        </TableCell>
      </TableRow>
    </TableBody>
  );
}

export function TableErrorState({
  columns,
  message,
  onRetry,
}: {
  columns: number;
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <TableBody>
      <TableRow>
        <TableCell colSpan={columns} className="h-28 text-center">
          <div className="flex flex-col items-center gap-2">
            <p className="text-sm text-destructive">
              {message || "Failed to load records."}
            </p>
            {onRetry && (
              <Button variant="outline" size="sm" onClick={onRetry}>
                Retry
              </Button>
            )}
          </div>
        </TableCell>
      </TableRow>
    </TableBody>
  );
}
