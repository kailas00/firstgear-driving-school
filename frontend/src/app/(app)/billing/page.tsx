import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

// TODO(core): Implement GST billing, instalments, and payments screen.
export default function BillingPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">Billing</h1>
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Coming soon</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          Billing is part of the core build and has not been implemented yet.
        </CardContent>
      </Card>
    </div>
  );
}
