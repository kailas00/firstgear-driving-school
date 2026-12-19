import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

// TODO(core): Implement conflict-free lesson scheduling screen.
export default function SchedulePage() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">Schedule</h1>
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Coming soon</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          Scheduling is part of the core build and has not been implemented yet.
        </CardContent>
      </Card>
    </div>
  );
}
