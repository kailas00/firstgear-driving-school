import Link from "next/link";
import { ArrowRight, CarFront } from "lucide-react";
import { LanguageSwitcher, T } from "@/lib/i18n";
import { FirstVisitGuide } from "@/components/tutorial/first-visit-guide";
import { PUBLIC_STEPS } from "@/components/tutorial/guide-steps";

const COURSES = [
  {
    name: "Two-Wheeler",
    detail: "10 rides, 30 min each",
    price: "₹3,500",
  },
  {
    name: "Car Learner",
    detail: "20 lessons, 45 min, home pickup, 4 simulator runs",
    price: "₹7,500",
  },
  {
    name: "Car + Licence",
    detail: "Car Learner, plus help with licence office paperwork",
    price: "₹10,500",
  },
  {
    name: "Refresher",
    detail: "1-hour traffic and parking lessons",
    price: "₹700 / lesson",
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="mx-auto flex max-w-4xl items-center justify-between px-6 py-6">
        <Link href="/" className="flex items-center gap-2 text-lg font-semibold tracking-tight">
          <CarFront className="size-5 text-brand-olive" />
          <span>FirstGear</span>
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

      <main className="mx-auto max-w-4xl space-y-16 px-6 pb-20 pt-10 sm:pt-16">
        <section className="space-y-6">
          <h1 className="max-w-2xl text-5xl font-semibold leading-[1.04] tracking-tight sm:text-6xl">
            <T>Learn to drive in Pune, stress free.</T>
          </h1>
          <p className="max-w-xl text-lg text-muted-foreground">
            <T>Cars with a second brake for the instructor, scooters, checked instructors, and pickup from home.</T>{" "}
            <T>Start with one free trial lesson, no payment required.</T>
          </p>
          <div className="flex flex-wrap items-center gap-4 pt-2">
            <Link
              href="/enquire"
              data-guide="book-trial"
              className="inline-flex h-12 items-center gap-2.5 rounded-full bg-primary px-7 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90"
            >
              <span><T>Book a free trial</T></span>
              <ArrowRight className="size-4" />
            </Link>
            <Link
              href="/signup"
              className="text-sm font-medium text-foreground underline underline-offset-4 hover:text-brand-olive"
            >
              <T>Already decided? Create account</T>
            </Link>
          </div>
        </section>

        <section aria-label="Courses and prices" data-guide="courses" className="border-t pt-10">
          <h2 className="text-2xl font-semibold tracking-tight"><T>Courses</T></h2>
          <div className="mt-6 divide-y rounded-3xl border bg-card">
            {COURSES.map((course) => (
              <div
                key={course.name}
                className="flex flex-wrap items-baseline justify-between gap-2 px-6 py-4"
              >
                <div>
                  <p className="font-medium">{course.name}</p>
                  <p className="text-sm text-muted-foreground"><T>{course.detail}</T></p>
                </div>
                <p className="text-base font-semibold tabular-nums">{course.price}</p>
              </div>
            ))}
          </div>
          <p className="mt-4 text-sm text-muted-foreground">
            <T>Open daily, 6 AM to 8 PM. Women instructors available on request.</T>
          </p>
        </section>
      </main>
      <FirstVisitGuide steps={PUBLIC_STEPS} storageKey="fg-guide-public" />
    </div>
  );
}
