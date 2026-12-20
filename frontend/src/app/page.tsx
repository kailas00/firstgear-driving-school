import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { FirstGearLogo } from "@/components/firstgear-logo";
import { RotatingWord } from "@/components/public/rotating-word";
import { LanguageSwitcher, T } from "@/lib/i18n";
import { FirstVisitGuide } from "@/components/tutorial/first-visit-guide";
import { PUBLIC_STEPS } from "@/components/tutorial/guide-steps";

const COURSES = [
  {
    name: "Two-Wheeler",
    detail: "10 hours of riding, book 1 to 4 hours at a time",
    price: "₹3,500",
  },
  {
    name: "Car Learner",
    detail: "20 hours of driving, home pickup, 4 simulator runs",
    price: "₹7,500",
  },
  {
    name: "Car + Licence",
    detail: "Car Learner (20 hours), plus help with licence office paperwork",
    price: "₹10,500",
  },
  {
    name: "Refresher",
    detail: "Traffic and parking practice, by the hour",
    price: "₹700 / hour",
  },
];

const JOIN_STEPS = [
  "Send an enquiry or sign up.",
  "We call you and set up your course.",
  "Pay your fee online by UPI or card, or at our desk with cash.",
  "Book your lessons.",
];

export default function HomePage() {
  return (
    <div className="relative min-h-screen overflow-hidden bg-background text-foreground">
      <div className="pointer-events-none fixed inset-x-0 top-0 z-0 h-[680px] select-none overflow-hidden">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/images/hero-bg.jpg"
          alt=""
          aria-hidden="true"
          className="h-full w-full object-cover object-right opacity-[0.14]"
        />
        <div className="absolute inset-0 bg-gradient-to-b from-background/30 via-background/55 to-background" />
        <div className="absolute inset-0 bg-gradient-to-r from-background/85 via-background/40 to-transparent" />
      </div>

      <header className="relative z-10 mx-auto flex max-w-5xl items-center justify-between px-6 py-6">
        <Link href="/" className="flex items-center">
          <FirstGearLogo />
        </Link>
        <nav className="flex items-center gap-3">
          <LanguageSwitcher />
          <Link
            href="/login"
            data-guide="login"
            className="rounded-full border border-input px-4 py-2 text-sm font-medium transition-colors hover:bg-muted"
          >
            <T>Log in</T>
          </Link>
        </nav>
      </header>

      <main className="relative z-10 mx-auto max-w-5xl space-y-16 px-6 pb-20 pt-10 sm:pt-16">
        <section className="space-y-6">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
            <T>Driving school · Pune</T>
          </p>
          <h1 className="text-5xl font-semibold leading-[1.04] tracking-tight sm:text-7xl">
            <T>Learn to drive in Pune,</T>
            <br />
            <span className="inline-block rounded-2xl bg-accent px-3 pb-1 text-accent-foreground">
              <RotatingWord />
            </span>{" "}
            <T>and stress free.</T>
          </h1>
          <p className="inline-flex items-center rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-accent-foreground">
            <T>Free trial lesson · no payment</T>
          </p>
          <p className="max-w-xl text-lg text-muted-foreground">
            <T>Cars with a second brake for the instructor, scooters, checked instructors, and pickup from home.</T>{" "}
            <T>Start with one free trial lesson or send us a question, no payment required.</T>
          </p>
          <div className="flex flex-wrap items-center gap-4 pt-2">
            <Link
              href="/enquire"
              data-guide="book-trial"
              className="inline-flex items-center gap-3 rounded-full bg-primary py-3 pl-6 pr-3 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
            >
              <span><T>Book a trial or enquire</T></span>
              <span className="inline-flex size-7 items-center justify-center rounded-full bg-white text-primary">
                <ArrowUpRight className="size-4" />
              </span>
            </Link>
            <Link
              href="/signup"
              className="text-sm font-medium text-foreground underline underline-offset-4 hover:text-brand-olive"
            >
              <T>Already decided? Create account</T>
            </Link>
          </div>
        </section>

        <section aria-label="Courses and prices" data-guide="courses" className="space-y-6 border-t pt-10">
          <div className="space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive"><T>Courses</T></p>
            <h2 className="text-3xl font-semibold tracking-tight"><T>Pick the one that fits you.</T></h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {COURSES.map((course) => (
              <Link
                key={course.name}
                href="/enquire"
                className="group flex items-center justify-between gap-4 rounded-3xl border bg-card p-6 transition-colors hover:border-foreground/30"
              >
                <div className="space-y-1">
                  <p className="text-lg font-semibold tracking-tight">{course.name}</p>
                  <p className="text-sm text-muted-foreground"><T>{course.detail}</T></p>
                  <p className="pt-2 text-lg font-semibold tabular-nums">{course.price}</p>
                </div>
                <span className="inline-flex size-9 shrink-0 items-center justify-center rounded-full border border-border transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
                  <ArrowUpRight className="size-4" />
                </span>
              </Link>
            ))}
          </div>
          <p className="text-sm text-muted-foreground">
            <T>Open daily, 6 AM to 8 PM. Women instructors available on request.</T>
          </p>
        </section>

        <section aria-label="How you join and pay" className="space-y-6 border-t pt-10">
          <div className="space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive"><T>How it works</T></p>
            <h2 className="text-3xl font-semibold tracking-tight"><T>How you join and pay</T></h2>
          </div>
          <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {JOIN_STEPS.map((step, i) => (
              <li key={step} className="space-y-3 rounded-3xl border bg-card p-5">
                <span className="inline-flex size-8 items-center justify-center rounded-full bg-accent text-sm font-semibold text-accent-foreground">
                  {i + 1}
                </span>
                <p className="text-sm font-medium"><T>{step}</T></p>
              </li>
            ))}
          </ol>
          <p className="text-sm text-muted-foreground">
            <T>You pay after we set up your course. We will call you first.</T>
          </p>
        </section>
      </main>
      <FirstVisitGuide steps={PUBLIC_STEPS} storageKey="fg-guide-public" />
    </div>
  );
}
