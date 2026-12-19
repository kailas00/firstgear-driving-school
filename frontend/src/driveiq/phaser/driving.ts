import { reducedMotion, replayStart, smooth } from "./timeline";

export const signalCheckpoint = 6.5;
export const rescueCheckpoint = 7;
const clamp = (x: number) => Math.min(1, Math.max(0, x));
const decelerate = (x: number) => 1 - (1 - clamp(x)) ** 2;

// Rewind only the unsafe branch, then play five seconds of safe motion in four.
function playback(t: number, correct: boolean) {
  const replay = !correct && t >= replayStart;
  const time = replay ? (t - replayStart) * 1.25 : t;
  const rewind = 1 - smooth((t - 1.78) / (replayStart - 1.78));
  return { time, replay, safe: correct || replay, rewind };
}

export function signalApproach(t: number) {
  return {
    nose: 18 + 76 * t, lane: 0, braking: false, light: t < 4 ? 2 : 1,
    pulse: Math.exp(-3 * Math.abs(t - 4.2)), cross: 0, danger: 0, replay: false,
  };
}

export function signalOutcome(t: number, correct: boolean, option: number) {
  const { time, replay, safe, rewind } = playback(t, correct);
  if (safe) {
    return {
      nose: 512 + 95 * decelerate(time / 2.5), lane: 0, braking: true,
      light: time < 2.55 ? 1 : 0, pulse: 0,
      cross: 680 * clamp((time - 2.88) / 2.12) ** (reducedMotion() ? 1 : 2), danger: 0, replay,
    };
  }
  const action = Math.min(t, 1.78) * rewind;
  const advance = smooth(action / (option === 0 ? 1.18 : 1.48));
  return {
    nose: 512 + 272 * advance, lane: option === 3 ? 36 * advance : 0,
    light: action > .78 ? 0 : 1, pulse: 0,
    braking: action >= 1.28, cross: 151 * smooth((action - .83) / .72),
    danger: smooth((t - 1.1) / .35) * rewind, replay,
  };
}

export function rescueApproach(t: number) {
  return {
    road: t * 165, learner: 480 + 5 * t, shift: 0,
    bus: 960 + t * 5, bike: 240 - t * 5, bikeLane: 105 * (1 - smooth((t - 1) / 2.5)),
    van: -347 + 502 * clamp((t - 3) / 4) ** (reducedMotion() ? 1 : 1.45), vanShift: 0,
    mirror: smooth((t - 4.4) / .8), glance: 0, flash: smooth((t - 3) / .4),
    braking: false, vanBrake: false, bikeBrake: false,
    danger: 0, focus: 0, replay: false,
  };
}

export function rescueOutcome(t: number, correct: boolean, option: number) {
  const { time, replay, safe, rewind } = playback(t, correct);
  const start = rescueApproach(rescueCheckpoint);
  if (safe) {
    const yieldLeft = smooth((time - .4) / 1.4) - smooth((time - 3.8) / 1.2);
    return {
      ...start, replay, road: start.road + 165 * time,
      learner: 515 - 83 * yieldLeft, shift: -30 * yieldLeft,
      van: 155 + (reducedMotion() ? 337 * time : 182 * time + 31 * time ** 2),
      bike: 205 - 84 * yieldLeft, bus: 995 + 15 * time,
      glance: smooth(time / .3) - smooth((time - .4) / .4),
      mirror: 1 - smooth((time - .48) / .75),
      flash: 1 - smooth((time - 3) / 1.3), braking: time > .4 && time < 1.8,
    };
  }

  const race = option === 0;
  const stop = option === 1;
  // Reverse the original path in time so the learner returns to the left
  // lane before the ambulance comes back alongside during replay.
  const action = Math.min(t, 1.78) * rewind;
  const advance = smooth(action / 1.42);
  const brake = decelerate(action / 1.22);
  const pass = smooth(action / 1.2);
  const follow = smooth((action - 1.15) / .57);
  // Pan with the traffic as the learner brakes to a standstill.
  const stopTravel = 49.5 * decelerate(action / .6);
  const camera = stop ? stopTravel + 131 * smooth(action / 1.55) : 165 * action;
  return {
    ...start, road: start.road + camera,
    learner: 515 + (race ? 110 * advance : stop ? stopTravel - camera : 38 * follow),
    shift: race ? 41 * advance : stop ? 0 : 107 * follow,
    van: 155 + (race ? 168 * brake : stop ? -85 * advance : 642 * pass),
    vanShift: race ? -21 * advance : 0, bike: 205 + (stop ? 53 * brake : 0),
    bus: 995 + 75 * advance, mirror: 1 - smooth(t / .8) * rewind,
    braking: stop || action > 1.3, vanBrake: race && action > .72, bikeBrake: stop && action > .42,
    danger: smooth((t - (stop ? .48 : 1.02)) / .32) * rewind,
    focus: race ? 593 : stop ? 372 : 786,
  };
}
