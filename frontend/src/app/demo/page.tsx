"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowUpRight, CarFront, Check, Play } from "lucide-react";
import { toast } from "sonner";
import { apiFetch } from "@/lib/api";
import {
  ROLE_LABEL,
  ROLE_TOURS,
  STORY,
  STORY_CHAPTERS,
  demoLoginAs,
  writeDemoState,
  type TourMode,
} from "@/lib/demo";
import type { Role } from "@/lib/types";

const ROLES: Role[] = ["OWNER", "STAFF", "INSTRUCTOR", "MECHANIC", "LEARNER", "PARENT"];

export default function DemoPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [enabled, setEnabled] = useState<boolean | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ enabled: boolean }>("/api/auth/demo")
      .then((d) => setEnabled(d.enabled))
      .catch(() => setEnabled(false));
  }, []);

  async function start(mode: TourMode) {
    setBusy(mode);
    try {
      const first = mode === "story" ? STORY[0] : ROLE_TOURS[mode][0];
      if (first.role) {
        await demoLoginAs(first.role);
        queryClient.clear();
      }
      writeDemoState({ mode, step: 0, tour: true, welcome: true });
      router.push(first.path);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Could not start the demo.");
      setBusy(null);
    }
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <Link href="/" className="flex items-center gap-2 text-lg font-semibold tracking-tight">
          <CarFront className="size-5 text-brand-olive" />
          <span>FirstGear</span>
        </Link>
        <Link href="/" className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground">
          <ArrowLeft className="size-4" />
          <span>Home</span>
        </Link>
      </header>

      <main className="mx-auto max-w-6xl space-y-10 px-6 pb-20 pt-4">
        <div className="space-y-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-brand-olive">
            Demo mode
          </p>
          <h1 className="text-4xl font-semibold leading-[1.05] tracking-tight sm:text-6xl">
            Press start.
            <br />
            We&apos;ll{" "}
            <span className="rounded-xl bg-accent px-2 py-0.5 text-accent-foreground">show you</span>{" "}
            everything.
          </h1>
          <p className="max-w-2xl text-base text-muted-foreground">
            A guided story that follows one learner from the first click to the owner&apos;s reports.
            It signs you in as each role, lights up the feature being explained and says which
            problem it solves.
          </p>
        </div>

        {enabled === false && (
          <div className="rounded-3xl border border-destructive/30 bg-card p-6 text-sm">
            Demo mode is switched off on this server. Set <code>DEMO_MODE=True</code> on the
            backend and load the sample data with <code>seed_full_demo</code>.
          </div>
        )}

        <button
          type="button"
          disabled={enabled !== true || busy !== null}
          onClick={() => start("story")}
          className="group grid w-full gap-6 rounded-[2rem] bg-[#111111] p-8 text-left text-[#F6F4EE] transition hover:shadow-2xl disabled:opacity-60 sm:p-10 lg:grid-cols-12"
        >
          <div className="space-y-4 lg:col-span-7">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#D6F24C]">
              Recommended · full story · {STORY.length} steps
            </p>
            <h2 className="text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
              The complete walkthrough, start to end.
            </h2>
            <p className="text-sm text-[#F6F4EE]/70">
              Website, WhatsApp, sign-up, booking, payment with a Razorpay-style checkout, lesson
              day, breakdown recovery, reports and every setting. Nothing to remember: just press
              Next.
            </p>
            <span className="inline-flex w-fit items-center gap-3 rounded-full bg-[#D6F24C] py-3 pl-6 pr-3 text-sm font-semibold text-[#111111]">
              {busy === "story" ? "Opening..." : "Press start"}
              <span className="inline-flex size-7 items-center justify-center rounded-full bg-[#111111] text-[#D6F24C]">
                <Play className="size-3.5" />
              </span>
            </span>
          </div>
          <ol className="grid gap-1.5 text-sm lg:col-span-5">
            {STORY_CHAPTERS.map((c, i) => (
              <li key={c} className="flex items-center gap-2">
                <span className="inline-flex size-6 shrink-0 items-center justify-center rounded-full bg-white/10 text-[11px] font-semibold text-[#D6F24C]">
                  {i + 1}
                </span>
                {c}
              </li>
            ))}
          </ol>
        </button>

        <div className="space-y-4">
          <h2 className="text-xl font-semibold tracking-tight">Or a quick tour of one role</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {ROLES.map((r) => (
              <button
                key={r}
                type="button"
                disabled={enabled !== true || busy !== null}
                onClick={() => start(r)}
                className="group flex flex-col rounded-3xl border border-border bg-card p-6 text-left transition hover:-translate-y-0.5 hover:border-primary hover:shadow-lg disabled:opacity-60"
              >
                <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-brand-olive">
                  {ROLE_TOURS[r].length} screens
                </span>
                <span className="mt-1 text-2xl font-semibold tracking-tight">{ROLE_LABEL[r]}</span>
                <ul className="mt-3 space-y-1.5 text-sm">
                  {ROLE_TOURS[r].slice(0, 3).map((s) => (
                    <li key={s.title} className="flex items-center gap-2">
                      <span className="inline-flex size-4 items-center justify-center rounded-full bg-accent text-accent-foreground">
                        <Check className="size-3" />
                      </span>
                      {s.title}
                    </li>
                  ))}
                </ul>
                <span className="mt-5 inline-flex w-fit items-center gap-2 rounded-full bg-primary py-2 pl-4 pr-2 text-sm font-medium text-primary-foreground">
                  {busy === r ? "Opening..." : `Start as ${ROLE_LABEL[r]}`}
                  <span className="inline-flex size-6 items-center justify-center rounded-full bg-white text-primary">
                    <ArrowUpRight className="size-3.5" />
                  </span>
                </span>
              </button>
            ))}
          </div>
        </div>

        <p className="text-xs text-muted-foreground">
          Sample data only. Real sign-in is at{" "}
          <Link href="/login" className="underline">
            Log in
          </Link>
          , with a password or a WhatsApp code.
        </p>
      </main>
    </div>
  );
}
