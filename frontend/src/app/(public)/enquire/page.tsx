import { Suspense } from "react";
import Link from "next/link";
import { ArrowLeft, CarFront } from "lucide-react";
import { PublicEnquiryForm } from "@/components/public/enquiry-form";
import { Skeleton } from "@/components/ui/skeleton";

export default function EnquirePage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="mx-auto flex max-w-3xl items-center justify-between px-5 py-6">
        <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight">
          <CarFront className="size-5 text-brand-olive" />
          <span>FirstGear</span>
        </Link>
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          <span>Back</span>
        </Link>
      </header>

      <main className="mx-auto max-w-3xl space-y-8 px-5 pb-16 pt-2">
        <div className="space-y-2">
          <h1 className="text-4xl font-semibold tracking-tight">
            Book a free trial or ask a question
          </h1>
          <p className="max-w-xl text-base text-muted-foreground">
            No payment required. Send a question or pick a day and time for a free trial, and our team will get back to you.
          </p>
        </div>

        <Suspense fallback={<Skeleton className="h-[540px] w-full rounded-3xl" />}>
          <PublicEnquiryForm />
        </Suspense>
      </main>
    </div>
  );
}
