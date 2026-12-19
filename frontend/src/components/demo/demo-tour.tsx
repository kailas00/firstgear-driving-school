"use client";

import { useEffect, useRef, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, ChevronLeft, Compass, Play, RotateCcw, X } from "lucide-react";
import { toast } from "sonner";
import { apiFetch } from "@/lib/api";
import { useMe } from "@/lib/auth";
import {
  ROLE_LABEL,
  STORY_CHAPTERS,
  demoLoginAs,
  getSteps,
  useDemoState,
  writeDemoState,
} from "@/lib/demo";

interface Box {
  top: number;
  left: number;
  width: number;
  height: number;
}

export function DemoTour() {
  const demo = useDemoState();
  const { data: me } = useMe();
  const pathname = usePathname();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [box, setBox] = useState<Box | null>(null);
  const scrolledFor = useRef<string>("");

  const steps = demo ? getSteps(demo.mode) : [];
  const index = demo ? Math.min(demo.step, Math.max(steps.length - 1, 0)) : 0;
  const step = steps[index];
  const onPicker = pathname === "/demo";
  const visible = Boolean(demo && step && !onPicker);

  // Spotlight: find the target and keep its rectangle up to date.
  useEffect(() => {
    if (!visible || !demo?.tour || demo.welcome || !step) {
      return;
    }
    const key = `${index}:${step.path}:${step.target ?? ""}`;
    const tick = () => {
      const el = step.target ? document.querySelector(step.target) : null;
      if (!el) {
        setBox((b) => (b === null ? b : null));
        return;
      }
      if (scrolledFor.current !== key) {
        scrolledFor.current = key;
        el.scrollIntoView({ block: "center", behavior: "smooth" });
      }
      const r = el.getBoundingClientRect();
      const next = { top: r.top, left: r.left, width: r.width, height: r.height };
      setBox((b) =>
        b && b.top === next.top && b.left === next.left && b.width === next.width && b.height === next.height
          ? b
          : next
      );
    };
    tick();
    const id = window.setInterval(tick, 250);
    return () => window.clearInterval(id);
  }, [visible, demo?.tour, demo?.welcome, step, index]);

  // Pulse the matching menu item.
  useEffect(() => {
    document.querySelectorAll(".tour-spot").forEach((el) => el.classList.remove("tour-spot"));
    if (!visible || !demo?.tour || demo.welcome || !step) return;
    const els = document.querySelectorAll(`[data-nav-href="${step.path}"]`);
    els.forEach((el) => el.classList.add("tour-spot"));
    return () => els.forEach((el) => el.classList.remove("tour-spot"));
  }, [visible, demo?.tour, demo?.welcome, step]);

  if (!demo || !step || onPicker) return null;
  const d = demo;
  const total = steps.length;
  const chapterNo = STORY_CHAPTERS.indexOf(step.chapter) + 1;
  const isStory = d.mode === "story";
  const pct = Math.round(((index + 1) / total) * 100);

  async function goTo(i: number) {
    const n = Math.max(0, Math.min(total - 1, i));
    const target = steps[n];
    setBusy(true);
    setBox(null);
    try {
      if (target.role && me?.role !== target.role) {
        await demoLoginAs(target.role);
        queryClient.clear();
      }
      writeDemoState({ ...d, step: n, tour: true, welcome: false });
      router.push(target.path);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Could not open that step.");
    } finally {
      setBusy(false);
    }
  }

  async function exitDemo() {
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } catch {
      /* leaving anyway */
    }
    writeDemoState(null);
    queryClient.clear();
    router.replace("/demo");
  }

  // ---- Welcome screen ----
  if (d.welcome) {
    return (
      <div className="fixed inset-0 z-[60] flex items-center justify-center bg-[#111111]/92 p-4 backdrop-blur-sm">
        <div className="max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-[2rem] bg-[#F6F4EE] p-8 shadow-2xl sm:p-10">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#3F5A0E]">
            FirstGear · guided demo
          </p>
          <h2 className="mt-2 text-4xl font-semibold leading-[1.05] tracking-tight sm:text-5xl">
            {isStory ? (
              <>
                Welcome. Ready to{" "}
                <span className="rounded-xl bg-[#D6F24C] px-2">play</span> through it?
              </>
            ) : (
              <>
                {ROLE_LABEL[d.mode as keyof typeof ROLE_LABEL]}{" "}
                <span className="rounded-xl bg-[#D6F24C] px-2">tour</span>
              </>
            )}
          </h2>
          <p className="mt-4 text-sm text-[#5E5D57]">
            {isStory
              ? "You will follow one learner from the first click to the owner's reports. We switch roles for you and light up each feature. Press Next to move on."
              : "A short walk through the screens this role uses. Press Next to move on."}
          </p>
          {isStory && (
            <ol className="mt-5 grid gap-1.5 text-sm sm:grid-cols-2">
              {STORY_CHAPTERS.map((c, i) => (
                <li key={c} className="flex items-center gap-2">
                  <span className="inline-flex size-6 shrink-0 items-center justify-center rounded-full bg-[#111111] text-[11px] font-semibold text-[#D6F24C]">
                    {i + 1}
                  </span>
                  {c}
                </li>
              ))}
            </ol>
          )}
          <div className="mt-7 flex flex-wrap items-center gap-3">
            <button
              type="button"
              disabled={busy}
              onClick={() => goTo(0)}
              className="inline-flex items-center gap-3 rounded-full bg-[#111111] py-3 pl-7 pr-3 text-sm font-semibold text-[#F6F4EE] transition hover:bg-black disabled:opacity-60"
            >
              Press start
              <span className="inline-flex size-7 items-center justify-center rounded-full bg-[#D6F24C] text-[#111111]">
                <Play className="size-3.5" />
              </span>
            </button>
            <button
              type="button"
              onClick={() => writeDemoState({ ...d, welcome: false, tour: false })}
              className="rounded-full border border-[#D8D3C5] px-5 py-3 text-sm font-medium transition hover:bg-white"
            >
              Skip the tour
            </button>
          </div>
        </div>
      </div>
    );
  }

  const pad = 8;
  return (
    <>
      {/* Spotlight: dims everything except the feature being explained */}
      {d.tour && box && (
        <div
          aria-hidden="true"
          className="pointer-events-none fixed z-[45] rounded-2xl transition-all duration-300"
          style={{
            top: box.top - pad,
            left: box.left - pad,
            width: box.width + pad * 2,
            height: box.height + pad * 2,
            boxShadow: "0 0 0 9999px rgba(17,17,17,0.62)",
            outline: "3px solid #D6F24C",
            outlineOffset: 0,
          }}
        />
      )}

      {/* Top status pill */}
      <div className="fixed left-1/2 top-3 z-[55] flex max-w-[calc(100vw-1rem)] -translate-x-1/2 items-center gap-2 rounded-full bg-[#111111] py-1.5 pl-2 pr-1.5 text-xs text-[#F6F4EE] shadow-xl">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#D6F24C] px-3 py-1 font-semibold uppercase tracking-wider text-[#111111]">
          <Compass className="size-3.5" />
          Demo
        </span>
        <span className="hidden max-w-[16rem] truncate sm:inline">
          {isStory ? `Level ${chapterNo}/${STORY_CHAPTERS.length} · ${step.chapter}` : ROLE_LABEL[d.mode as keyof typeof ROLE_LABEL]}
        </span>
        {step.role && (
          <span className="rounded-full bg-white/10 px-2.5 py-1">as {ROLE_LABEL[step.role]}</span>
        )}
        <button
          type="button"
          onClick={() => goTo(0)}
          className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[#A7A49B] transition hover:bg-white/10 hover:text-white"
        >
          <RotateCcw className="size-3" />
          <span className="hidden sm:inline">Restart</span>
        </button>
        <button
          type="button"
          onClick={exitDemo}
          className="rounded-full border border-white/25 px-3 py-1 font-medium transition hover:bg-white/10"
        >
          Exit
        </button>
      </div>

      {d.tour ? (
        <aside
          aria-live="polite"
          className="fixed bottom-4 right-4 z-[55] w-[min(25rem,calc(100vw-2rem))] rounded-3xl bg-[#111111] p-5 text-[#F6F4EE] shadow-2xl"
        >
          <div className="flex items-start justify-between gap-3">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[#D6F24C]">
              {isStory ? `Level ${chapterNo} · ${step.chapter}` : "Role tour"}
            </p>
            <button
              type="button"
              aria-label="Hide tour"
              onClick={() => writeDemoState({ ...d, tour: false })}
              className="rounded-full p-1 text-[#A7A49B] transition hover:bg-white/10 hover:text-white"
            >
              <X className="size-4" />
            </button>
          </div>
          <h3 className="mt-2 text-xl font-semibold tracking-tight">{step.title}</h3>
          <p className="mt-2 text-sm leading-relaxed text-[#E6E3D8]">{step.what}</p>
          <div className="mt-3 rounded-2xl bg-white/5 p-3">
            <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#D6F24C]">
              Problem it solves
            </p>
            <p className="mt-1 text-sm leading-relaxed text-[#E6E3D8]">{step.why}</p>
          </div>

          <div className="mt-4">
            <div className="flex items-center justify-between text-[10px] uppercase tracking-wider text-[#A7A49B]">
              <span>
                Step {index + 1} of {total}
              </span>
              <span>{pct}%</span>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-white/15">
              <div
                className="h-full rounded-full bg-[#D6F24C] transition-all duration-500"
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>

          <div className="mt-4 flex items-center justify-between gap-2">
            <button
              type="button"
              disabled={index === 0 || busy}
              onClick={() => goTo(index - 1)}
              className="inline-flex items-center gap-1 rounded-full border border-white/20 px-3 py-1.5 text-sm transition hover:bg-white/10 disabled:opacity-40"
            >
              <ChevronLeft className="size-4" />
              Back
            </button>
            {index < total - 1 ? (
              <button
                type="button"
                disabled={busy}
                onClick={() => goTo(index + 1)}
                className="inline-flex items-center gap-2 rounded-full bg-[#D6F24C] py-1.5 pl-5 pr-1.5 text-sm font-semibold text-[#111111] transition hover:brightness-95 disabled:opacity-60"
              >
                {busy ? "Opening..." : "Next"}
                <span className="inline-flex size-6 items-center justify-center rounded-full bg-[#111111] text-[#D6F24C]">
                  <ArrowRight className="size-3.5" />
                </span>
              </button>
            ) : (
              <button
                type="button"
                onClick={exitDemo}
                className="inline-flex items-center gap-2 rounded-full bg-[#D6F24C] py-1.5 pl-5 pr-4 text-sm font-semibold text-[#111111] transition hover:brightness-95"
              >
                Finish
              </button>
            )}
          </div>
        </aside>
      ) : (
        <button
          type="button"
          onClick={() => writeDemoState({ ...d, tour: true })}
          className="fixed bottom-4 right-4 z-[55] inline-flex items-center gap-2 rounded-full bg-[#111111] px-4 py-2.5 text-sm font-medium text-[#F6F4EE] shadow-xl transition hover:bg-black"
        >
          <Compass className="size-4 text-[#D6F24C]" />
          Show tour
        </button>
      )}
    </>
  );
}
