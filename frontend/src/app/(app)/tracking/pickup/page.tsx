"use client";

import { RequireRole } from "@/lib/auth";
import { PickupPicker } from "@/components/learner/pickup-picker";

export default function PickupChoicePage() {
  return (
    <RequireRole roles={["LEARNER"]}>
      <div className="max-w-3xl space-y-6">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Where should we pick you up?</h1>
          <p className="text-sm text-muted-foreground">
            Drop a pin at your gate or search for it. The school plans the shortest pickup round
            from these spots, so the more exact it is, the less you wait.
          </p>
        </div>
        <PickupPicker />
      </div>
    </RequireRole>
  );
}
