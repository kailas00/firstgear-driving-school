import { useEffect, useState } from "react";
import { disclaimer, maximum, readResult, type Result } from "./quiz";
import { challengeCount } from "@/driveiq/data/scenarios";

export default function LandingScreen({ onStart }: { onStart: () => void }) {
  const [last, setLast] = useState<Result | null>(null);
  useEffect(() => {
    const id = requestAnimationFrame(() => setLast(readResult()));
    return () => cancelAnimationFrame(id);
  }, []);

  return (
    <div className="landing">
      <section className="intro">
        <div className="skyline" aria-hidden="true">
          <div className="taxi" />
        </div>
        <div className="copy">
          <h1>Drive<span>IQ</span></h1>
          <h2>Learn. Decide. Drive.</h2>
          <p>Watch animated scenes from Indian roads. Choose what you�d do next and test your driving skills.</p>
          <div className="badge">
            <svg width="19" height="19" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path d="M2 1h2v18H2zm3 1h13v10H5zm1 1v4h4V3zm8 0v4h3V3zm-4 4v4h4V7z" fillRule="evenodd" />
            </svg>
            {challengeCount} Challenges
          </div>
          <button className="start" onClick={onStart}>
            START
            <svg width="27" height="27" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M3 12h17m-7-7 7 7-7 7" />
            </svg>
          </button>
          {last && <p className="last">Last score: {last.score}/{maximum} ({last.accuracy}%)</p>}
        </div>
      </section>
      <footer>{disclaimer}</footer>
    </div>
  );
}
