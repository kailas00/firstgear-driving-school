"use client";

import { useState } from "react";
import type { Scenario } from "@/driveiq/data/scenarios";

type Hotspot = {
  id: string;
  x: number;
  y: number;
  label: string;
  detail: string;
};

type Props = {
  scenario: Scenario;
  phase: "question" | "feedback";
  isCorrect: boolean | null;
};

function getHotspots(s: Scenario): Hotspot[] {
  switch (s.group) {
    case 1:
      return [
        { id: "h1", x: 52, y: 46, label: "Zebra Crossing", detail: "Pedestrians on or entering the stripes have right of way." },
        { id: "h2", x: 24, y: 66, label: "Stopping Point", detail: "Stop behind the white line so the crossing stays clear." },
      ];
    case 2:
      return [
        { id: "h1", x: 74, y: 26, label: "Signal Aspect", detail: "Read the active light before committing past the line." },
        { id: "h2", x: 48, y: 68, label: "Stop Line", detail: "Do not block the junction or zebra crossing." },
      ];
    case 3:
      return [
        { id: "h1", x: 30, y: 48, label: "Cautionary Sign", detail: "Red triangle warns of a hazard ahead — slow down early." },
        { id: "h2", x: 68, y: 54, label: "Road Ahead", detail: "Adjust speed and lane position before reaching the hazard." },
      ];
    case 4:
      return [
        { id: "h1", x: 30, y: 48, label: "Mandatory Sign", detail: "Red circle/octagon is a strict legal rule, not a suggestion." },
        { id: "h2", x: 68, y: 54, label: "Compliance Zone", detail: "Rule applies immediately from the sign onward." },
      ];
    case 5:
      return [
        { id: "h1", x: 32, y: 46, label: "Informatory Sign", detail: "Blue rectangle gives lane, route, or facility guidance." },
        { id: "h2", x: 70, y: 58, label: "Lane Guidance", detail: "Choose your lane early without sudden swerving." },
      ];
    case 6:
      return [
        { id: "h1", x: 50, y: 42, label: "Overtaking Line", detail: "Check sight distance, mirrors, and center-line markings." },
        { id: "h2", x: 28, y: 64, label: "Safe Buffer", detail: "Keep lateral space when passing two-wheelers or slower vehicles." },
      ];
    case 7:
      return [
        { id: "h1", x: 50, y: 50, label: "Conflict Zone", detail: "Yield to traffic already in the roundabout or on the main road." },
        { id: "h2", x: 72, y: 34, label: "Priority Flow", detail: "In India (left-hand drive), yield to traffic approaching from your right." },
      ];
    case 8:
      return [
        { id: "h1", x: 46, y: 52, label: "Stopping Gap", detail: "Wet roads and speed breakers require extra braking distance." },
        { id: "h2", x: 72, y: 34, label: "Visibility", detail: "Use dipped (low) beams in rain so oncoming drivers aren't dazzled." },
      ];
    case 9:
      return [
        { id: "h1", x: 34, y: 42, label: "Hazard Zone", detail: "Expect sudden movement near schools, gates, or dark stretches." },
        { id: "h2", x: 64, y: 62, label: "Speed Control", detail: "Slow down early so you can stop within clear sight." },
      ];
    case 10:
      return [
        { id: "h1", x: 44, y: 48, label: "Safety Check", detail: "Mirrors, blind spots, documents, and alertness prevent crashes." },
        { id: "h2", x: 70, y: 52, label: "Blind Zone", detail: "Always shoulder-check before changing lanes or turning." },
      ];
  }
}

function CarTop({
  x,
  y,
  color = "#0f766e",
  label,
  brake = false,
  rotate = 0,
}: {
  x: number;
  y: number;
  color?: string;
  label?: string;
  brake?: boolean;
  rotate?: number;
}) {
  return (
    <g transform={`translate(${x}, ${y}) rotate(${rotate})`}>
      <rect x="-36" y="-19" width="72" height="38" rx="10" fill={color} stroke="#0f172a" strokeWidth="2.5" />
      <rect x="-14" y="-14" width="32" height="28" rx="5" fill="#bae6fd" stroke="#0f172a" strokeWidth="1.5" />
      <rect x="-26" y="-13" width="10" height="26" rx="3" fill="#e0f2fe" opacity="0.85" />
      {/* Headlights */}
      <rect x="33" y="-14" width="4" height="8" rx="1.5" fill="#fef08a" />
      <rect x="33" y="6" width="4" height="8" rx="1.5" fill="#fef08a" />
      {/* Brake lights */}
      <rect x="-37" y="-14" width="4" height="8" rx="1.5" fill={brake ? "#ef4444" : "#991b1b"} />
      <rect x="-37" y="6" width="4" height="8" rx="1.5" fill={brake ? "#ef4444" : "#991b1b"} />
      {label && (
        <text x="0" y="34" textAnchor="middle" fontSize="12" fontWeight="700" fill="#0f172a">
          {label}
        </text>
      )}
    </g>
  );
}

function CautionarySign({ id, title }: { id: number; title: string }) {
  return (
    <g transform="translate(230, 175)">
      <rect x="-4" y="55" width="8" height="105" fill="#64748b" />
      <polygon
        points="0,-82 88,68 -88,68"
        fill="#ffffff"
        stroke="#dc2626"
        strokeWidth="14"
        strokeLinejoin="round"
      />
      {id === 12 && (
        <path d="M-16,44 L-16,12 Q-16,-14 14,-22 L28,-26" fill="none" stroke="#111827" strokeWidth="10" strokeLinecap="round" />
      )}
      {id === 13 && (
        <g fill="#111827">
          <polygon points="-32,48 -8,0 12,48" />
          <circle cx="16" cy="18" r="6" />
          <circle cx="26" cy="34" r="7" />
          <circle cx="8" cy="38" r="5" />
        </g>
      )}
      {id === 14 && (
        <g fill="#111827">
          <circle cx="-10" cy="6" r="7" />
          <path d="M-18,16 h16 l4,26 h-6 l-2,-12 h-4 l-2,12 h-6 z" />
          <circle cx="14" cy="10" r="6" />
          <path d="M8,18 h12 l3,24 h-5 l-2,-10 h-3 l-2,10 h-5 z" />
        </g>
      )}
      {id === 15 && (
        <g fill="#111827">
          <rect x="-28" y="14" width="52" height="18" rx="4" />
          <rect x="-22" y="2" width="18" height="14" rx="2" />
          <circle cx="-16" cy="36" r="6" />
          <circle cx="12" cy="36" r="6" />
          <path d="M-36,46 h72" stroke="#111827" strokeWidth="4" />
        </g>
      )}
      {id === 16 && (
        <g stroke="#111827" strokeWidth="7" fill="none">
          <path d="M-24,48 L-24,26 L-12,12 L-12,-14" />
          <path d="M24,48 L24,26 L12,12 L12,-14" />
        </g>
      )}
      {id === 17 && (
        <g fill="none" stroke="#111827" strokeWidth="6" strokeLinecap="round">
          <rect x="-12" y="-4" width="24" height="16" rx="4" fill="#111827" stroke="none" />
          <path d="M-14,22 Q0,14 14,26 Q24,36 4,44" />
          <path d="M14,22 Q0,30 -14,42" />
        </g>
      )}
      <text x="0" y="182" textAnchor="middle" fontSize="14" fontWeight="700" fill="#1e293b">
        {title}
      </text>
    </g>
  );
}

function MandatorySign({ id, title }: { id: number; title: string }) {
  if (id === 21) {
    // Octagonal STOP sign
    return (
      <g transform="translate(230, 175)">
        <rect x="-4" y="65" width="8" height="95" fill="#64748b" />
        <polygon
          points="-34,-78 34,-78 78,-34 78,34 34,78 -34,78 -78,34 -78,-34"
          fill="#dc2626"
          stroke="#ffffff"
          strokeWidth="6"
        />
        <text x="0" y="12" textAnchor="middle" fontSize="34" fontWeight="900" fill="#ffffff" letterSpacing="2">
          STOP
        </text>
        <text x="0" y="182" textAnchor="middle" fontSize="14" fontWeight="700" fill="#1e293b">
          {title}
        </text>
      </g>
    );
  }
  return (
    <g transform="translate(230, 175)">
      <rect x="-4" y="65" width="8" height="95" fill="#64748b" />
      <circle
        cx="0"
        cy="0"
        r="74"
        fill={id === 18 ? "#dc2626" : id === 20 ? "#1d4ed8" : "#ffffff"}
        stroke="#dc2626"
        strokeWidth="14"
      />
      {id === 18 && <rect x="-42" y="-10" width="84" height="20" rx="4" fill="#ffffff" />}
      {id === 19 && (
        <text x="0" y="18" textAnchor="middle" fontSize="48" fontWeight="900" fill="#111827">
          50
        </text>
      )}
      {id === 20 && (
        <>
          <text x="0" y="18" textAnchor="middle" fontSize="54" fontWeight="900" fill="#ffffff">
            P
          </text>
          <line x1="-46" y1="-46" x2="46" y2="46" stroke="#dc2626" strokeWidth="12" />
        </>
      )}
      {id === 22 && (
        <g>
          <path d="M-26,6 L6,-12 L6,22 Z" fill="#111827" />
          <rect x="-34" y="0" width="12" height="10" fill="#111827" />
          <line x1="-46" y1="-46" x2="46" y2="46" stroke="#dc2626" strokeWidth="11" />
        </g>
      )}
      {id !== 18 && id !== 19 && id !== 20 && id !== 22 && (
        <g>
          <rect x="-30" y="-14" width="22" height="28" rx="4" fill="#111827" />
          <rect x="8" y="-14" width="22" height="28" rx="4" fill="#dc2626" />
          <line x1="-46" y1="-46" x2="46" y2="46" stroke="#dc2626" strokeWidth="11" />
        </g>
      )}
      <text x="0" y="182" textAnchor="middle" fontSize="14" fontWeight="700" fill="#1e293b">
        {title}
      </text>
    </g>
  );
}

function InformatorySign({ id, title }: { id: number; title: string }) {
  const label =
    id === 23
      ? "PUNE 12 km →"
      : id === 24
        ? "DIVIDED HIGHWAY"
        : id === 25
          ? "TOLL PLAZA 500m"
          : id === 26
            ? "ONE WAY ↑"
            : "BUS BAY";
  return (
    <g transform="translate(230, 175)">
      <rect x="-4" y="55" width="8" height="105" fill="#64748b" />
      <rect x="-92" y="-62" width="184" height="124" rx="14" fill="#1d4ed8" stroke="#ffffff" strokeWidth="5" />
      <text x="0" y="6" textAnchor="middle" fontSize="18" fontWeight="800" fill="#ffffff">
        {label}
      </text>
      <text x="0" y="182" textAnchor="middle" fontSize="14" fontWeight="700" fill="#1e293b">
        {title}
      </text>
    </g>
  );
}

function ScenarioArtwork({ scenario, phase, isCorrect }: Props) {
  const night = scenario.id === 4 || scenario.id === 43 || scenario.id === 49;
  const roadBg = night ? "#1e293b" : "#334155";
  const canvasBg = night ? "#0f172a" : "#e0f2fe";

  return (
    <svg viewBox="0 0 800 380" className="h-auto w-full select-none" role="img" aria-label={scenario.title}>
      <rect width="800" height="380" fill={canvasBg} />

      {/* GROUP 1: Zebra Crossings */}
      {scenario.group === 1 && (
        <g>
          <rect x="0" y="75" width="800" height="230" fill={roadBg} />
          <rect x="0" y="60" width="800" height="18" fill="#cbd5e1" />
          <rect x="0" y="302" width="800" height="18" fill="#cbd5e1" />
          {/* Zebra stripes */}
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <rect key={i} x="430" y={88 + i * 36} width="90" height="20" rx="3" fill="#f8fafc" />
          ))}
          {/* Stop line */}
          <rect x="370" y="82" width="10" height="216" fill="#ffffff" />
          {/* Night headlight cone */}
          {night && <polygon points="245,215 470,150 470,280" fill="#fef08a" opacity="0.22" />}
          <CarTop x={210} y={220} color="#0f766e" label="Your Car" brake={phase === "feedback" && !!isCorrect} />
          {/* Pedestrian */}
          <g transform="translate(475, 165)">
            <circle cx="0" cy="-16" r="11" fill="#f97316" stroke="#ffffff" strokeWidth="2" />
            <rect x="-9" y="-3" width="18" height="24" rx="6" fill="#ea580c" />
            {scenario.id === 3 && <circle cx="28" cy="18" r="9" fill="#facc15" stroke="#0f172a" strokeWidth="2" />}
          </g>
          <text x="475" y="45" textAnchor="middle" fontSize="13" fontWeight="700" fill={night ? "#f8fafc" : "#0f172a"}>
            {scenario.id === 3 ? "Child + Ball" : scenario.id === 2 ? "Slow Pedestrian" : "Pedestrian Crossing"}
          </text>
        </g>
      )}

      {/* GROUP 2: Traffic Signals */}
      {scenario.group === 2 && (
        <g>
          <rect x="0" y="95" width="800" height="190" fill={roadBg} />
          <line x1="0" y1="190" x2="800" y2="190" stroke="#facc15" strokeWidth="4" strokeDasharray="18 14" />
          <rect x="440" y="98" width="12" height="184" fill="#ffffff" />
          {scenario.id === 9 && (
            <rect x="470" y="102" width="160" height="176" fill="#facc15" opacity="0.25" stroke="#facc15" strokeWidth="3" strokeDasharray="8 6" />
          )}
          {/* Signal pole */}
          <g transform="translate(590, 95)">
            <rect x="-24" y="-75" width="48" height="115" rx="12" fill="#0f172a" />
            <circle cx="0" cy="-50" r="13" fill={scenario.id === 8 ? "#ef4444" : "#450a0a"} />
            <circle cx="0" cy="-18" r="13" fill={scenario.id === 6 || scenario.id === 10 || scenario.id === 7 ? "#f59e0b" : "#451a03"} />
            <circle cx="0" cy="14" r="13" fill="#052e16" />
          </g>
          <CarTop
            x={scenario.id === 7 ? 450 : 280}
            y={235}
            color="#0f766e"
            label={scenario.id === 7 ? "Past Stop Line" : "Your Car"}
            brake
          />
          {scenario.id === 9 && <CarTop x={690} y={235} color="#64748b" label="Traffic Stopped" />}
        </g>
      )}

      {/* GROUP 3: Cautionary Signs */}
      {scenario.group === 3 && (
        <g>
          <CautionarySign id={scenario.id} title={scenario.title} />
          <g transform="translate(550, 190)">
            <rect x="-150" y="-70" width="300" height="140" rx="18" fill={roadBg} />
            <line x1="-130" y1="0" x2="130" y2="0" stroke="#f8fafc" strokeWidth="4" strokeDasharray="16 12" />
            <CarTop x={-60} y={32} color="#0f766e" label="Reduce Speed" brake />
          </g>
        </g>
      )}

      {/* GROUP 4: Mandatory Signs */}
      {scenario.group === 4 && (
        <g>
          <MandatorySign id={scenario.id} title={scenario.title} />
          <g transform="translate(550, 190)">
            <rect x="-150" y="-70" width="300" height="140" rx="18" fill={roadBg} />
            <line x1="-130" y1="0" x2="130" y2="0" stroke="#f8fafc" strokeWidth="4" strokeDasharray="16 12" />
            <CarTop x={-40} y={32} color="#0f766e" label="Follow Rule" brake={scenario.id === 21} />
          </g>
        </g>
      )}

      {/* GROUP 5: Informatory Signs */}
      {scenario.group === 5 && (
        <g>
          <InformatorySign id={scenario.id} title={scenario.title} />
          <g transform="translate(550, 190)">
            <rect x="-150" y="-70" width="300" height="140" rx="18" fill={roadBg} />
            <line x1="-130" y1="0" x2="130" y2="0" stroke="#f8fafc" strokeWidth="4" strokeDasharray="16 12" />
            <CarTop x={-30} y={32} color="#0f766e" label="Plan Lane Early" />
          </g>
        </g>
      )}

      {/* GROUP 6: Overtaking & Lanes */}
      {scenario.group === 6 && (
        <g>
          <rect x="0" y="75" width="800" height="230" fill={roadBg} />
          <line x1="0" y1="152" x2="800" y2="152" stroke="#f8fafc" strokeWidth="3" strokeDasharray="18 14" />
          <line x1="0" y1="228" x2="800" y2="228" stroke="#f8fafc" strokeWidth="3" strokeDasharray="18 14" />
          {scenario.id === 32 && (
            <rect x="470" y="75" width="120" height="230" fill="#f59e0b" opacity="0.22" />
          )}
          <CarTop x={230} y={262} color="#0f766e" label="Your Car" />
          <CarTop x={470} y={262} color="#64748b" label={scenario.id === 31 ? "Cyclist / Slow" : "Lead Vehicle"} />
          <path d="M275,260 Q360,185 480,190" fill="none" stroke="#38bdf8" strokeWidth="4" strokeDasharray="8 6" />
          {scenario.id === 32 && (
            <text x="530" y="55" textAnchor="middle" fontSize="13" fontWeight="700" fill="#b45309">
              Blind Hill Crest — No Sight
            </text>
          )}
        </g>
      )}

      {/* GROUP 7: Junctions & Roundabouts */}
      {scenario.group === 7 && (
        <g>
          <rect x="0" y="130" width="800" height="120" fill={roadBg} />
          <rect x="340" y="0" width="120" height="380" fill={roadBg} />
          {(scenario.id === 35 || scenario.id === 38) && (
            <>
              <circle cx="400" cy="190" r="88" fill={roadBg} stroke="#f8fafc" strokeWidth="4" />
              <circle cx="400" cy="190" r="36" fill="#22c55e" stroke="#ffffff" strokeWidth="4" />
            </>
          )}
          <CarTop x={250} y={220} color="#0f766e" label="Your Car" brake />
          <CarTop
            x={400}
            y={95}
            color={scenario.id === 38 ? "#dc2626" : "#64748b"}
            label={scenario.id === 38 ? "Ambulance" : "Right-of-Way"}
            rotate={90}
          />
        </g>
      )}

      {/* GROUP 8: Distance & Weather */}
      {scenario.group === 8 && (
        <g>
          <rect x="0" y="95" width="800" height="190" fill={roadBg} />
          {scenario.id === 40 && (
            <g stroke="#38bdf8" strokeWidth="3" opacity="0.6">
              {[120, 220, 320, 420, 520, 620].map((rx) => (
                <line key={rx} x1={rx} y1="20" x2={rx - 20} y2="80" />
              ))}
            </g>
          )}
          {scenario.id === 41 && <rect x="440" y="95" width="24" height="190" fill="#facc15" />}
          <CarTop x={210} y={190} color="#0f766e" label="Your Car" brake />
          <CarTop x={560} y={190} color="#64748b" label={scenario.id === 41 ? "Ahead" : "Lead Car"} />
          <line x1="252" y1="150" x2="518" y2="150" stroke="#38bdf8" strokeWidth="4" />
          <text x="385" y="138" textAnchor="middle" fontSize="13" fontWeight="700" fill="#f8fafc">
            {scenario.id === 39 ? "Safe 3-Second Gap" : scenario.id === 41 ? "Slow for Speed Breaker" : "Extra Braking Margin"}
          </text>
        </g>
      )}

      {/* GROUP 9: School / Unlit / Railway Gate */}
      {scenario.group === 9 && (
        <g>
          <rect x="0" y="95" width="800" height="190" fill={roadBg} />
          {scenario.id === 44 && (
            <g>
              <rect x="460" y="0" width="28" height="380" fill="#78350f" />
              <line x1="466" y1="0" x2="466" y2="380" stroke="#cbd5e1" strokeWidth="5" />
              <line x1="482" y1="0" x2="482" y2="380" stroke="#cbd5e1" strokeWidth="5" />
              <rect x="418" y="95" width="12" height="190" fill="#dc2626" />
            </g>
          )}
          {night && <polygon points="245,190 520,120 520,260" fill="#fef08a" opacity="0.22" />}
          <CarTop x={210} y={190} color="#0f766e" label="Your Car" brake />
          <text x="580" y="60" textAnchor="middle" fontSize="14" fontWeight="700" fill={night ? "#f8fafc" : "#0f172a"}>
            {scenario.title}
          </text>
        </g>
      )}

      {/* GROUP 10: Documents, Blind Spot, Fatigue, Fog */}
      {scenario.group === 10 && (
        <g>
          {scenario.id === 45 ? (
            <g transform="translate(150, 95)">
              {["DL", "RC", "Insurance", "PUC"].map((doc, idx) => (
                <g key={doc} transform={`translate(${idx * 130}, 0)`}>
                  <rect width="108" height="160" rx="14" fill="#ffffff" stroke="#0f766e" strokeWidth="3" />
                  <text x="54" y="88" textAnchor="middle" fontSize="22" fontWeight="800" fill="#0f766e">
                    {doc}
                  </text>
                </g>
              ))}
            </g>
          ) : (
            <g>
              <rect x="0" y="95" width="800" height="190" fill={roadBg} />
              {/* Blind spot cone */}
              <polygon points="330,175 180,105 180,155" fill="#ef4444" opacity="0.35" />
              <CarTop x={360} y={205} color="#0f766e" label="Your Car" />
              <CarTop x={210} y={135} color="#f97316" label={scenario.id === 46 ? "Blind Spot" : "Nearby Vehicle"} />
            </g>
          )}
        </g>
      )}

      {/* Phase feedback banner on diagram */}
      {phase === "feedback" && (
        <g transform="translate(400, 342)">
          <rect
            x="-170"
            y="-20"
            width="340"
            height="34"
            rx="17"
            fill={isCorrect ? "#15803d" : "#b91c1c"}
          />
          <text x="0" y="2" textAnchor="middle" fontSize="14" fontWeight="800" fill="#ffffff">
            {isCorrect ? "✓ Safe Decision Verified" : "✕ Hazard Risk — Review Rule Below"}
          </text>
        </g>
      )}
    </svg>
  );
}

export default function ScenarioInfographic({ scenario, phase, isCorrect }: Props) {
  const hotspots = getHotspots(scenario);
  const [activeId, setActiveId] = useState<string>(hotspots[0]?.id ?? "");
  const active = hotspots.find((h) => h.id === activeId) ?? hotspots[0];

  return (
    <div className="space-y-3">
      <div className="relative overflow-hidden rounded-2xl border bg-slate-50 shadow-sm">
        <ScenarioArtwork scenario={scenario} phase={phase} isCorrect={isCorrect} />

        {/* Interactive Hotspot Pins */}
        {hotspots.map((spot, idx) => {
          const isSelected = active?.id === spot.id;
          return (
            <button
              key={spot.id}
              type="button"
              onClick={() => setActiveId(spot.id)}
              style={{ left: `${spot.x}%`, top: `${spot.y}%` }}
              aria-label={`Inspect ${spot.label}`}
              className={`absolute -translate-x-1/2 -translate-y-1/2 flex size-7 items-center justify-center rounded-full border-2 text-xs font-bold shadow transition-transform hover:scale-110 ${
                isSelected
                  ? "border-white bg-amber-500 text-slate-950 scale-110"
                  : "border-white bg-slate-900/85 text-white"
              }`}
            >
              {idx + 1}
            </button>
          );
        })}
      </div>

      {/* Interactive Callout Legend */}
      {active && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border bg-white px-3.5 py-2.5 text-xs text-slate-700">
          <div>
            <span className="font-bold text-slate-900">{active.label}: </span>
            <span>{active.detail}</span>
          </div>
          <div className="flex gap-1.5">
            {hotspots.map((spot, idx) => (
              <button
                key={spot.id}
                type="button"
                onClick={() => setActiveId(spot.id)}
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition-colors ${
                  active.id === spot.id
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {idx + 1}. {spot.label}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
