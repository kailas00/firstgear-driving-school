"use client";

import Link from "next/link";
import { ArrowLeft, CarFront } from "lucide-react";

export default function ForgotPasswordPage() {
  return (
    <div className="min-h-screen bg-background px-4 py-10 text-foreground">
      <div className="mx-auto max-w-md space-y-6">
        <Link href="/" className="inline-flex items-center gap-2 text-lg font-semibold tracking-tight">
          <CarFront className="size-5 text-brand-olive" />
          <span>FirstGear</span>
        </Link>

        <div className="space-y-4 rounded-3xl border bg-card p-6 sm:p-8">
          <h1 className="text-3xl font-semibold tracking-tight">Reset password</h1>
          <p className="text-sm text-muted-foreground">
            Ask FirstGear staff or your administrator to reset your password, or sign in with Google if your email is linked.
          </p>
          <Link
            href="/login"
            className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-full bg-primary text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90"
          >
            <ArrowLeft className="size-4" />
            <span>Back to log in</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
