export const checkpoint = 7;
export const safeDuration = 5;
export const replayStart = 2.6;
export const unsafeDuration = replayStart + 4;
const unit = (t: number) => Math.max(0, Math.min(t, 1));
const preference = typeof window === "undefined" ? null : window.matchMedia("(prefers-reduced-motion: reduce)");
export const reducedMotion = () => preference?.matches ?? false;
export const curve = (t: number) => unit(t) ** 2 * (3 - 2 * unit(t));
export const smooth = (t: number) => reducedMotion() ? unit(t) : curve(t);

// Nose position in pixels. Cruise at 60 px/s and brake to 38 px/s.
export function approach(t: number) {
  const time = Math.min(checkpoint, t);
  const nose = 12 + (time < 1 ? 30 * time ** 2 : 60 * (time - .5))
    - 5.5 * Math.max(0, time - 5) ** 2;
  const walk = unit((time - 2.8) / 4.2);
  return {
    nose, progress: .5 * (reducedMotion() ? walk : walk ** 1.25), braking: time >= 5,
    offset: 0, danger: 0, replay: false,
  };
}

function safe(t: number) {
  const stop = unit(t / 1.25);
  const drive = unit((t - 3.15) / 1.85);
  // Ease up to cruising speed over the first half of the departure.
  const distance = drive < .5 ? drive ** 2 : drive - .25;
  return {
    nose: 380 + 23.75 * (2 * stop - stop ** 2) + 1220 * (reducedMotion() ? drive : distance / .75),
    progress: .5 + .5 * (reducedMotion() ? unit(t / 3.05) : 1 - (1 - unit(t / 3.05)) ** 1.45),
    braking: t < 3.15, offset: 0, danger: 0, replay: false,
  };
}

export function outcome(t: number, correct: boolean, option: number) {
  if (correct) return safe(t);
  if (t >= replayStart) return { ...safe((t - replayStart) * 1.25), replay: true };
  const advance = smooth(t / (option === 0 ? .85 : 1.1));
  const rewind = 1 - smooth((t - 1.65) / .95);
  return {
    nose: 380 + 226 * advance * rewind,
    progress: .5 + .065 * smooth(t / 1.1) * rewind,
    braking: t >= .8,
    offset: option === 3 ? 47 * advance * rewind : 0,
    danger: smooth((t - .45) / .35) * rewind,
    replay: false,
  };
}
