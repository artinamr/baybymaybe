/** Small curves the film is timed with. */

export const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);
/** 0 at a, 1 at b, clamped. */
export const range = (x: number, a: number, b: number) => clamp01((x - a) / (b - a));
export const smooth = (x: number) => {
  const t = clamp01(x);
  return t * t * (3 - 2 * t);
};
/** What a table of [x, y] says at x: straight from one to the next, and as at its ends beyond them. */
export function level(table: [number, number][], x: number): number {
  let i = 0;
  while (i < table.length - 2 && x >= table[i + 1][0]) i++;
  const [[a, p], [b, q]] = [table[i], table[i + 1]];
  return p + (q - p) * range(x, a, b);
}
/** Critically damped spring toward a target (value and velocity in an object). */
export function spring(s: { x: number; v: number }, target: number, w: number, dt: number) {
  const d = s.x - target;
  const c = s.v + w * d;
  const e = Math.exp(-w * dt);
  s.x = target + (d + c * dt) * e;
  s.v = (s.v - w * c * dt) * e;
}
