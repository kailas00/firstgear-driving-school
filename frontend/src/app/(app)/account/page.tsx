"use client";

import { useMe } from "@/lib/auth";
import { useT } from "@/lib/i18n";
import { Skeleton } from "@/components/ui/skeleton";
import { RemindersCard } from "@/components/account/reminders-card";

export default function AccountPage() {
  const { data: me, isLoading } = useMe();
  const t = useT();
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">{t("Your account")}</h1>
        <p className="text-sm text-muted-foreground">{t("Choose how the school reaches you.")}</p>
      </div>
      {isLoading || !me ? (
        <Skeleton className="h-64 w-full rounded-3xl" />
      ) : (
        // key resets the email box when the saved email changes
        <RemindersCard key={me.email ?? ""} me={me} />
      )}
    </div>
  );
}
