"use client";

import { useEffect, useState } from "react";

const WORDS = [
  { text: "calm", lang: "en" },
  { text: "शांत", lang: "hi" },
  { text: "ശാന്തം", lang: "ml" },
];

/**
 * Cycles "calm" through English, Hindi and Malayalam with a slide-and-fade.
 * All three words sit in one grid cell, so the box keeps the width of the
 * widest word and the headline never jumps.
 */
export function RotatingWord() {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const id = window.setInterval(() => setIndex((i) => (i + 1) % WORDS.length), 2600);
    return () => window.clearInterval(id);
  }, []);

  return (
    <span className="inline-grid overflow-hidden align-bottom">
      <span className="sr-only">calm</span>
      {WORDS.map((w, i) => (
        <span
          key={w.lang}
          lang={w.lang}
          aria-hidden="true"
          style={{ gridArea: "1 / 1" }}
          className={`block text-center transition-all duration-700 ease-in-out ${
            i === index
              ? "translate-y-0 opacity-100"
              : i === (index + WORDS.length - 1) % WORDS.length
                ? "-translate-y-full opacity-0"
                : "translate-y-full opacity-0"
          }`}
        >
          {w.text}
        </span>
      ))}
    </span>
  );
}
