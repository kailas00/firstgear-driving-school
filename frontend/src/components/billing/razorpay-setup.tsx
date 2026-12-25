"use client";

import { useT } from "@/lib/i18n";

/** Shown on the demo payment page: how a school switches to real payments. */
export function RazorpaySetup() {
  const t = useT();
  return (
    <details className="rounded-3xl border bg-card p-5 text-sm sm:p-6">
      <summary className="cursor-pointer font-semibold">{t("Running a real school? Connect Razorpay")}</summary>
      <ol className="mt-4 list-decimal space-y-3 pl-5 text-muted-foreground marker:text-foreground">
        <li>
          Create an account at razorpay.com. In test mode, open <strong className="text-foreground">Account &amp; Settings → API keys</strong> and
          generate a key.
        </li>
        <li>
          Put it in <code className="text-foreground">backend/.env</code>:
          <pre className="mt-2 overflow-x-auto rounded-2xl bg-muted p-4 text-xs text-foreground">
            {"RAZORPAY_KEY_ID=rzp_test_...\nRAZORPAY_KEY_SECRET=...\nRAZORPAY_WEBHOOK_SECRET=any-long-random-text"}
          </pre>
        </li>
        <li>
          Add a webhook in Razorpay for the event <code className="text-foreground">payment.captured</code>, with that same secret and this address:
          <pre className="mt-2 overflow-x-auto rounded-2xl bg-muted p-4 text-xs text-foreground">
            https://your-school.example/api/billing/webhooks/razorpay
          </pre>
        </li>
        <li>Turn on automatic capture in Razorpay&apos;s payment capture settings, then restart the backend.</li>
        <li>
          This page now opens Razorpay instead of the demo. When a test payment works, swap in the live keys and set{" "}
          <code className="text-foreground">DEMO_MODE=False</code>.
        </li>
      </ol>
    </details>
  );
}
