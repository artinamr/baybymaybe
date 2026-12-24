import * as THREE from "three";
import type { Layout } from "./layout";
import { DEG, range } from "./ease";
import { STONE } from "./geo/types";
import { COL_HOME, COL_K } from "./formations";

/**
 * ONE THING INSIDE: the film from the closed tower to the whole stone again
 * (AI automation, and Why Nerodyn), as numbers. docs/FILM-34.md.
 *
 * The black stone draws in on itself and leaves clear cut glass behind, itself
 * small and alive at its heart; the lens goes in through the front facet to
 * it; and comes out again as it grows back until it fills the glass.
 *
 * The scene is written the way it was designed: the stone turns in front of a
 * lens that stands on its own axis. `crystalRow` turns that into the film's
 * camera channels (lib/choreo.ts), round the colossus where it stands, so the
 * traced glass, the real stone, the page's words and the hand all share one
 * camera.
 */

/** The film time the traced glass is on, and how it takes the stone over and gives it back. */
export const GLASS = [5.02, 5.1, 9.04, 9.14] as const;
/** The camera is this scene's between these. */
export const PATH = [5.04, 9.12] as const;

/** The hold: the frame the word is set for, and how far behind the stone's axis it stands (stone units). */
export const WORD_S = 5.6;
export const WORD_BEYOND = 2;
/** The stone's turn in the world from here on (deg). */
export const COL_YAW = 412;
/** The stone leans toward the lens by this much (deg). */
const TILT = 7;

/** A C1 curve through rows [x, ...values] with monotone tangents: never past a key, never stopped between two that go the same way. */
export function curve(K: readonly (readonly number[])[]): (x: number, out: number[]) => number[] {
  const n = K.length;
  const dim = K[0].length - 1;
  const xs = K.map((k) => k[0]);
  const m = K.map(() => new Array<number>(dim).fill(0));
  for (let d = 0; d < dim; d++)
    for (let i = 1; i < n - 1; i++) {
      const h0 = xs[i] - xs[i - 1];
      const h1 = xs[i + 1] - xs[i];
      const d0 = (K[i][d + 1] - K[i - 1][d + 1]) / h0;
      const d1 = (K[i + 1][d + 1] - K[i][d + 1]) / h1;
      if (d0 * d1 <= 0) continue;
      const a = 2 * h1 + h0;
      const b = h1 + 2 * h0;
      m[i][d] = (a + b) / (a / d0 + b / d1);
    }
  return (x, out) => {
    if (x <= xs[0] || x >= xs[n - 1]) {
      const k = K[x <= xs[0] ? 0 : n - 1];
      for (let d = 0; d < dim; d++) out[d] = k[d + 1];
      return out;
    }
    let i = 0;
    while (x > xs[i + 1]) i++;
    const h = xs[i + 1] - xs[i];
    const t = (x - xs[i]) / h;
    const t2 = t * t;
    const t3 = t2 * t;
    for (let d = 0; d < dim; d++)
      out[d] =
        (2 * t3 - 3 * t2 + 1) * K[i][d + 1] +
        (t3 - 2 * t2 + t) * h * m[i][d] +
        (-2 * t3 + 3 * t2) * K[i + 1][d + 1] +
        (t3 - t2) * h * m[i + 1][d];
    return out;
  };
}

/* Film time → the scene's own progress p (0 the whole black stone · 0.42 the
   hold · 0.55 through the facet · 0.6 to 0.69 the first claim · 0.77 to 0.86
   the second · 1 whole again). */
const P_OF_S = curve([
  [5.02, 0.0],
  [5.14, 0.09],
  [5.44, 0.3],
  [5.94, 0.42],
  [6.02, 0.43],
  [6.4, 0.5],
  [6.86, 0.58],
  [7.1, 0.605],
  [7.76, 0.688],
  [7.98, 0.77],
  [8.36, 0.86],
  [8.72, 0.92],
  [9.04, 0.985],
  [9.2, 1.0],
]);
const _p = [0];
export const crystalP = (S: number) => P_OF_S(S, _p)[0];

/* The lens. p · x · y · k (it stands at z = 0.3 + e^k: going in is one steady
   push, not a lunge at the end) · pitch · roll · fov · shift x · shift y (how
   far the axis stands off the middle of the frame, in half frames) · the
   stone's turn. */
type Row = readonly number[];
const DESK: Row[] = [
  [0.0, 0, -0.46, 2.12, 0, 0, 24, 0.56, -0.05, 56],
  [0.2, 0, -0.46, 2.03, 0, 0, 24, 0.56, -0.05, 82],
  [0.42, 0, -0.46, 1.98, 0, 0, 24, 0.56, -0.05, 104],
  [0.5, 0, -0.36, -0.2, 0, 0, 40, 0.22, 0.0, 132],
  [0.58, 0, -0.19, -3.0, 3, 0, 62, 0.0, 0.0, 156],
  [0.69, 0, -0.17, -3.6, 6, -2, 62, 0.0, 0.0, 162],
  [0.77, 0, -0.38, -3.6, 18, -20, 62, 0.0, 0.0, 168],
  [0.86, 0, -0.4, -3.6, 21, -25, 62, 0.0, 0.0, 172],
  [0.885, 0, -0.42, -1.9, 15, -19, 57, 0.05, 0.0, 177],
  [0.912, 0, -0.43, -0.55, 8, -11, 47, 0.2, -0.01, 184],
  [0.94, 0, -0.45, 0.75, 3, -4, 34, 0.38, -0.03, 191],
  [0.98, 0, -0.46, 1.95, 0, 0, 24, 0.5, -0.05, 198],
  [1.0, 0, -0.46, 2.0, 0, 0, 24, 0.5, -0.05, 199],
];
/** The stone above, the words on clear paper under it: a tablet held upright, and a phone. */
const above = (k: number, sx: number, sy: number, endK: number, endY: number): Row[] =>
  DESK.map((r) => {
    if (r[0] <= 0.42) return [r[0], r[1], r[2], r[3] - 2.12 + k, r[4], r[5], r[6], sx, sy, r[9]];
    if (r[0] >= 0.98) return [r[0], r[1], r[2], r[3] - 2.0 + endK, r[4], r[5], r[6], 0, endY, r[9]];
    return r;
  });
const CAMS = { desktop: curve(DESK), tablet: curve(above(2.62, 0.3, 0.36, 2.4, 0.24)), phone: curve(above(2.78, 0.3, 0.44, 2.62, 0.4)) };
const camFor = (L: Layout) => (L.vw / L.vh < 0.62 ? CAMS.phone : L.vw / L.vh < 1.1 ? CAMS.tablet : CAMS.desktop);

const _c = new Array<number>(9).fill(0);
const _v = new THREE.Vector3();
const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);

/**
 * The camera at S as the film's channels (lib/choreo.ts): pivot xyz, az, el
 * (deg), log visible height, fov, pp x/y, roll (deg). The pivot is where the
 * optical axis passes the stone's own.
 */
export function crystalRow(S: number, L: Layout, out: number[]): number[] {
  const p = crystalP(S);
  const [x, y, k, pitch, roll, fov0, sx, sy, yaw] = camFor(L)(p, _c);
  const z = 0.3 + Math.exp(k);
  // Inside, a wide window sees no wider: the words keep their wall.
  const near = range(p, 0.46, 0.56) * (1 - range(p, 0.88, 0.94));
  const narrow = 1 - (1 - Math.min(1, 1.6 / (L.vw / L.vh))) * near;
  const tan = Math.tan((fov0 * DEG) / 2) * narrow;
  const az = COL_YAW - yaw;
  const el = TILT - pitch;
  const d = Math.max(0.35, z);
  // The lens in the stone's own units, turned into the world…
  _v.set(x, y, z).applyAxisAngle(X, -TILT * DEG).applyAxisAngle(Y, az * DEG).multiplyScalar(COL_K).add(COL_HOME);
  // …and the point on its axis abreast of the stone's.
  const ca = Math.cos(el * DEG);
  out[0] = _v.x - d * COL_K * Math.sin(az * DEG) * ca;
  out[1] = _v.y - d * COL_K * Math.sin(el * DEG);
  out[2] = _v.z - d * COL_K * Math.cos(az * DEG) * ca;
  // (The film has gone two whole turns the other way by now.)
  out[3] = az - 720;
  out[4] = el;
  out[5] = Math.log(2 * d * COL_K * tan);
  out[6] = (2 * Math.atan(tan)) / DEG;
  out[7] = 0.5 + sx / 2;
  out[8] = 0.5 - sy / 2;
  out[9] = roll;
  return out;
}

/* ------------------------------------------------------------------------ */
/* The glass, this frame                                                     */
/* ------------------------------------------------------------------------ */

const ss = (a: number, b: number, x: number) => {
  const t = range(x, a, b);
  return t * t * (3 - 2 * t);
};
const so = (a: number, b: number, x: number) => {
  const t = range(x, a, b);
  return t * t * t * (t * (t * 6 - 15) + 10);
};

/** What the traced glass is told each frame (components/stage/crystalPass.ts reads it). */
export const crystal = {
  /** 0..1 how much of the stone on screen is the traced one. */
  on: 0,
  p: 0,
  /** The black stone within: centre (the stone's own space) and size; its own turn (rad). */
  inner: new THREE.Vector4(0, 0, 0, 1),
  turn: 0,
  /** Its mirror, the head of the light on its edge, how strong, and whether it is there. */
  innerK: new THREE.Vector4(1, 0, 0, 1),
  /** How much of the word behind is still in its place (it rises out as the lens goes in). */
  wordUp: 0,
  sheen: 1,
  bow: 0.2,
  disp: 0.011,
  day: 0,
  /** 0..1 the lens is on the move: fewer rays will do. */
  fast: 0,
  /** 0..1 the hand may turn the stone (not from inside it). */
  free: 0,
  near: 0,
  /** Which word stands behind it (lib/wordPlane.ts). */
  word: "ai" as "ai" | "yours",
  /** LET'S TALK: 0..1 the stone has cleared for the visitor's own name (sprung by the Director). */
  clear: 0,
  /** A light that runs down its edges: the head (stone height), and how strong (a letter was typed). */
  pulse: new THREE.Vector2(0, 0),
  /** How much of it the floor gives back. */
  floor: 0,
};

/** The black stone's size in the hold. */
const HELD = 0.2;

export function crystalState(S: number, time: number): void {
  const c = crystal;
  c.on = range(S, GLASS[0], GLASS[1]) * (1 - range(S, GLASS[2], GLASS[3]));
  c.word = "ai";
  c.floor = 0;
  if (S > GLASS[3] + 0.3) return yoursState(time);
  if (c.on <= 0) return;
  const p = crystalP(S);
  c.p = p;
  c.near = ss(0.52, 0.6, p) * (1 - ss(0.86, 0.92, p));
  c.free = 1 - ss(0.42, 0.52, p) + ss(0.95, 1, p);
  // It draws in, and grows back: its size changes evenly to the eye.
  const a = so(0.09, 0.3, p);
  const z = so(0.89, 0.985, p);
  const k = Math.exp(Math.log(HELD) * a * (1 - z));
  const loose = ss(0.75, 0.35, k);
  c.inner.set(0, (-0.32 * (1 - k)) / (1 - HELD), 0, Math.min(0.9985, k));
  c.turn = loose * (time * 0.22 + p * 9);
  c.innerK.set(ss(0.9985, 0.93, k), 1.2 - (((time % 6) + 6) % 6) * (5 / 6), 0.9 * loose, 1);
  c.wordUp = so(0.525, 0.565, p);
  c.sheen = 1.7 - 0.8 * ss(0.1, 0.26, p) * (1 - ss(0.9, 0.98, p));
  c.bow = 0.2 + 0.25 * c.near;
  c.disp = 0.0115 - 0.007 * ss(0.45, 0.51, p) - 0.0032 * ss(0.49, 0.515, p) * (1 - ss(0.555, 0.58, p));
  c.day = c.near;
  c.fast = ss(0.44, 0.475, p) * (1 - ss(0.555, 0.585, p)) + ss(0.87, 0.9, p) * (1 - ss(0.94, 0.965, p));
}

/**
 * LET'S TALK. The same thing happens once more, for the visitor: as their name
 * is typed the black draws in and the stone is clear, their name standing
 * behind it; with nothing typed it is the black stone again.
 */
function yoursState(time: number): void {
  const c = crystal;
  const k = c.clear;
  c.on = range(k, 0.004, 0.12);
  if (c.on <= 0) return;
  c.word = "yours";
  c.p = 0.4;
  c.near = 0;
  c.free = 1;
  const size = Math.exp(Math.log(HELD) * so(0.08, 1, k));
  const loose = ss(0.75, 0.35, size);
  c.inner.set(0, (-0.32 * (1 - size)) / (1 - HELD), 0, Math.min(0.9985, size));
  c.turn = loose * (time * 0.22);
  c.innerK.set(ss(0.9985, 0.93, size), 1.2 - (((time % 6) + 6) % 6) * (5 / 6), 0.9 * loose, 1);
  c.wordUp = 0;
  c.sheen = 1.7 - 0.8 * ss(0.1, 0.6, k);
  c.bow = 0.2;
  c.disp = 0.0115;
  c.day = 0;
  c.fast = 0;
  c.floor = 1;
}

/** The six corners of the stone (its own space), for its outline on the page. */
export const CORNERS: readonly THREE.Vector3[] = [
  new THREE.Vector3(...STONE.apex),
  new THREE.Vector3(Math.SQRT1_2, 0.006, 0),
  new THREE.Vector3(0, 0.006, Math.SQRT1_2),
  new THREE.Vector3(-Math.SQRT1_2, 0.006, 0),
  new THREE.Vector3(0, 0.006, -Math.SQRT1_2),
  new THREE.Vector3(...STONE.culet),
];
