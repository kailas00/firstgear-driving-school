import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

// TODO(core): Implement encrypted document vault screen.
export default function DocumentsPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">Documents</h1>
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Coming soon</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          Documents are part of the core build and have not been implemented yet.
        </CardContent>
      </Card>
    </div>
  );
}
