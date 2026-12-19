import { Suspense } from "react";
import Link from "next/link";
import { ArrowLeft, CarFront } from "lucide-react";
import { PublicEnquiryForm } from "@/components/public/enquiry-form";
import { Skeleton } from "@/components/ui/skeleton";

export default function EnquirePage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="mx-auto flex max-w-4xl items-center justify-between px-5 py-6">
        <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight">
          <CarFront className="size-5 text-brand-olive" />
          <span>FirstGear</span>
        </Link>
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          <span>Home</span>
        </Link>
      </header>

      <main className="mx-auto max-w-3xl space-y-8 px-5 pb-16 pt-2">
        <div className="space-y-3">
          <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-brand-olive">
            Pune · 6 AM to 8 PM daily
          </p>
          <h1 className="text-4xl font-semibold leading-[1.05] tracking-tight sm:text-5xl">
            Book your{" "}
            <span className="rounded-xl bg-accent px-2 py-0.5 text-accent-foreground">
              trial
            </span>
            <br />
            in under a minute.
          </h1>
          <p
            data-tour="free-trial"
            className="inline-flex items-center gap-2 rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-accent-foreground"
          >
            Your trial lesson is free. No payment, no lesson credits used.
          </p>
          <p className="max-w-xl text-base text-muted-foreground">
            Tell us what you want to learn. Our reception team calls back within
            30 working minutes to answer questions and confirm your instructor.
          </p>
        </div>

        <Suspense fallback={<Skeleton className="h-[540px] w-full rounded-3xl" />}>
          <PublicEnquiryForm />
        </Suspense>
      </main>
    </div>
  );
}
