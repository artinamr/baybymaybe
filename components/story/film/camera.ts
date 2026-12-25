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
 * The words stand in the lower left; the picture has the rest, so a subject
 * sits right of the middle and above it (ppx 0.56, ppy 0.41). The old half and the new half share their shots: the same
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

/**
 * A composed frame. It is never a stop: over the moments round the rest the
 * lens goes on drifting in, a few per cent, so the picture is always alive
 * and the next move has something to grow out of.
 */
function hold(P: number, eye: Pt, at: Pt, fov: number, o: { ppx?: number; ppy?: number; half?: number; push?: number; dof?: number; roll?: number } = {}): Key[] {
  const { half = 0.07, push = 0.022, ...rest } = o;
  const near = (k: number): Pt => (p) => {
    const a = at(p);
    return eye(p).sub(a).multiplyScalar(k).add(a);
  };
  return [
    { P: P - half, eye: near(1 + push), at, fov, ...rest },
    { P: P + half, eye: near(1 - push), at, fov, ...rest },
  ];
}
/** The hall whole: its machines stand over the words, the wall's clock over them. */
const WIDE = { ppx: 0.5, ppy: 0.45, dof: 0.04 };
/** The new half's middle distance: the line runs above the words. */
const MID = { ppy: 0.365 };

export const KEYS: Key[] = [
  // OPEN: low over a sea of lost jobs, then up, and the hall writes its name; then down to the tiles as they come.
  { P: 0, eye: fix(9.2, 1.0, 25.6), at: fix(9.2, 5.4, -6), fov: 42, ppx: 0.5, ppy: 0.5, dof: 0.05 },
  ...hold(0.32, fix(9.2, 3.0, 28), fix(9.2, 7.5, -6), 40, { ppx: 0.5, ppy: 0.5, dof: 0.05 }),
  { P: 0.62, eye: fix(3.2, 2.5, 18.5), at: fix(1.6, 3.2, -2), fov: 38, dof: 0.16 },
  { P: 1.03, eye: sam(1.0, 0.75, 8.2, 0.6), at: sam(0.5, 0.7, 0, 0.6), fov: 35, dof: 0.45 },
  { P: 1.37, eye: sam(-0.35, 0.45, 4.7, 0.9), at: sam(0.2, 0.25, 0), fov: 31, dof: 0.7 },
  ...hold(1.7, sam(-0.95, 0.3, 3.15), sam(0.1, 0.02, 0), 28, { dof: 0.85 }),
  // THE WEBSITE: the queue, and the phone as tall as a house at the end of it.
  { P: 2.5, eye: fix(-2.6, 1.75, 6.9), at: fix(3.6, 2.1, -0.2), fov: 35, dof: 0.35 },
  ...hold(2.9, fix(-2.6, 1.9, 9.9), fix(5.2, 2.5, -0.3), 38, { ppy: 0.37, dof: 0.22 }),
  ...hold(3.5, fix(-7.8, 2.5, 11.2), fix(1.2, 2.7, -2.4), 41, { ppy: 0.38, dof: 0.12 }),
  { P: 3.9, eye: fix(-1.4, 1.9, 8.4), at: fix(4.6, 2.3, -0.4), fov: 40, dof: 0.24 },
  ...hold(4.28, fix(3.0, 1.5, 5.8), fix(6.1, 1.95, -0.1), 40, { half: 0.03, dof: 0.38 }),
  // Out the other side, and up the climb with it.
  { P: 4.58, eye: fix(7.8, 1.4, 6.3), at: fix(8.4, 2.0, 0), fov: 39 },
  ...hold(4.78, fix(11.0, 1.55, 6.9), fix(10.6, 2.5, 0), 38, { half: 0.03 }),
  { P: 5.06, eye: fix(13.8, 3.9, 6.6), at: fix(14.4, 2.95, 0), fov: 38 },
  // (It tips over in the middle of the frame, and the lens goes down with it.)
  { P: 5.26, eye: fix(15.0, 5.0, 6.0), at: fix(15.9, 2.45, 0.02), fov: 39 },
  // THE INBOX: over the edge and down on to the tray; then low, as the night piles up on it.
  ...hold(5.44, fix(15.7, 5.2, 4.5), fix(17.0, 1.1, 0.05), 38, { dof: 0.42 }),
  { P: 5.77, eye: fix(14.2, 3.0, 7.0), at: fix(17.3, 2.1, 0), fov: 39, dof: 0.24 },
  ...hold(5.98, fix(12.9, 1.45, 8.8), fix(17.5, 3.2, 0), 40, { dof: 0.12 }),
  ...hold(6.5, fix(13.4, 1.25, 8.0), fix(17.3, 4.9, 0), 46, { dof: 0.1 }),
  ...hold(7.08, fix(13.1, 1.8, 8.0), fix(17.4, 2.7, 0), 38, { dof: 0.18 }),
  // Out of the bottom of it, seen through the wheel that turns all this.
  { P: 7.34, eye: fix(15.8, 1.7, 8.2), at: fix(18.9, 2.0, 0), fov: 36 },
  ...hold(7.58, fix(18.6, 1.6, 8.3), fix(20.4, 1.65, 0), 34, { half: 0.03, dof: 0.35 }),
  { P: 7.92, eye: fix(23.2, 1.9, 7.8), at: fix(25.4, 1.9, 0), fov: 37 },
  // THE ADMIN: the same frame three times.
  ...[0, 1, 2].flatMap((i) => hold([8.34, 8.98, 9.58][i], fix(X.beds[i] - 2.3, 2.2, 5.5), fix(X.beds[i] + 0.1, 2.0, 0), 38, { half: 0.09, ppy: 0.385, dof: 0.32 })),
  ...hold(10.14, fix(35.9, 2.35, 3.5), fix(37.05, 1.42, 0.05), 32, { half: 0.05, dof: 0.6 }),
  // THE FOLLOW-UP: along the last belt, up to where it stops in the air.
  { P: 10.6, eye: fix(39.0, 1.9, 6.2), at: fix(39.2, 1.8, 0), fov: 36 },
  ...hold(11.0, fix(42.8, 1.35, 7.6), fix(41.4, 2.15, 0), 38, { dof: 0.25 }),
  ...hold(11.68, fix(46.2, 1.2, 6.1), fix(43.3, 2.35, 0), 38, { dof: 0.33 }),
  { P: 12.02, eye: fix(46.6, 1.7, 5.3), at: fix(44.4, 1.75, 0.3), fov: 36, dof: 0.45 },
  ...hold(12.54, fix(46.2, 2.45, 4.2), fix(44.95, 1.12, 0.7), 32, { dof: 0.65 }),
  // YOU: back along the whole line to the one who turns it.
  { P: 13.0, eye: fix(39.0, 2.9, 12.4), at: fix(34.8, 2.3, 0.4), fov: 38, dof: 0.2 },
  ...hold(13.42, fix(28.0, 1.5, 9.1), fix(23.1, 2.45, 2.7), 35, { half: 0.08, dof: 0.28 }),
  { P: 14.02, eye: fix(26.2, 1.6, 16.5), at: fix(24.2, 4.2, -0.6), fov: 37, ppx: 0.53, ppy: 0.43, dof: 0.12 },
  ...hold(14.42, fix(24.4, 2.0, 27), fix(24.4, 5.9, -6), 38, { ...WIDE, half: 0.08 }),
  // THE TURN: the hands; the silence; every lost tile in the air; then the wave.
  { P: 14.74, eye: fix(23.8, 1.6, 13.4), at: fix(24.2, 2.5, 2.0), fov: 35, dof: 0.22 },
  ...hold(15.1, fix(22.9, 1.5, 7.2), fix(24.0, 1.75, 2.8), 32, { half: 0.04, dof: 0.4 }),
  { P: 15.66, eye: fix(23.6, 3.6, 11.6), at: fix(24.3, 1.9, 2.2), fov: 35, dof: 0.2 },
  ...hold(16.2, fix(24.4, 8.8, 19.6), fix(24.4, 1.9, 1.0), 39, { ppx: 0.5, ppy: 0.5, half: 0.06, dof: 0.12 }),
  { P: 16.78, eye: fix(24.2, 8.8, 25.0), at: fix(24.0, 3.2, -2), fov: 41, ppx: 0.5, ppy: 0.48, dof: 0.04 },
  ...hold(17.04, fix(24.0, 7.8, 28), fix(23.9, 4.4, -4), 41, { ppx: 0.5, ppy: 0.47, half: 0.06, dof: 0.04 }),
  ...hold(17.7, fix(24.4, 2.0, 27), fix(24.4, 5.9, -6), 38, { ...WIDE, half: 0.06 }),
  // THE NEW WEBSITE: the same frame as before; this time the way is open.
  { P: 17.99, eye: fix(9.6, 2.3, 17.5), at: fix(11.0, 3.6, -1.5), fov: 38, ppy: 0.41 },
  ...hold(18.46, fix(-2.6, 1.9, 9.9), fix(5.2, 2.5, -0.3), 38, { ppy: 0.37, dof: 0.18 }),
  { P: 18.8, eye: fix(2.4, 1.7, 8.2), at: fix(6.8, 2.2, -0.1), fov: 38, ppy: 0.37 },
  { P: 19.1, eye: fix(7.4, 1.55, 7.0), at: fix(8.6, 2.05, 0), fov: 37, ppy: 0.37 },
  ...hold(19.42, fix(11.2, 1.5, 6.9), fix(10.8, 1.95, 0.1), 35, MID),
  // THE ANSWER.
  { P: 20.0, eye: fix(13.0, 1.6, 8.9), at: fix(14.4, 2.5, -0.3), fov: 36, ...MID },
  ...hold(20.5, fix(14.6, 1.6, 10), fix(16.9, 2.8, -0.8), 36, { ...MID, half: 0.2, dof: 0.3 }),
  ...hold(21.36, fix(15.4, 1.6, 10.3), fix(17.7, 2.8, -0.6), 37, { ...MID, half: 0.12, dof: 0.22 }),
  // THE PLATFORM: one travel past three sheets that fill themselves in.
  { P: 21.76, eye: fix(21.6, 1.8, 10.3), at: fix(23.9, 2.6, -0.6), fov: 37, ...MID },
  ...hold(22.14, fix(26.9, 1.75, 8.5), fix(29.2, 2.55, -0.8), 36, { ...MID, half: 0.05, dof: 0.3 }),
  ...hold(22.68, fix(30.9, 1.75, 8.5), fix(33.2, 2.55, -0.8), 36, { ...MID, half: 0.1, dof: 0.3 }),
  ...hold(23.4, fix(34.9, 1.75, 8.5), fix(37.2, 2.55, -0.8), 36, { ...MID, half: 0.1, dof: 0.3 }),
  // THE WAY BACK: the bend.
  ...hold(24.34, fix(42.7, 1.75, 9.6), fix(41.0, 2.8, -0.8), 36, { ...MID, half: 0.16, dof: 0.3 }),
  ...hold(25.36, fix(43.3, 1.8, 9.8), fix(41.2, 2.8, -0.8), 37, { ...MID, half: 0.12, dof: 0.3 }),
  // YOU: six o'clock.
  { P: 25.72, eye: fix(34.6, 2.6, 14.6), at: fix(32.6, 2.6, 0.2), fov: 38, ppy: 0.385, dof: 0.2 },
  ...hold(26.32, fix(22.6, 1.55, 8.7), fix(25.4, 1.65, 2.9), 33, { ppy: 0.385, dof: 0.28 }),
  { P: 26.72, eye: fix(22.7, 1.6, 8.9), at: fix(25.3, 1.75, 2.8), fov: 33, ppy: 0.385, dof: 0.24 },
  { P: 27.26, eye: fix(23.6, 1.9, 15.5), at: fix(24.4, 3.7, -0.4), fov: 36, ppx: 0.53, ppy: 0.42, dof: 0.1 },
  ...hold(27.72, fix(24.4, 2.0, 27), fix(24.4, 5.9, -6), 38, { ...WIDE, half: 0.08 }),
  // END: up, until the pale wall is all there is.
  { P: 28.4, eye: fix(24.4, 5.4, 23), at: fix(24.4, 9.4, -8), fov: 39, ppx: 0.5, dof: 0.02 },
  { P: 29.6, eye: fix(24.4, 14, 10), at: fix(24.4, 17, -10), fov: 38, ppx: 0.5, dof: 0 },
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

const FALLBACK = { fov: 36, ppx: 0.56, ppy: 0.41, roll: 0, dof: 0.34 };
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

const SM_N = 7;
const SM_STEP = 0.0175;
const SIGMA = 0.058;
const _o = newCam();
/** The move averaged over a short window of film time (a Gaussian, about ±0.12 screens). */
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
