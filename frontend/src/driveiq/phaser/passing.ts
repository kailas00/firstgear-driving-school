import { curve, replayStart, smooth } from "./timeline";

export const bendCheckpoint = 7;
export const bendDuration = 6;
export const mirrorCheckpoint = 6;
export const restrictionEnd = 2440;
export const bend = (x: number) => 96 * curve((x - 2010) / 420);

// Integrate constant speed followed by linear braking to a complete stop.
function stoppingDistance(t: number, speed: number, cruise: number, brake: number) {
  const fraction = Math.max(0, Math.min(1, (t - cruise) / brake));
  return speed * (Math.min(t, cruise) + brake * (fraction - fraction ** 2 / 2));
}

function clock(t: number, correct: boolean, duration: number) {
  const replay = !correct && t >= replayStart;
  // Travel backwards along the same path before the corrective replay.
  const rewind = 1 - smooth((t - 1.78) / (replayStart - 1.78));
  return {
    replay,
    safe: correct || replay,
    time: replay ? (t - replayStart) * duration / 4 : t,
    action: Math.min(t, 1.78) * rewind,
  };
}

export function bendApproach(t: number) {
  return {
    camera: 175 * t, learner: 170, truck: 635, lane: 0,
    oncoming: 2600 - 175 * t, braking: false, signal: false,
    danger: 0, replay: false,
  };
}

export function bendOutcome(t: number, correct: boolean, option: number) {
  const { replay, safe, time, action } = clock(t, correct, bendDuration);
  const start = bendApproach(bendCheckpoint);
  if (safe) {
    // Compress the journey through the curve, keeping the convoy together.
    const travel = time < 2 ? 175 * time + 55 * time ** 2 : 395 * time - 220;
    const pass = smooth((time - 3.85) / 1.6);
    const camera = start.camera + travel + 400 * pass;
    return {
      camera, learner: 170 + 520 * pass, truck: 635 - 400 * pass,
      oncoming: 2600 - 315 * time - camera,
      lane: smooth((time - 3.35) / .55) - smooth((time - 5.4) / .6),
      signal: time > 3.18 && time < 3.86, braking: false, danger: 0, replay,
    };
  }
  const advance = smooth(action / (option === 0 ? 1.18 : 1.46));
  const travel = stoppingDistance(action, 175, 1.1, .35);
  return {
    camera: start.camera + travel,
    learner: 170 + 330 * advance, truck: 635,
    lane: smooth(action / .76), oncoming: start.oncoming - travel - 396.25 * smooth(action / 1.45),
    signal: false, braking: action > 1.07,
    danger: smooth((action - 1.12) / .31), replay,
  };
}

export function mirrorApproach(t: number) {
  return {
    road: t * 174, learner: 550, bike: 40 + 391 * smooth(t / mirrorCheckpoint),
    lane: 0, signal: t >= 1.3, blink: t, braking: false,
    mirror: smooth((t - .7) / .5), left: smooth((t - .7) / .5) - smooth((t - 3) / .5),
    check: 0, danger: 0, replay: false,
  };
}

export function mirrorOutcome(t: number, correct: boolean, option: number) {
  const { replay, safe, time, action } = clock(t, correct, 5);
  const start = mirrorApproach(mirrorCheckpoint);
  if (safe) {
    return {
      ...start, replay, road: start.road + time * 174,
      bike: start.bike + 1040 * smooth(time / 3.45),
      signal: time >= 3 && time < 4.85, blink: time - 3,
      check: smooth((time - 2.38) / .38) - smooth((time - 2.95) / .4),
      mirror: 1 - smooth((time - 3.55) / .65),
      lane: smooth((time - 3.42) / 1.45),
    };
  }
  const turn = smooth(action / (option === 0 ? .9 : 1.25));
  return {
    ...start, road: start.road + stoppingDistance(action, 174, .8, .4), replay,
    learner: start.learner + (option === 2 ? 58 : 0) * turn,
    bike: start.bike + (option === 2 ? 84 : 36) * turn,
    lane: .29 * turn, braking: action > .78, blink: mirrorCheckpoint + action,
    danger: smooth((action - .72) / .4),
  };
}
