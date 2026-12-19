import Link from "next/link";
import { ArrowUpRight, CarFront, Clock, MapPin, MessageCircle, Phone } from "lucide-react";
import { RotatingWord } from "@/components/public/rotating-word";
import { QuickEnquiry } from "@/components/public/quick-enquiry";

const WA_NUMBER = (process.env.NEXT_PUBLIC_SCHOOL_WHATSAPP || "").replace(/\D/g, "");
const WA_HREF = WA_NUMBER
  ? `https://wa.me/${WA_NUMBER}?text=${encodeURIComponent("Hi FirstGear, I would like to know about driving lessons.")}`
  : "/enquire";

const STEPS = [
  { n: "01", title: "Tell us what you need", text: "Send a message here, on WhatsApp or by phone. We see it right away." },
  { n: "02", title: "We call you back", text: "A real person calls within 30 minutes of working hours. Ask anything and pick a free trial time." },
  { n: "03", title: "Try a free lesson", text: "A car with an extra brake for your instructor, a checked instructor, and pickup from home if you want it." },
  { n: "04", title: "Join and follow your progress", text: "Your lessons, fees, papers and test dates are in one place you can open any time." },
];

const COURSES = [
  {
    eyebrow: "Scooter · 10 lessons",
    title: "Two-Wheeler",
    price: "₹3,500",
    detail: "Ten 30-minute rides, plus the basics of road rules.",
  },
  {
    eyebrow: "Car · 20 lessons",
    title: "Car Learner",
    price: "₹7,500",
    detail: "Twenty 45-minute lessons, pickup from home, and 4 practice runs on a driving simulator.",
  },
  {
    eyebrow: "Everything · 20 lessons",
    title: "Car + Licence",
    price: "₹10,500",
    detail: "All of Car Learner, plus we help you with the licence office (RTO) paperwork.",
  },
  {
    eyebrow: "Already have a licence",
    title: "Refresher",
    price: "₹700 / lesson",
    detail: "One-hour lessons to feel sure again in traffic and when parking.",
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
            href="/demo"
            className="rounded-full bg-accent px-4 py-2 text-sm font-semibold text-accent-foreground transition-opacity hover:opacity-90"
          >
            Demo mode
          </Link>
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
            <span>Free trial</span>
            <span className="inline-flex size-6 items-center justify-center rounded-full bg-white text-primary">
              <ArrowUpRight className="size-3.5" />
            </span>
          </Link>
        </nav>
      </header>

      <main className="mx-auto max-w-6xl space-y-20 px-6 pb-20 pt-8">
        <section data-tour="hero" className="grid gap-10 lg:grid-cols-12 lg:items-end">
          <div className="space-y-6 lg:col-span-8">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">
              Driving school · Pune
            </p>
            <h1 className="text-5xl font-semibold leading-[1.02] tracking-tight sm:text-7xl">
              Learn to drive
              <br />
              with{" "}
              <span className="inline-block rounded-2xl bg-accent px-3 pb-1 text-accent-foreground">
                <RotatingWord />
              </span>{" "}
              control.
            </h1>
            <p className="inline-flex items-center gap-2 rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-accent-foreground">
              Free trial lesson · no payment, no commitment
            </p>
            <p className="max-w-xl text-lg text-muted-foreground">
              Cars with an extra brake for the instructor, scooters, checked
              instructors, and pickup from home across Pune. A real person calls
              you back within 30 minutes of working hours.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                href="/enquire"
                className="inline-flex items-center gap-3 rounded-full bg-primary py-3 pl-6 pr-3 text-sm font-semibold text-primary-foreground transition-colors hover:bg-primary/90"
              >
                <span>Book a free trial lesson</span>
                <span className="inline-flex size-7 items-center justify-center rounded-full bg-white text-primary">
                  <ArrowUpRight className="size-4" />
                </span>
              </Link>
              <a
                href={WA_HREF}
                data-tour="wa"
                target={WA_NUMBER ? "_blank" : undefined}
                rel="noreferrer"
                className="inline-flex items-center gap-2 rounded-full bg-[#1F8A4C] px-6 py-3 text-sm font-semibold text-white transition-opacity hover:opacity-90"
              >
                <MessageCircle className="size-4" />
                <span>Chat on WhatsApp</span>
              </a>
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
              Open hours
            </p>
            <p className="mt-2 text-3xl font-semibold tracking-tight tabular-nums">
              06:00 – 20:00
            </p>
            <p className="mt-1 text-sm text-muted-foreground">
              Open every day, weekends too. You can book a free trial for any of the next 7 days.
            </p>
            <div className="mt-6 flex items-center justify-between border-t pt-4">
              <span className="text-xs font-medium text-muted-foreground">
                Women instructors available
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
                  <th className="px-5 py-3">Simulator practice</th>
                  <th className="px-5 py-3">Pickup from home</th>
                  <th className="px-5 py-3">Licence paperwork help</th>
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

        <section className="space-y-6">
          <div className="space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">How it works</p>
            <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">From first message to first lesson.</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s) => (
              <div key={s.n} className="rounded-3xl border bg-card p-6">
                <span className="inline-flex size-9 items-center justify-center rounded-full bg-accent text-sm font-semibold text-accent-foreground">
                  {s.n}
                </span>
                <h3 className="mt-4 text-lg font-semibold tracking-tight">{s.title}</h3>
                <p className="mt-1 text-sm text-muted-foreground">{s.text}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="enquiry" className="grid gap-8 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-5">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-olive">Questions?</p>
            <h2 className="text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
              Send us a message.
              <br />
              Or just{" "}
              <span className="rounded-xl bg-accent px-2 text-accent-foreground">message us</span>.
            </h2>
            <p className="text-sm text-muted-foreground">
              Fill in the short form and we will call you back. Prefer chat? Message us on WhatsApp and we reply there.
            </p>
            <a
              href={WA_HREF}
              target={WA_NUMBER ? "_blank" : undefined}
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-full bg-[#1F8A4C] px-6 py-3 text-sm font-semibold text-white transition-opacity hover:opacity-90"
            >
              <MessageCircle className="size-4" />
              <span>Connect on WhatsApp</span>
            </a>
          </div>
          <div className="lg:col-span-7">
            <QuickEnquiry />
          </div>
        </section>

        <section className="rounded-3xl bg-[#111111] p-8 text-[#F6F4EE] sm:p-12">
          <div className="flex flex-col justify-between gap-8 lg:flex-row lg:items-end">
            <div className="max-w-xl space-y-4">
              <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-accent">
                We never miss a message
              </p>
              <h2 className="text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
                Ask for a time online.
                <br />
                A real person confirms it.
              </h2>
              <p className="text-sm text-[#F6F4EE]/70">
                Nervous about driving? Want a woman instructor? Asking for your teenager? Tell us and we will remember it from day one.
              </p>
            </div>
            <Link
              href="/enquire"
              className="inline-flex w-fit items-center gap-3 rounded-full bg-accent py-3 pl-6 pr-3 text-sm font-semibold text-accent-foreground transition-opacity hover:opacity-90"
            >
              <span>Ask for a free trial</span>
              <span className="inline-flex size-7 items-center justify-center rounded-full bg-[#111111] text-white">
                <ArrowUpRight className="size-4" />
              </span>
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t bg-card">
        <div className="mx-auto grid max-w-6xl gap-8 px-6 py-10 sm:grid-cols-3">
          <div className="space-y-2">
            <p className="flex items-center gap-2 text-lg font-semibold tracking-tight">
              <CarFront className="size-5 text-brand-olive" />
              FirstGear
            </p>
            <p className="text-sm text-muted-foreground">
              Driving school in Pune. Cars, scooters and checked instructors.
            </p>
          </div>
          <ul className="space-y-2 text-sm">
            <li className="flex items-center gap-2"><Clock className="size-4 text-brand-olive" /> Open daily, 6 AM to 8 PM</li>
            <li className="flex items-center gap-2"><MapPin className="size-4 text-brand-olive" /> Pune, Maharashtra (home pickup available)</li>
            <li className="flex items-center gap-2"><Phone className="size-4 text-brand-olive" /> We call back within 30 minutes of working hours</li>
          </ul>
          <ul className="space-y-2 text-sm">
            <li><Link href="/enquire" className="underline">Book a trial</Link></li>
            <li><Link href="/signup" className="underline">Create your account</Link></li>
            <li><Link href="/login" className="underline">Log in (password or WhatsApp code)</Link></li>
            <li><Link href="/demo" className="underline">Try the demo</Link></li>
          </ul>
        </div>
      </footer>
    </div>
  );
}
