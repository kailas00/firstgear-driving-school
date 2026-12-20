"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { useT } from "@/lib/i18n";

/** A plain "Back to home" link for pages people can reach with no history behind them. */
export function BackHomeLink() {
  const t = useT();
  return (
    <Link
      href="/"
      className="inline-flex w-fit items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
    >
      <ArrowLeft className="size-4" />
      {t("Back to home")}
    </Link>
  );
}
