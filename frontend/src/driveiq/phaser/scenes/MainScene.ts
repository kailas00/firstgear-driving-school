import type { Scenario } from "@/driveiq/data/scenarios";
import type { Bridge } from "../events";
import { glow } from "../fleet";
import { replayStart, smooth } from "../timeline";
import QuizScene from "./QuizScene";

export type Frame = {
  approach: number;
  safe: number;
  risk: number;
  danger: number;
  replay: boolean;
  choice: number;
};

export function frame(t: number, correct: boolean, choice: number): Frame {
  const replay = !correct && t >= replayStart;
  const safe = correct ? t / 5 : replay ? (t - replayStart) / 4 : 0;
  const risk = correct || replay ? 0 : smooth(t / 1.32) * (1 - smooth((t - 1.72) / .88));
  return { approach: 1, safe: Math.min(1, safe), risk, danger: smooth((risk - .66) / .32), replay, choice };
}

export default abstract class MainScene extends QuizScene<Frame> {
  constructor(bridge: Bridge, scenario: Scenario) {
    super(bridge, scenario, scenario.group === 1 ? 6 : 6.5,
      t => ({ ...frame(0, true, -1), approach: t / (scenario.group === 1 ? 6 : 6.5) }),
      frame);
  }

  protected artwork(): Record<string, string> {
    return { hazard: glow("#ff3020") };
  }

  protected warning() {
    const halo = this.add.image(0, 0, "hazard").setScale(2.2);
    const ring = this.add.circle(0, 0, 68).setStrokeStyle(6, 0xff4b30);
    return (x: number, y: number, p: Frame) => {
      const strength = p.danger * this.warningAlpha;
      halo.setPosition(x, y).setAlpha(strength);
      ring.setPosition(x, y).setAlpha(strength);
    };
  }
}
