import Link from "next/link";
import { ArrowUpRight, CarFront } from "lucide-react";

const COURSES = [
  {
    eyebrow: "Scooter · 10 lessons",
    title: "Two-Wheeler",
    price: "₹3,500",
    detail: "30-minute practical rides plus theory foundations.",
  },
  {
    eyebrow: "Dual-control car · 20 lessons",
    title: "Car Learner",
    price: "₹7,500",
    detail: "45-minute sessions, home pickup, and 4 simulator runs.",
  },
  {
    eyebrow: "Complete · 20 lessons",
    title: "Car + Licence",
    price: "₹10,500",
    detail: "Everything in Car Learner plus end-to-end RTO assistance.",
  },
  {
    eyebrow: "Licence holders",
    title: "Refresher",
    price: "₹700 / lesson",
    detail: "60-minute confidence sessions for traffic and parking.",
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <Link href="/" className="flex items-center gap-2 text-lg font-semibold tracking-tight">
          <CarFront className="size-5 text-brand-olive" />
          <span>FirstGear</span>
        </Link>
        <nav className="flex items-center gap-2 sm:gap-3">
          <Link
            href="/faq"
            className="hidden rounded-full px-3 py-2 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground sm:inline-block"
          >
            FAQ
          </Link>
          <Link
            href="/login"
            className="rounded-full border border-border px-4 py-2 text-sm font-medium transition-colors hover:bg-muted"
          >
            Log in
          </Link>
          <Link
            href="/signup"
            className="rounded-full border border-border px-4 py-2 text-sm font-medium transition-colors hover:bg-muted"
          >
            Sign up
          </Link>
          <Link
            href="/enquire"
            className="inline-flex items-center gap-2 rounded-full bg-primary py-2 pl-4 pr-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            <span>Book a trial</span>
            <span className="inline-flex size-6 items-center justify-center rounded-full bg-white text-primary">
              <ArrowUpRight className="size-3.5" />
            </span>
          </Link>
        </nav>
      </header>

      <main className="mx-auto max-w-6xl space-y-20 px-6 pb-20 pt-8">
        <section className="grid gap-10 lg:grid-cols-12 lg:items-end">
          <div className="space-y-6 lg:col-span-8">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
              Driving school · Pune
            </p>
            <h1 className="text-5xl font-semibold leading-[1.02] tracking-tight sm:text-7xl">
              Learn to drive
              <br />
              with{" "}
              <span className="inline-block rounded-2xl bg-accent px-3 pb-1 text-accent-foreground">
                calm
              </span>{" "}
              control.
            </h1>
            <p className="max-w-xl text-lg text-muted-foreground">
              Dual-control cars, scooters, verified instructors, and home pickup
              across Pune. Every enquiry gets a human callback within 30 working
              minutes.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                href="/enquire"
                className="inline-flex items-center gap-3 rounded-full bg-primary py-3 pl-6 pr-3 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
              >
                <span>Book a trial lesson</span>
                <span className="inline-flex size-7 items-center justify-center rounded-full bg-white text-primary">
                  <ArrowUpRight className="size-4" />
                </span>
              </Link>
              <a
                href="#courses"
                className="inline-flex items-center rounded-full border border-border px-6 py-3 text-sm font-medium transition-colors hover:bg-muted"
              >
                Explore courses
              </a>
            </div>
          </div>

          <div className="rounded-3xl border bg-card p-6 lg:col-span-4">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-muted-foreground">
              Operating hours
            </p>
            <p className="mt-2 text-3xl font-semibold tracking-tight tabular-nums">
              06:00 – 20:00
            </p>
            <p className="mt-1 text-sm text-muted-foreground">
              Open every day, including weekends. Trial requests open for the
              next 7 days.
            </p>
            <div className="mt-6 flex items-center justify-between border-t pt-4">
              <span className="text-xs font-medium text-muted-foreground">
                Female instructors available
              </span>
              <span className="rounded-full bg-accent px-2.5 py-0.5 text-[11px] font-semibold text-accent-foreground">
                Yes
              </span>
            </div>
          </div>
        </section>

        <section id="courses" className="space-y-6">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div className="space-y-2">
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
                Courses
              </p>
              <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">
                Pick the pace that fits you.
              </h2>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {COURSES.map((course) => (
              <Link
                key={course.title}
                href="/enquire"
                className="group flex flex-col justify-between rounded-3xl border bg-card p-6 transition-colors hover:border-foreground/30"
              >
                <div className="space-y-3">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-muted-foreground">
                    {course.eyebrow}
                  </p>
                  <h3 className="text-xl font-semibold tracking-tight">
                    {course.title}
                  </h3>
                  <p className="text-sm text-muted-foreground">{course.detail}</p>
                </div>

                <div className="mt-8 flex items-center justify-between border-t pt-4">
                  <span className="text-lg font-semibold tabular-nums">
                    {course.price}
                  </span>
                  <span className="inline-flex size-8 items-center justify-center rounded-full border border-border transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
                    <ArrowUpRight className="size-4" />
                  </span>
                </div>
              </Link>
            ))}
          </div>
        </section>

        <section className="space-y-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
            Compare packages
          </p>
          <div className="overflow-x-auto rounded-3xl border bg-card">
            <table className="w-full text-left text-sm">
              <thead className="border-b text-xs uppercase tracking-wider text-muted-foreground">
                <tr>
                  <th className="px-5 py-3">Course</th>
                  <th className="px-5 py-3">Lessons</th>
                  <th className="px-5 py-3">Simulator</th>
                  <th className="px-5 py-3">Pickup</th>
                  <th className="px-5 py-3">RTO help</th>
                  <th className="px-5 py-3 text-right">Fee</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                <tr>
                  <td className="px-5 py-3 font-medium">Two-Wheeler</td>
                  <td className="px-5 py-3 tabular-nums">10 × 30 min</td>
                  <td className="px-5 py-3">—</td>
                  <td className="px-5 py-3">—</td>
                  <td className="px-5 py-3">—</td>
                  <td className="px-5 py-3 text-right font-semibold tabular-nums">₹3,500</td>
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Car Learner</td>
                  <td className="px-5 py-3 tabular-nums">20 × 45 min</td>
                  <td className="px-5 py-3">4</td>
                  <td className="px-5 py-3">Yes</td>
                  <td className="px-5 py-3">—</td>
                  <td className="px-5 py-3 text-right font-semibold tabular-nums">₹7,500</td>
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Car + Licence</td>
                  <td className="px-5 py-3 tabular-nums">20 × 45 min</td>
                  <td className="px-5 py-3">4</td>
                  <td className="px-5 py-3">Yes</td>
                  <td className="px-5 py-3">Yes</td>
                  <td className="px-5 py-3 text-right font-semibold tabular-nums">₹10,500</td>
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Refresher</td>
                  <td className="px-5 py-3 tabular-nums">Per lesson × 60 min</td>
                  <td className="px-5 py-3">—</td>
                  <td className="px-5 py-3">—</td>
                  <td className="px-5 py-3">—</td>
                  <td className="px-5 py-3 text-right font-semibold tabular-nums">₹700</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-3xl bg-[#111111] p-8 text-[#F6F4EE] sm:p-12">
          <div className="flex flex-col justify-between gap-8 lg:flex-row lg:items-end">
            <div className="max-w-xl space-y-4">
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-accent">
                No enquiry lost
              </p>
              <h2 className="text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
                Request your slot online.
                <br />
                A real coordinator confirms it.
              </h2>
              <p className="text-sm text-[#F6F4EE]/70">
                Tell us if you are nervous, need a female instructor, or are
                enquiring for your teenager. We keep your preferences on file
                from day one.
              </p>
            </div>
            <Link
              href="/enquire"
              className="inline-flex w-fit items-center gap-3 rounded-full bg-accent py-3 pl-6 pr-3 text-sm font-semibold text-accent-foreground transition-opacity hover:opacity-90"
            >
              <span>Start enquiry</span>
              <span className="inline-flex size-7 items-center justify-center rounded-full bg-[#111111] text-white">
                <ArrowUpRight className="size-4" />
              </span>
            </Link>
          </div>
        </section>
      </main>
    </div>
  );
}
