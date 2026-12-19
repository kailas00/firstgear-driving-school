"use client";

import { useCallback, useEffect, useLayoutEffect, useState } from "react";
import { useT } from "@/lib/i18n";

export interface GuideStep {
  /** CSS selector of the thing to point at. If it is not on screen, the step is skipped. */
  target: string;
  title: string;
  text: string;
}

const REPLAY_EVENT = "fg-guide-replay";

/** Ask whichever guide is on screen to start again from step 1. */
export function replayGuide() {
  window.dispatchEvent(new Event(REPLAY_EVENT));
}

interface Box {
  top: number;
  left: number;
  width: number;
  height: number;
}

/**
 * A light, game-style first-visit guide: it rings one part of the screen at a
 * time with a short "this is for that" card. It shows once per storageKey,
 * and can be replayed with replayGuide().
 */
export function FirstVisitGuide({ steps, storageKey }: { steps: GuideStep[]; storageKey: string }) {
  const [active, setActive] = useState<GuideStep[]>([]);
  const [index, setIndex] = useState(0);
  const [box, setBox] = useState<Box | null>(null);
  const t = useT();

  const start = useCallback(() => {
    const visible = steps.filter((s) => {
      const el = document.querySelector(s.target);
      return el instanceof HTMLElement && el.offsetParent !== null;
    });
    setIndex(0);
    setActive(visible);
  }, [steps]);

  // First visit: start after the page has drawn.
  useEffect(() => {
    if (localStorage.getItem(storageKey)) return;
    const id = window.setTimeout(start, 700);
    return () => window.clearTimeout(id);
  }, [start, storageKey]);

  useEffect(() => {
    window.addEventListener(REPLAY_EVENT, start);
    return () => window.removeEventListener(REPLAY_EVENT, start);
  }, [start]);

  const step = active[index];

  const measure = useCallback(() => {
    if (!step) return;
    const el = document.querySelector(step.target);
    if (!(el instanceof HTMLElement)) return setBox(null);
    const r = el.getBoundingClientRect();
    setBox({ top: r.top, left: r.left, width: r.width, height: r.height });
  }, [step]);

  useLayoutEffect(() => {
    if (!step) return;
    const el = document.querySelector(step.target);
    if (el instanceof HTMLElement) {
      const r = el.getBoundingClientRect();
      // Only scroll when the target is off screen, and jump (no animation) so the ring lines up.
      if (r.top < 0 || r.bottom > window.innerHeight) el.scrollIntoView({ block: "center" });
    }
    const raf = window.requestAnimationFrame(measure);
    const id = window.setTimeout(measure, 400);
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", measure, true);
    return () => {
      window.cancelAnimationFrame(raf);
      window.clearTimeout(id);
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", measure, true);
    };
  }, [step, measure]);

  function finish() {
    localStorage.setItem(storageKey, "done");
    setActive([]);
    setBox(null);
  }

  if (!step) return null;

  const last = index === active.length - 1;
  const pad = 6;
  const cardWidth = 300;
  // Put the card to the right of the target if there is room, otherwise below it.
  let cardStyle: React.CSSProperties = { left: "50%", top: "50%", transform: "translate(-50%, -50%)" };
  if (box) {
    const roomRight = window.innerWidth - (box.left + box.width) > cardWidth + 32;
    cardStyle = roomRight
      ? { left: box.left + box.width + 16, top: Math.max(16, Math.min(box.top, window.innerHeight - 220)) }
      : {
          left: Math.max(16, Math.min(box.left, window.innerWidth - cardWidth - 16)),
          top: Math.min(box.top + box.height + 14, window.innerHeight - 200),
        };
  }

  return (
    <div className="fixed inset-0 z-[100]" role="dialog" aria-modal="false" aria-label="Quick guide">
      {box && (
        <div
          className="pointer-events-none fixed rounded-2xl ring-4 ring-accent transition-all duration-300"
          style={{
            top: box.top - pad,
            left: box.left - pad,
            width: box.width + pad * 2,
            height: box.height + pad * 2,
            boxShadow: "0 0 0 9999px rgba(17,17,17,0.35)",
          }}
        />
      )}
      <div
        className="fixed w-[300px] rounded-3xl bg-[#111111] p-5 text-[#F6F4EE] shadow-2xl transition-all duration-300"
        style={cardStyle}
      >
        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-accent">
          {index + 1} {t("of")} {active.length}
        </p>
        <p className="mt-1.5 text-base font-semibold">{t(step.title)}</p>
        <p className="mt-1 text-sm text-[#F6F4EE]/75">{t(step.text)}</p>
        <div className="mt-4 flex items-center justify-between">
          <button type="button" onClick={finish} className="text-sm text-[#F6F4EE]/60 hover:text-[#F6F4EE]">
            {t("Skip")}
          </button>
          <button
            type="button"
            onClick={() => (last ? finish() : setIndex(index + 1))}
            className="rounded-full bg-accent px-4 py-1.5 text-sm font-semibold text-accent-foreground"
          >
            {last ? t("Got it") : t("Next")}
          </button>
        </div>
      </div>
    </div>
  );
}
