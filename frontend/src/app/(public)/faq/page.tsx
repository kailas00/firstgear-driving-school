import Link from "next/link";
import { ArrowRight, CarFront, MessageCircle } from "lucide-react";
import { FAQ_ITEMS } from "@/content/faq";
import { SAMPLE_TESTIMONIALS } from "@/content/testimonials";

export default function FaqPage() {
  const waNumber = (process.env.NEXT_PUBLIC_SCHOOL_WHATSAPP || "").replace(/\D/g, "");
  const waHref = waNumber ? `https://wa.me/${waNumber}` : "/enquire";

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="mx-auto flex max-w-4xl items-center justify-between px-6 py-6">
        <Link href="/" className="flex items-center gap-2 text-lg font-semibold tracking-tight">
          <CarFront className="size-5 text-brand-olive" />
          <span>FirstGear</span>
        </Link>
        <div className="flex items-center gap-3">
          <Link href="/login" className="rounded-full border border-input px-4 py-2 text-sm font-medium hover:bg-muted">
            Log in
          </Link>
          <Link
            href="/enquire"
            className="rounded-full bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
          >
            Book a free trial
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-4xl space-y-12 px-6 pb-20 pt-6">
        <section className="space-y-6">
          <h1 className="text-3xl font-semibold tracking-tight">
            Common questions
          </h1>
          <div className="divide-y rounded-3xl border bg-card">
            {FAQ_ITEMS.map((item) => (
              <div key={item.question} className="p-6">
                <h2 className="text-base font-semibold">{item.question}</h2>
                <p className="mt-1.5 text-sm text-muted-foreground">{item.answer}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="space-y-4">
          <h2 className="text-xl font-semibold tracking-tight">Sample learner stories</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {SAMPLE_TESTIMONIALS.map((t) => (
              <div key={t.name} className="rounded-3xl border bg-card p-6">
                <p className="text-sm text-foreground">“{t.quote}”</p>
                <p className="mt-4 text-xs text-muted-foreground">
                  {t.name}, {t.course} (sample)
                </p>
              </div>
            ))}
          </div>
        </section>

        <section className="flex flex-wrap items-center justify-between gap-6 rounded-3xl border bg-card p-8">
          <div className="space-y-1">
            <h2 className="text-xl font-semibold">FirstGear Driving School, Pune</h2>
            <p className="text-sm text-muted-foreground">
              Open daily, 6 AM to 8 PM. Karve Road, Kothrud, Pune 411038 (placeholder address).
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <a
              href={waHref}
              className="inline-flex items-center gap-2 rounded-full border border-input px-5 py-2.5 text-sm font-medium hover:bg-muted"
            >
              <MessageCircle className="size-4" />
              WhatsApp
            </a>
            <Link
              href="/enquire"
              className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground hover:opacity-90"
            >
              Book a free trial
              <ArrowRight className="size-4" />
            </Link>
          </div>
        </section>
      </main>
    </div>
  );
}
