import Link from "next/link";
import { ArrowUpRight, CarFront, MessageCircle } from "lucide-react";
import { FAQ_ITEMS } from "@/content/faq";
import { SAMPLE_TESTIMONIALS } from "@/content/testimonials";

export default function FaqPage() {
  const waNumber = (process.env.NEXT_PUBLIC_SCHOOL_WHATSAPP || "").replace(/\D/g, "");
  const waHref = waNumber ? `https://wa.me/${waNumber}` : "/enquire";

  return (
    <div className="min-h-screen bg-[#F6F4EE] text-[#111111]">
      <header className="mx-auto flex max-w-5xl items-center justify-between px-6 py-6">
        <Link href="/" className="flex items-center gap-2 text-lg font-semibold tracking-tight">
          <CarFront className="size-5 text-[#3F5A0E]" />
          <span>FirstGear</span>
        </Link>
        <div className="flex items-center gap-3">
          <Link href="/login" className="rounded-full border px-4 py-2 text-sm font-medium hover:bg-muted">
            Log in
          </Link>
          <Link
            href="/signup"
            className="rounded-full bg-[#111111] px-4 py-2 text-sm font-medium text-white hover:bg-[#111111]/90"
          >
            Sign up
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-16 px-6 pb-20 pt-6">
        <section className="space-y-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#3F5A0E]">
            Questions & answers
          </p>
          <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
            Everything before your first drive.
          </h1>
          <div className="grid gap-4 pt-4 md:grid-cols-2">
            {FAQ_ITEMS.map((item) => (
              <div key={item.question} className="rounded-3xl border bg-white p-6">
                <h2 className="text-base font-semibold">{item.question}</h2>
                <p className="mt-2 text-sm text-muted-foreground">{item.answer}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="space-y-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#3F5A0E]">
            Sample learner stories
          </p>
          <div className="grid gap-4 md:grid-cols-3">
            {SAMPLE_TESTIMONIALS.map((t) => (
              <div key={t.name} className="rounded-3xl border bg-white p-6">
                <p className="text-sm text-[#111111]">“{t.quote}”</p>
                <p className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  {t.name} · {t.course} (sample)
                </p>
              </div>
            ))}
          </div>
        </section>

        <section className="flex flex-wrap items-center justify-between gap-6 rounded-3xl bg-[#111111] p-8 text-[#F6F4EE]">
          <div className="space-y-1">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#D6F24C]">
              Visit or message us
            </p>
            <h2 className="text-2xl font-semibold">FirstGear Driving School · Pune</h2>
            <p className="text-sm text-[#F6F4EE]/70">
              Near Karve Road, Kothrud, Pune 411038 (placeholder address) · Open daily 06:00–20:00
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <a
              href={waHref}
              className="inline-flex items-center gap-2 rounded-full border border-[#F6F4EE]/30 px-5 py-2.5 text-sm font-medium hover:bg-white/10"
            >
              <MessageCircle className="size-4" />
              WhatsApp
            </a>
            <Link
              href="/enquire"
              className="inline-flex items-center gap-2 rounded-full bg-[#D6F24C] px-5 py-2.5 text-sm font-semibold text-[#111111]"
            >
              Book a trial
              <ArrowUpRight className="size-4" />
            </Link>
          </div>
        </section>
      </main>
    </div>
  );
}
