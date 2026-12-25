import * as THREE from "three";
import { samNear } from "./script";
import { X } from "./line";

/**
 * THE CAMERA: one unbroken move through the factory, keyed on the film's
 * clock. A key is an eye, a point to look at, a lens and where on screen the
 * subject sits; some keys ride with Sam's tile, most are set. The keys are
 * joined by a shape-preserving Hermite curve (no overshoot past a key), then
 * averaged over a short window of film time, so no corner is left anywhere
 * between them (cameraSmooth).
 *
 * The words stand on the floor, across the lower third; the picture has the
 * rest, so a subject sits in the middle and a little above it (ppy 0.41). The old half and the new half share their shots: the same
 * place seen from the same spot, the other way of working.
 */

type Pt = (P: number) => THREE.Vector3;
/** `dof`: the aperture, 0 (everything sharp) … 1 (the subject alone sharp); left out, a third. */
export type Key = { P: number; eye: Pt; at: Pt; fov: number; ppx?: number; ppy?: number; roll?: number; dof?: number };

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const fix = (x: number, y: number, z: number): Pt => () => V(x, y, z);
/** Ride with Sam's tile (its height eased out by `k`, so a climb does not lift the whole frame). */
const sam =
  (dx: number, dy: number, dz: number, k = 1): Pt =>
  (P) => {
    const s = samNear(P);
    return V(s[0] + dx, 1.3 + (s[1] - 1.3) * k + dy, s[2] + dz);
  };

/** A composed frame, held a moment either side of a rest. */
function hold(P: number, eye: Pt, at: Pt, fov: number, o: { ppx?: number; ppy?: number; half?: number; dof?: number; roll?: number } = {}): Key[] {
  const { half = 0.05, ...rest } = o;
  return [
    { P: P - half, eye, at, fov, ...rest },
    { P: P + half, eye, at, fov, ...rest },
  ];
}

export const KEYS: Key[] = [
  // OPEN: the whole hall, its name on the wall; then down to the tiles as they come.
  { P: 0, eye: fix(9.4, 4.1, 28.6), at: fix(9.4, 5.1, -6), fov: 38, ppy: 0.47, dof: 0.05 },
  ...hold(0.3, fix(9.2, 3.9, 27.6), fix(9.2, 5.0, -6), 38, { ppy: 0.47, dof: 0.05 }),
  { P: 0.6, eye: fix(4.4, 3.2, 17), at: fix(1.0, 2.2, -2), fov: 36, dof: 0.2 },
  ...hold(0.9, sam(3.4, 1.0, 7.6, 0.6), sam(0.5, 0.75, 0, 0.6), 34, { dof: 0.5 }),
  { P: 1.3, eye: sam(2.4, 0.75, 4.9, 0.9), at: sam(0.2, 0.32, 0), fov: 30, dof: 0.6 },
  ...hold(1.7, sam(1.35, 0.42, 3.15), sam(0.12, 0.02, 0), 27, { dof: 0.75 }),
  // THE WEBSITE: round behind Sam to face the phone as they do.
  ...hold(2.3, fix(-1.6, 2.4, 8.2), fix(5.4, 1.95, -0.3), 31, { dof: 0.35 }),
  ...hold(2.9, fix(-0.9, 2.3, 7.4), fix(5.7, 1.95, -0.3), 31, { dof: 0.35 }),
  { P: 3.16, eye: fix(-1.6, 2.7, 7.2), at: fix(4.2, 1.7, -0.4), fov: 35 },
  ...hold(3.5, fix(-8.6, 3.5, 9.4), fix(-0.4, 1.75, -1.0), 39, { half: 0.08, dof: 0.2 }),
  { P: 3.98, eye: fix(-2.4, 2.8, 7.2), at: fix(4.4, 1.7, -0.3), fov: 35 },
  ...hold(4.3, fix(1.6, 1.9, 5.6), fix(5.9, 1.6, 0), 30, { half: 0.03, dof: 0.4 }),
  // Out the other side, and up the climb with it.
  { P: 4.54, eye: fix(9.4, 1.8, 5.2), at: fix(8.4, 1.5, 0), fov: 32 },
  ...hold(4.76, fix(12.3, 2.0, 6.0), fix(10.1, 1.75, 0), 33, { half: 0.03 }),
  { P: 5.06, eye: fix(17.6, 4.7, 6.0), at: fix(14.6, 3.0, 0), fov: 36 },
  // THE INBOX: down on to the tray; then back, as the night goes by behind it.
  ...hold(5.42, fix(18.1, 3.55, 4.2), fix(16.95, 0.95, 0.1), 33, { dof: 0.45 }),
  ...hold(5.98, fix(19.6, 2.5, 9.8), fix(16.8, 2.9, -2), 38, { dof: 0.12 }),
  ...hold(6.5, fix(19.2, 2.3, 9.4), fix(16.8, 3.0, -2), 38, { dof: 0.12 }),
  ...hold(7.08, fix(18.6, 2.6, 7.2), fix(16.9, 2.2, -0.6), 36, { ppx: 0.6, dof: 0.2 }),
  // Out of the bottom of it.
  { P: 7.36, eye: fix(20.3, 1.9, 4.4), at: fix(18.2, 0.95, 0), fov: 32 },
  ...hold(7.58, fix(21.2, 1.75, 4.2), fix(19.5, 1.0, 0), 31, { half: 0.03, dof: 0.5 }),
  { P: 7.86, eye: fix(25.6, 2.5, 7.0), at: fix(26.2, 1.4, 0), fov: 34 },
  // THE ADMIN: the same frame three times.
  ...[0, 1, 2].flatMap((i) => hold([8.34, 8.98, 9.58][i], fix(X.beds[i] - 1.7, 2.55, 6.0), fix(X.beds[i] + 0.04, 1.42, 0), 32, { ppy: 0.4, half: 0.08, dof: 0.4 })),
  ...hold(10.14, fix(37.4, 2.75, 2.75), fix(37.02, 1.32, 0.05), 31, { half: 0.04, dof: 0.6 }),
  // THE FOLLOW-UP: along the last belt to where it stops.
  { P: 10.5, eye: fix(39.8, 2.6, 5.6), at: fix(39.0, 1.6, 0), fov: 34 },
  ...hold(11.0, fix(42.2, 2.55, 7.6), fix(41.3, 1.65, 0), 35, { dof: 0.3 }),
  ...hold(11.68, fix(46.6, 2.35, 6.4), fix(43.4, 1.9, 0.2), 34, { dof: 0.4 }),
  { P: 12.06, eye: fix(46.7, 2.5, 6.0), at: fix(44.2, 1.7, 0.4), fov: 33 },
  ...hold(12.56, fix(45.9, 2.6, 4.7), fix(44.95, 0.95, 0.75), 29, { dof: 0.6 }),
  // YOU: back along the whole line to the one who turns it.
  { P: 12.92, eye: fix(36, 2.7, 10.6), at: fix(33, 1.7, 0), fov: 38 },
  ...hold(13.36, fix(21.5, 1.95, 6.6), fix(24.62, 1.32, 2.9), 31, { half: 0.08, dof: 0.4 }),
  { P: 13.8, eye: fix(22.4, 2.2, 13), at: fix(24.4, 2.4, 0), fov: 34, dof: 0.12 },
  ...hold(14.42, fix(24.4, 2.7, 27.8), fix(24.4, 4.6, -6), 32, { ppy: 0.47, half: 0.1, dof: 0.04 }),
  // THE TURN: the hands; the silence; every lost tile in the air; then the wave.
  { P: 14.8, eye: fix(23.6, 2.0, 11), at: fix(24.4, 1.7, 2.4), fov: 32 },
  ...hold(15.1, fix(22.9, 1.75, 6.2), fix(24.55, 1.34, 2.9), 28, { half: 0.04, dof: 0.5 }),
  { P: 15.8, eye: fix(23.4, 1.7, 10), at: fix(24.4, 2.3, 1.6), fov: 34, dof: 0.2 },
  ...hold(16.2, fix(24.4, 1.9, 13.4), fix(24.4, 3.05, 0), 38, { ppy: 0.5, half: 0.06, dof: 0.12 }),
  { P: 16.62, eye: fix(24.2, 6.6, 24), at: fix(23.4, 2.4, -2), fov: 40, dof: 0.04 },
  ...hold(17.0, fix(23.8, 8.6, 27.4), fix(23.4, 3.0, -4), 40, { ppy: 0.5, half: 0.06, dof: 0.04 }),
  ...hold(17.72, fix(24.4, 2.7, 27.8), fix(24.4, 4.6, -6), 32, { ppy: 0.47, half: 0.07, dof: 0.04 }),
  // THE NEW WEBSITE: the same frame as before; this time the way is open.
  { P: 18.02, eye: fix(9, 3.0, 15), at: fix(8.5, 2.2, -1), fov: 34 },
  ...hold(18.36, fix(-0.9, 2.3, 7.4), fix(5.7, 1.95, -0.3), 31, { dof: 0.3 }),
  { P: 18.7, eye: fix(5.6, 2.0, 6.4), at: fix(7.6, 1.8, 0), fov: 33 },
  ...hold(19.0, fix(11.2, 2.05, 6.2), fix(8.9, 1.75, 0), 33, { half: 0.04 }),
  ...hold(19.42, fix(13.6, 1.95, 5.6), fix(11.0, 1.6, 0.1), 31),
  // THE ANSWER.
  { P: 19.8, eye: fix(16.4, 2.3, 7.6), at: fix(15.4, 2.1, 0), fov: 34 },
  ...hold(20.5, fix(17.6, 2.3, 8.6), fix(16.9, 2.45, -0.8), 34, { half: 0.2, dof: 0.5 }),
  ...hold(21.36, fix(19.0, 2.3, 8.8), fix(17.8, 2.45, -0.6), 35, { half: 0.1, dof: 0.3 }),
  // THE PLATFORM: one travel past three sheets that fill themselves in.
  { P: 21.74, eye: fix(24.4, 2.6, 8.6), at: fix(25, 1.9, 0), fov: 35 },
  ...hold(22.12, fix(27.3, 2.35, 7.6), fix(28.9, 2.3, -0.8), 33, { ppy: 0.42, half: 0.05, dof: 0.5 }),
  ...hold(22.68, fix(31.3, 2.35, 7.6), fix(32.9, 2.3, -0.8), 33, { ppy: 0.42, half: 0.1, dof: 0.5 }),
  ...hold(23.4, fix(35.3, 2.35, 7.6), fix(36.9, 2.3, -0.8), 33, { ppy: 0.42, half: 0.1, dof: 0.5 }),
  // THE WAY BACK: the bend.
  ...hold(24.34, fix(42.0, 2.3, 8.7), fix(41.1, 2.45, -0.8), 35, { half: 0.1, dof: 0.5 }),
  ...hold(25.4, fix(42.5, 2.35, 8.6), fix(41.3, 2.45, -0.8), 35, { half: 0.1, dof: 0.5 }),
  // YOU: six o'clock.
  { P: 25.74, eye: fix(37, 3.0, 11.6), at: fix(33, 2.0, 0), fov: 38 },
  ...hold(26.24, fix(22.1, 1.85, 7.2), fix(25.0, 1.35, 2.9), 31, { half: 0.1, dof: 0.35 }),
  ...hold(26.68, fix(22.4, 1.9, 7.4), fix(25.1, 1.35, 2.9), 31, { half: 0.04, dof: 0.35 }),
  { P: 27.1, eye: fix(23.2, 2.4, 14), at: fix(24.6, 2.5, 0), fov: 34, dof: 0.1 },
  ...hold(27.72, fix(24.4, 2.7, 27.8), fix(24.4, 4.6, -6), 32, { ppy: 0.47, half: 0.08, dof: 0.04 }),
  // END: up, until the pale wall is all there is.
  { P: 28.4, eye: fix(24.4, 5.2, 24), at: fix(24.4, 6.6, -8), fov: 37, dof: 0.02 },
  { P: 29.6, eye: fix(24.4, 9.2, 13), at: fix(24.4, 10.6, -10), fov: 36, dof: 0 },
];

/* ------------------------------------------------------------------ */

export type CamOut = { eye: THREE.Vector3; at: THREE.Vector3; fov: number; ppx: number; ppy: number; roll: number; dof: number };
export const newCam = (): CamOut => ({ eye: new THREE.Vector3(), at: new THREE.Vector3(), fov: 40, ppx: 0.5, ppy: 0.5, roll: 0, dof: 0 });

function hermite(p0: number, p1: number, m0: number, m1: number, t: number) {
  const t2 = t * t;
  const t3 = t2 * t;
  return (2 * t3 - 3 * t2 + 1) * p0 + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * p1 + (t3 - t2) * m1;
}
/** A shared, weighted harmonic tangent: at a change of direction it settles instead of swinging past. */
function tangent(h0: number, h1: number, d0: number, d1: number) {
  if (d0 * d1 <= 0) return 0;
  const w0 = 2 * h1 + h0;
  const w1 = h1 + 2 * h0;
  return (w0 + w1) / (w0 / d0 + w1 / d1);
}
function shotCurve(p0: number, p1: number, p2: number, p3: number, h0: number, h1: number, h2: number, t: number) {
  const d = (p2 - p1) / h1;
  const m0 = h0 > 0 ? tangent(h0, h1, (p1 - p0) / h0, d) : d;
  const m1 = h2 > 0 ? tangent(h1, h2, d, (p3 - p2) / h2) : d;
  return hermite(p1, p2, m0 * h1, m1 * h1, t);
}

const FALLBACK = { fov: 36, ppx: 0.5, ppy: 0.41, roll: 0, dof: 0.34 };
const cache = [0, 1, 2, 3].map(() => ({ eye: new THREE.Vector3(), at: new THREE.Vector3() }));

/** The camera at film time P. */
export function cameraAt(P: number, out: CamOut) {
  let i = 0;
  while (i < KEYS.length - 2 && P >= KEYS[i + 1].P) i++;
  const n = KEYS.length - 1;
  const idx = [Math.max(0, i - 1), i, Math.min(n, i + 1), Math.min(n, i + 2)];
  idx.forEach((j, q) => {
    cache[q].eye.copy(KEYS[j].eye(P));
    cache[q].at.copy(KEYS[j].at(P));
  });
  const [K0, A, Bk, K3] = idx.map((j) => KEYS[j]);
  const span = Math.max(1e-4, Bk.P - A.P);
  const t = Math.min(1, Math.max(0, (P - A.P) / span));
  const h0 = A.P - K0.P;
  const h2 = K3.P - Bk.P;
  for (const f of ["eye", "at"] as const) for (const ax of ["x", "y", "z"] as const) out[f][ax] = shotCurve(cache[0][f][ax], cache[1][f][ax], cache[2][f][ax], cache[3][f][ax], h0, span, h2, t);
  for (const f of ["fov", "ppx", "ppy", "roll", "dof"] as const) {
    const fb = FALLBACK[f];
    out[f] = shotCurve(K0[f] ?? fb, A[f] ?? fb, Bk[f] ?? fb, K3[f] ?? fb, h0, span, h2, t);
  }
}

const SM_N = 4;
const SM_STEP = 0.0175;
const SIGMA = 0.036;
const _o = newCam();
/** The move averaged over a short window of film time (a Gaussian, about ±0.07 screens). */
export function cameraSmooth(P: number, out: CamOut, end: number) {
  out.eye.set(0, 0, 0);
  out.at.set(0, 0, 0);
  out.fov = out.ppx = out.ppy = out.roll = out.dof = 0;
  let sum = 0;
  for (let i = -SM_N; i <= SM_N; i++) sum += Math.exp(-0.5 * Math.pow((i * SM_STEP) / SIGMA, 2));
  for (let i = -SM_N; i <= SM_N; i++) {
    const w = Math.exp(-0.5 * Math.pow((i * SM_STEP) / SIGMA, 2)) / sum;
    cameraAt(Math.min(end, Math.max(0, P + i * SM_STEP)), _o);
    out.eye.addScaledVector(_o.eye, w);
    out.at.addScaledVector(_o.at, w);
    out.fov += _o.fov * w;
    out.ppx += _o.ppx * w;
    out.ppy += _o.ppy * w;
    out.roll += _o.roll * w;
    out.dof += _o.dof * w;
  }
}

/** On a narrow screen: a wider lens, a step back, the subject in the middle and above the words. */
export function phoneAdjust(c: CamOut, aspect: number) {
  if (aspect >= 1.3) return;
  const k = Math.min(1, (1.3 - aspect) / 0.8);
  c.ppx += (0.5 - c.ppx) * k;
  c.ppy += (0.36 - c.ppy) * k;
  const wide = 2 * Math.atan(Math.tan((c.fov * Math.PI) / 360) * (1 + 0.42 * k)) * (180 / Math.PI);
  c.fov = Math.min(64, wide);
  const d = _d.copy(c.eye).sub(c.at);
  c.eye.addScaledVector(d, 0.24 * k);
  c.eye.z = Math.min(c.eye.z, 30);
}
const _d = new THREE.Vector3();
