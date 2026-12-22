import * as THREE from "three";
import type { Layout } from "./layout";
import type { Formation, SceneState } from "./sceneState";
import { ui } from "./stores";
import { DEG, easeInOutSine, lerp, range } from "./ease";
import { SLICE_COUNT, STONE } from "./geo/types";
import { devNum } from "./dev";
import { COL_C, COL_HOME, COL_K, FLAT_Y, LIFT_Y, SINK, TOWER_C, TOWER_HI, TOWER_LO, TOWER_TOP, sl, stackFoot, towerY } from "./formations";

/**
 * THE FILM — every scroll-driven value of the home page's 3D, as a pure
 * function of S (film time). Time-based life (the core, the cursor, glints,
 * springs) lives in the Director. The story and the reasons: docs/FILM-33.md.
 *
 *   HERO          the stone on its mirror.
 *   STATEMENT     look up; the pass; the stone crosses the sentence; a
 *                 hairline of light, and it SHATTERS, the lens diving in.
 *   WHAT WE BUILD websites: THE LOCK. The wreckage hangs in the room; the lens
 *                 comes round to the one place to stand, and it is a perfect
 *                 stone. platforms: a line of light climbs it, cutting it into
 *                 24 exact plates, and plate by plate from the floor up they
 *                 grow into a twisted tower.
 *                 AI automation: the lens looks straight down the well; the
 *                 light sinks through it, every plate it passes turning a
 *                 notch, like a lock.
 *   THE FALL      the lens falls after the light; the plates close round it;
 *                 the last white square goes out.
 *   WHY NERODYN   the vault: the closed stone from within, frame inside frame
 *                 down to one square of daylight; it turns with each claim,
 *                 opens at its heart, and lets the lens out. Closed again, a
 *                 line of light heals its joints: the whole stone, colossal.
 *   LET'S TALK    down to the floor's own level: the stone and its reflection.
 */

type Key = {
  S: number;
  pivot: [number, number, number];
  az: number; // deg
  el: number; // deg
  dist: number;
  fov: number;
  pp: [number, number];
  /** Bank (deg): the camera leans into its turns. */
  roll?: number;
};

/** Per-fragment plan the Director executes. */
export const plan = {
  /** The shards: a blend between two forms, with its stagger (0 none · 1 from the crack origin · 6 the crack closes last). */
  a: "F0" as Formation,
  b: "F0" as Formation,
  mix: 0,
  stagger: 0,
  /** Bézier arc strength. */
  arc: 0.35,
  gap: 0,
  lift: 0,
  /** Where the stone stands and how big it is. */
  home: new THREE.Vector3(),
  K: 1,
  /** F1: how far into the burst's slow-motion drift (0..1). */
  burstT: 0,
  /** Stone rotation (radians). */
  yaw: 20 * DEG,
  /** Transitions SPIRAL: swept round the vertical axis through `swirlC` by swirl·sin(π·progress). */
  swirl: 0,
  swirlC: new THREE.Vector3(),
  /**
   * THE CUT: a level plane climbing the stone (its own object y). Below it the
   * stone is plates, above it still the shards. −10 all shards · 10 all plates.
   * `heal`: it climbs again at the end, and leaves the stone whole below it.
   */
  cut: -10,
  heal: false,
  /** Which form the plates are in (for the hand and the light): 0 none · 1 stack · 2 tower · 3 the well from above · 4 closing. */
  form: 0,
  /** The core, once it is free of the shards: its height (world) and size. */
  free: false,
  coreY: 0,
  coreK: 0.34,
  /** 0..1 the light has worked down the whole well. */
  ai: 0,
  /** How far below its own place the film is standing (world y; the fall), as the camera carries it. */
  sink: 0,
  /** THE LOCK: the place to stand (world), the same in the stone's own space, and 0..1 how close the film is to standing there. */
  lockC: new THREE.Vector3(),
  lockEye: new THREE.Vector3(),
  lock: 0,
  /** True on the frame the place to stand was (re)computed. */
  lockNew: false,
};

/** Film time of "let's talk" (where its scene's type arrives). */
export const M0 = 10.3;
/* The film's beats, in S. */
const SHATTER = [2.25, 2.8];
/** The shards drift to their places on the rays; the lens stands on the spot from LOCK[0] to LOCK[1]. */
const HOMING = [2.8, 3.24];
const LOCK = [3.42, 3.92];
/** The line of light climbs the stone, cutting it. */
const CUT = [3.72, 3.9];
/** The tower: laid plate by plate from the floor up. */
const BUILD = [3.9, 4.62];
/** The light sinks down the well. */
const AI = [5.06, 5.92];
/** The plates close round the falling lens. */
const FALL = [5.98, 6.8];
/** The vault: from here it stands in its own place (it is filmed SINK lower while the lens falls into it). */
const VAULT = 7.3;
/** The frame is glass from edge to edge between these (the page's words and bar turn to paper). */
const INSIDE = [6.3, 8.44];
/** The vault's star: turned for the second claim, home again for the third. */
const STAR = [7.7, 8.0, 8.28, 8.5];
/** It opens at its heart, and closes behind the lens. */
const SLIT = [8.42, 8.72, 8.94, 9.08];
/** The line of light that heals its joints. */
const HEAL = [9.05, 9.21];

/** The disciplines' and the WHY claims' windows in S: in lib/beats.ts (three-free, for the page's chapters). */

export const smoother = (t: number) => t * t * t * (t * (t * 6 - 15) + 10);

/** Look-dev overrides. */
const DEV_RIM = devNum("rim");
const DEV_CRISP = devNum("crisp");
const DEV_CONCH = devNum("conch");
const DEV_CORE = devNum("corelight");

/** A soft bump: 0 → 1 over [a, b], 1 → 0 over [b, c]. */
function bump(S: number, a: number, b: number, c: number): number {
  return smoother(range(S, a, b)) * (1 - smoother(range(S, b, c)));
}

function heightOf(k: { dist: number; fov: number }) {
  return 2 * k.dist * Math.tan((k.fov * DEG) / 2);
}

/** The plate being laid at S (continuous): it starts slowly, runs, and lands. */
function riseAt(S: number): number {
  return lerp(-1.2, SLICE_COUNT + 2.6, easeInOutSine(range(S, BUILD[0], BUILD[1])));
}
/** Where the stack's origin stands while the tower grows under it (world y). */
function stackY(S: number): number {
  const rest = LIFT_Y * smoother(range(S, 2.2, 2.9));
  if (S < BUILD[0]) return rest;
  const rise = riseAt(S);
  const over = towerY(Math.min(TOWER_HI, Math.max(TOWER_LO - 1, rise - 1))) + 0.95 - stackFoot(rise);
  // (A smooth max: it lifts off without a kink.)
  const w = 1.4;
  const h = Math.max(w - Math.abs(over - rest), 0) / w;
  return Math.max(over, rest) + h * h * w * 0.25;
}
/** The light in the well at S (world y): from over the last plate down to the foot. */
function lightAt(S: number): number {
  return lerp(TOWER_TOP + 1.5, towerY(TOWER_LO) + 0.2, easeInOutSine(range(S, AI[0], AI[1])));
}

/** A tablet held upright (home.css has the same test). */
const upright = (L: Layout) => L.mode !== "mobile" && L.vw < 1100 && L.vh >= L.vw * 1.2;

function keys(L: Layout): Key[] {
  const mob = L.mode === "mobile";
  const heroD = L.hero.dist;
  const heroPP = L.hero.pp;
  // Mobile: the 3D lives in a top band (pp y 0.30), framed 0.55× as tall.
  // A tablet held upright: the glass above, smaller, the words under it (home.css).
  const pt = upright(L);
  const pp = (x: number, y: number): [number, number] => (mob ? [0.5, 0.3] : pt ? [x, 0.38] : [x, y]);
  const D = (d: number) => (mob ? d / 0.55 : pt ? d / 0.74 : d);
  const T = (d: number) => (pt ? d / 0.74 : d);
  const cY = STONE.centerY;
  const lY = cY + LIFT_Y;
  const CC: [number, number, number] = [COL_C.x, COL_C.y, COL_C.z];
  const floorD = (d: number) => (mob ? d / 0.42 : d);
  return [
    { S: 0, pivot: [0, cY, 0], az: 0, el: 4, dist: heroD, fov: 30, pp: heroPP },
    // LOOK UP: the camera sinks and looks up at the stone…
    // (It sets off from where the hero stands it: in the A, on a wide screen.)
    { S: 0.3, pivot: [0, -0.3, 0], az: -22, el: -6, dist: heroD * 0.86, fov: 34, pp: mob ? [0.5, 0.36] : [Math.max(0.6, 0.6 * heroPP[0] + 0.21), 0.5] },
    // …THE PASS: close, the stone filling the frame, the veins waking…
    { S: 0.64, pivot: [0, -0.1, 0], az: -62, el: 1, dist: heroD * 0.56, fov: 40, pp: [0.52, 0.5] },
    // …and settles in front of the statement (the letters bend where it stands).
    { S: 1.2, pivot: [0, cY, 0], az: -100, el: 5, dist: D(8.3), fov: 30, pp: pp(0.4, 0.5) },
    { S: 1.9, pivot: [0, cY, 0], az: -122, el: 8, dist: D(7.6), fov: 30, pp: pp(0.42, 0.5) },
    // The hairline of light: the stone comes to the centre for the shatter.
    { S: 2.25, pivot: [0, cY + 0.1, 0], az: -132, el: 7, dist: D(8.8), fov: 30, pp: [0.5, 0.5] },
    // THE SHATTER — the camera DIVES INTO the burst: pieces slide past the
    // lens (the lens softens them), the core sharp at the centre, the camera
    // turning round it — then draws back as the shards come home.
    { S: 2.45, pivot: [0, lY, 0], az: -150, el: 5, dist: D(5.4), fov: 38, pp: [0.5, 0.5], roll: -2 },
    { S: 2.7, pivot: [0, lY, 0], az: -182, el: 3, dist: D(4.6), fov: 42, pp: [0.5, 0.5], roll: -3 },
    { S: 3.0, pivot: [0, lY, 0], az: -232, el: 7, dist: D(7.6), fov: 34, pp: pp(0.6, 0.5), roll: -2 },
    { S: 3.24, pivot: [0, lY, 0], az: -276, el: 7, dist: D(7.9), fov: 31, pp: pp(0.7, 0.5), roll: -1 },
    // WEBSITES. THE LOCK: the one place to stand (a hold: only the lens
    // tightens, which leaves the picture whole).
    { S: LOCK[0], pivot: [0, lY, 0], az: -300, el: 5, dist: D(7.4), fov: 30, pp: pp(0.74, 0.5) },
    { S: 3.72, pivot: [0, lY, 0], az: -300, el: 5, dist: D(7.4), fov: 28.6, pp: pp(0.74, 0.5) },
    { S: LOCK[1], pivot: [0, lY, 0], az: -300, el: 5, dist: D(7.4), fov: 30, pp: pp(0.7, 0.5) },
    // PLATFORMS: down to the floor, looking up as plate after plate drops
    // home and the tower climbs over the lens…
    { S: 4.1, pivot: [0, mob ? TOWER_C.y - 1.5 : 0.2, 0], az: -306, el: mob ? -4 : -9, dist: mob ? 34 : T(8.6), fov: mob ? 36 : 50, pp: pp(0.34, 0.5), roll: 1.5 },
    { S: 4.36, pivot: [0, mob ? TOWER_C.y - 0.5 : 1.7, 0], az: -318, el: mob ? -5 : -20, dist: mob ? 38 : T(8.4), fov: mob ? 36 : 57, pp: pp(0.33, 0.5), roll: 1.5 },
    { S: 4.7, pivot: [0, mob ? TOWER_C.y : 2.9, 0], az: -332, el: mob ? -5 : -28, dist: mob ? 40 : T(8.6), fov: mob ? 36 : 60, pp: pp(0.33, 0.5) },
    // …then up past every plate and over the top.
    { S: 4.92, pivot: [0, 8.2, 0], az: -352, el: 22, dist: mob ? 26 : T(10.5), fov: mob ? 38 : 50, pp: pp(0.42, 0.5), roll: -2 },
    // AI AUTOMATION: straight down the well: frame inside frame, turning into
    // the depth, the light sinking through them.
    { S: 5.12, pivot: [0, TOWER_TOP - 3, 0], az: -372, el: 80, dist: mob ? 17 : T(9.2), fov: mob ? 40 : 46, pp: pp(0.66, 0.53) },
    { S: 5.45, pivot: [0, TOWER_TOP - 3, 0], az: -386, el: 86, dist: mob ? 16 : T(8.6), fov: mob ? 40 : 46, pp: pp(0.675, 0.53) },
    { S: 5.84, pivot: [0, TOWER_TOP - 3, 0], az: -398, el: 86, dist: mob ? 15.5 : T(8.3), fov: mob ? 40 : 46, pp: pp(0.675, 0.53) },
    { S: 5.97, pivot: [0, TOWER_TOP - 3, 0], az: -402, el: 86, dist: mob ? 15 : T(8.2), fov: mob ? 40 : 46, pp: pp(0.675, 0.53) },
    // THE FALL: over the edge and down, after the light. (From here the
    // pivot is the colossus's own centre, carried `plan.sink` below its place.)
    { S: 6.22, pivot: [0, CC[1] + 4.4, 0], az: -412, el: 86, dist: mob ? 9 : 6.4, fov: 54, pp: mob ? [0.5, 0.42] : pt ? [0.6, 0.38] : [0.62, 0.5], roll: 2 },
    { S: 6.56, pivot: CC, az: -430, el: 85, dist: 5.6, fov: 66, pp: mob ? [0.5, 0.42] : pt ? [0.6, 0.38] : [0.62, 0.5], roll: 3 },
    // THE VAULT, looking down it: frame inside frame, the light hanging in
    // the middle, one square of daylight at the bottom.
    { S: 6.9, pivot: CC, az: -446, el: 82, dist: 4.4, fov: 66, pp: mob ? [0.5, 0.36] : pt ? [0.6, 0.38] : [0.66, 0.5], roll: 2 },
    { S: 7.3, pivot: CC, az: -458, el: 79, dist: 4.0, fov: 64, pp: mob ? [0.5, 0.33] : pt ? [0.6, 0.38] : [0.68, 0.5], roll: 1 },
    { S: 7.62, pivot: CC, az: -466, el: 77, dist: 3.9, fov: 63, pp: mob ? [0.5, 0.33] : pt ? [0.6, 0.38] : [0.68, 0.5], roll: 1 },
    { S: 8.0, pivot: CC, az: -484, el: 80, dist: 4.1, fov: 66, pp: mob ? [0.5, 0.33] : pt ? [0.6, 0.38] : [0.68, 0.5], roll: 0 },
    { S: 8.2, pivot: CC, az: -492, el: 80, dist: 4.1, fov: 66, pp: mob ? [0.5, 0.33] : pt ? [0.6, 0.38] : [0.68, 0.5], roll: 0 },
    // It opens; the lens comes level with the slit of daylight…
    { S: 8.45, pivot: CC, az: -512, el: 58, dist: 3.1, fov: 62, pp: mob ? [0.5, 0.35] : pt ? [0.6, 0.38] : [0.66, 0.5], roll: -1 },
    { S: 8.66, pivot: CC, az: -536, el: 10, dist: 3.4, fov: 60, pp: mob ? [0.5, 0.38] : pt ? [0.6, 0.38] : [0.66, 0.5], roll: -1 },
    // …and leaves through it, backwards, the light burning between the halves.
    { S: 8.86, pivot: CC, az: -558, el: 0, dist: mob ? 17 : 10, fov: 50, pp: mob ? [0.5, 0.36] : pt ? [0.6, 0.38] : [0.67, 0.5] },
    { S: 9.08, pivot: [0, 8.0, 0], az: -598, el: -11, dist: D(27), fov: 44, pp: pp(0.69, 0.51) },
    { S: 9.3, pivot: [0, 7.7, 0], az: -628, el: -16, dist: D(31), fov: 44, pp: pp(0.7, 0.52) },
    // LET'S TALK: down to the floor's own level: the stone whole on its
    // reflection, the words standing on the floor with it (Audit.tsx).
    { S: 9.9, pivot: [COL_C.x, FLAT_Y + 1.2, COL_C.z], az: -642, el: 0.6, dist: floorD(56), fov: 30, pp: mob ? [0.5, 0.47] : [0.52, 0.7] },
    { S: M0 + 0.5, pivot: [COL_C.x, FLAT_Y + 1.2, COL_C.z], az: -644, el: 0.6, dist: mob ? floorD(60) : 60, fov: 30, pp: mob ? [0.5, 0.47] : [0.52, 0.7] },
    { S: M0 + 1.25, pivot: [COL_C.x, FLAT_Y + 1.2, COL_C.z], az: -634, el: 1.0, dist: mob ? floorD(65) : 64, fov: 30, pp: mob ? [0.5, 0.46] : [0.52, 0.7] },
  ];
}

/* ------------------------------------------------------------------------ */
/* Hermite spline over the key channels                                      */
/* ------------------------------------------------------------------------ */

/** Channels: pivot xyz, az, el, log visible height, fov, pp x/y, roll. */
const NCH = 10;
type Spline = { S: number[]; v: number[][]; m: number[][] };

function toChannels(k: Key): number[] {
  return [k.pivot[0], k.pivot[1], k.pivot[2], k.az, k.el, Math.log(heightOf(k)), k.fov, k.pp[0], k.pp[1], k.roll ?? 0];
}

/**
 * MONOTONE tangents (Fritsch–Butland, weighted harmonic mean of the two
 * secants over non-uniform spacing): the path is C1 through every key and no
 * channel ever overshoots one — a fast move lands on the next frame instead of
 * sinking past it. A key that turns a channel round, or equals a neighbour (a
 * HOLD), gets a zero tangent there.
 */
export function buildSpline(K: Key[]): Spline {
  const S = K.map((k) => k.S);
  const v = K.map(toChannels);
  const m = v.map((row, j) =>
    row.map((x, c) => {
      if (j === 0 || j === v.length - 1) return 0;
      const h0 = Math.max(1e-4, S[j] - S[j - 1]);
      const h1 = Math.max(1e-4, S[j + 1] - S[j]);
      const d0 = (x - v[j - 1][c]) / h0;
      const d1 = (v[j + 1][c] - x) / h1;
      if (Math.abs(d0) < 1e-6 || Math.abs(d1) < 1e-6 || d0 * d1 < 0) return 0;
      const w0 = 2 * h1 + h0;
      const w1 = h1 + 2 * h0;
      return (w0 + w1) / (w0 / d0 + w1 / d1);
    })
  );
  return { S, v, m };
}

const _row = new Array<number>(NCH).fill(0);

export function sampleSpline(sp: Spline, S: number, out: number[] = _row): number[] {
  const n = sp.S.length;
  if (S <= sp.S[0]) {
    for (let c = 0; c < NCH; c++) out[c] = sp.v[0][c];
    return out;
  }
  if (S >= sp.S[n - 1]) {
    for (let c = 0; c < NCH; c++) out[c] = sp.v[n - 1][c];
    return out;
  }
  let i = 0;
  while (i < n - 2 && S >= sp.S[i + 1]) i++;
  const d = sp.S[i + 1] - sp.S[i];
  const t = (S - sp.S[i]) / d;
  const t2 = t * t;
  const t3 = t2 * t;
  const h00 = 2 * t3 - 3 * t2 + 1;
  const h10 = t3 - 2 * t2 + t;
  const h01 = -2 * t3 + 3 * t2;
  const h11 = t3 - t2;
  for (let c = 0; c < NCH; c++) {
    out[c] = h00 * sp.v[i][c] + h10 * d * sp.m[i][c] + h01 * sp.v[i + 1][c] + h11 * d * sp.m[i + 1][c];
  }
  return out;
}

export type { Key, Spline };

let cachedFor = "";
let spline: Spline | null = null;

function splineFor(L: Layout): Spline {
  const id = `${L.vw}x${L.vh}:${L.mode}:${L.hero.dist.toFixed(3)}`;
  if (id !== cachedFor || !spline) {
    cachedFor = id;
    spline = buildSpline(keys(L));
  }
  return spline;
}

function orbitPos(pivot: THREE.Vector3, az: number, el: number, dist: number, out: THREE.Vector3) {
  return out.set(
    pivot.x + dist * Math.sin(az) * Math.cos(el),
    pivot.y + dist * Math.sin(el),
    pivot.z + dist * Math.cos(az) * Math.cos(el)
  );
}

/** Write a sampled spline row into the camera state. */
export function writeCamera(r: number[], out: SceneState): void {
  const c = out.cam;
  c.path = false;
  c.pivot.set(r[0], r[1], r[2]);
  c.az = r[3] * DEG;
  c.el = r[4] * DEG;
  c.fov = r[6];
  c.dist = Math.exp(r[5]) / (2 * Math.tan((c.fov * DEG) / 2));
  c.ppx = r[7];
  c.ppy = r[8];
  c.roll = (r[9] ?? 0) * DEG;
  orbitPos(c.pivot, c.az, c.el, c.dist, c.pos);
  c.target.copy(c.pivot);
}

const _r = new Array<number>(NCH).fill(0);
const _lk = new Array<number>(NCH).fill(0);
const _piv = new THREE.Vector3();
let lockFor: unknown = null;

/** The place to stand, for this layout: where the camera is held at LOCK[0]. */
function findLock(sp: ReturnType<typeof splineFor>) {
  if (lockFor === sp) return false;
  lockFor = sp;
  const r = sampleSpline(sp, LOCK[0], _lk);
  orbitPos(_piv.set(r[0], r[1], r[2]), r[3] * DEG, r[4] * DEG, Math.exp(r[5]) / (2 * Math.tan((r[6] * DEG) / 2)), plan.lockC);
  // …and in the stone's own space (its turn and its lift at that moment).
  const y = STONE_YAW * DEG;
  const p = plan.lockC;
  plan.lockEye.set(Math.cos(y) * p.x - Math.sin(y) * p.z, p.y - LIFT_Y, Math.sin(y) * p.x + Math.cos(y) * p.z);
  return true;
}
/** The stone's turn from the statement's end to the tower (deg). */
const STONE_YAW = -100;

/**
 * Fill every scroll-driven field of sceneState (+ the fragment plan).
 * Pure in (S, L) except for reading ui.focusTier.
 */
export function evaluate(S: number, _time: number, L: Layout, out: SceneState): void {
  // The fall is filmed SINK below the colossus's own place: the camera's
  // pivot goes down to it as it falls, and once the glass is all round it
  // (VAULT) everything steps back up together: from in there nothing can be
  // seen to move (the rig carries its springs across: frameDelta).
  const spl = splineFor(L);
  plan.lockNew = findLock(spl);
  const r = sampleSpline(spl, S, _r);
  plan.sink = S < VAULT ? SINK * smoother(range(S, FALL[0], 6.4)) : 0;
  r[1] += plan.sink;
  writeCamera(r, out);
  out.cam.cut = false;
  const u = out.u;
  const env = out.env;
  // The plates have left the tower (they close, stand closed, open and shut again)…
  const vault = S >= FALL[0] && S < HEAL[1];
  // …and the stone is whole again.
  const landed = S >= HEAL[1];
  const colossal = vault || landed;

  /* ---- the stone: where it stands, how big, how turned ----------------- */
  plan.lift = 0.22 * Math.sin(Math.PI * easeInOutSine(range(S, 0.05, 0.7)));
  const colYaw = 322;
  if (!colossal) {
    // It rises off its reflection as it breaks, and holds there, opened.
    plan.home.set(0, stackY(S), 0);
    plan.K = 1;
  } else {
    plan.home.copy(COL_HOME);
    plan.home.y += plan.sink;
    plan.K = COL_K;
  }
  // At rest on the floor it lifts off its reflection, a little, for the last word.
  const float = smoother(range(S, 9.9, M0 + 1.0));
  if (landed) plan.home.y += 0.3 * COL_K * float;
  out.stone.home.copy(plan.home);
  if (S < 1.2) out.stone.home.y = plan.lift;
  if (S >= BUILD[0] && S < FALL[0]) out.stone.home.set(0, 0, 0);
  // The size the floor sees (its shadow, its reflection's reach).
  out.stone.scale = colossal ? COL_K : lerp(1, 3, smoother(range(S, BUILD[0], BUILD[0] + 0.3)));
  out.stone.visible = !vault || S > 8.86;
  // One continuous turn: the hero's, the statement's, the stack's; the
  // colossus stands showing a corner (like the hero), and turns slowly at the end.
  plan.yaw =
    colossal
      ? (colYaw + 30 * smoother(range(S, 9.3, M0 + 1.2))) * DEG
      : (20 - 80 * smoother(range(S, 0.05, 0.7)) - 40 * smoother(range(S, 1.0, 2.2)) - 60 * smoother(range(S, BUILD[0], BUILD[1]))) * DEG;
  plan.burstT = range(S, SHATTER[0] + 0.12, HOMING[1]);
  plan.ai = range(S, AI[0], AI[1]);

  /* ---- the shards ---------------------------------------------------- */
  plan.gap = 0;
  plan.arc = 0.35;
  plan.swirl = 0;
  plan.stagger = 0;
  plan.mix = 0;
  const set = (a: Formation, b: Formation, mix: number, stagger: number) => {
    plan.a = a;
    plan.b = b;
    plan.mix = mix;
    plan.stagger = stagger;
  };
  if (S < SHATTER[0]) {
    set("F0", "F0", 0, 0);
    // A hairline of light: the cracks open by a breath before it breaks.
    plan.gap = 0.004 * easeInOutSine(range(S, 2.05, SHATTER[0]));
  } else if (S < SHATTER[1]) {
    // THE SHATTER.
    plan.gap = 0.004;
    set("F0", "F1", range(S, SHATTER[0], SHATTER[1]), 1);
    plan.arc = 0.5;
  } else if (S < HOMING[1]) {
    // …and out along the rays, each on its own beat: wreckage, hung in the room.
    set("F1", "F4", range(S, HOMING[0], HOMING[1]), 3);
    plan.swirl = 0.5;
    plan.swirlC.set(0, STONE.centerY, 0);
    plan.arc = 0.25;
  } else if (S < HEAL[0]) set("F4", "F4", 0, 0);
  else set("F7", "F7", 0, 0);

  /* ---- the plates ---------------------------------------------------- */
  // The cut climbs from the point to the crown; behind it the plates part.
  const cutY0 = STONE.culet[1] - 0.05;
  const cutY1 = STONE.apex[1] + 0.05;
  plan.heal = S >= HEAL[0];
  plan.cut = plan.heal
    ? S >= HEAL[1]
      ? 10
      : lerp(cutY0, cutY1, easeInOutSine(range(S, HEAL[0], HEAL[1])))
    : S < CUT[0]
      ? -10
      : S > CUT[1]
        ? 10
        : lerp(cutY0, cutY1, easeInOutSine(range(S, CUT[0], CUT[1])));
  plan.form = landed || S < CUT[0] ? 0 : S < BUILD[0] ? 1 : S < 4.9 ? 2 : vault ? 4 : 3;
  // The plate the cut is at, a little behind it: joints open once they are cut.
  const at = ((lerp(cutY0, cutY1, easeInOutSine(range(S, CUT[0], CUT[1]))) - cutY0) / (cutY1 - cutY0)) * SLICE_COUNT;
  sl.open = S < CUT[0] ? -4 : at - 1.2 + 5 * range(S, CUT[1], CUT[1] + 0.1);
  sl.gap = 0.052;
  sl.fan = 2 * DEG * smoother(range(S, CUT[1] - 0.06, BUILD[0] + 0.2));
  plan.lock = smoother(range(S, LOCK[0] - 0.12, LOCK[0])) * (1 - smoother(range(S, LOCK[1] - 0.04, LOCK[1] + 0.06)));
  sl.y = stackY(S);
  sl.yaw = plan.yaw;
  sl.rise = S < BUILD[0] ? -10 : riseAt(S);
  sl.towerYaw = (-190 + 24 * smoother(range(S, BUILD[0], AI[1]))) * DEG;
  sl.lightY = S < AI[0] ? 1e3 : lightAt(S);
  sl.fall = range(S, FALL[0], FALL[1]);
  sl.lid = range(S, 6.9, 7.2);
  sl.point = range(S, SLIT[0] + 0.1, SLIT[1]);
  sl.star = range(S, STAR[0], STAR[1]) * (1 - range(S, STAR[2], STAR[3]));
  sl.slit = 5.2 * smoother(range(S, SLIT[0], SLIT[1])) * (1 - smoother(range(S, SLIT[2], SLIT[3])));
  sl.colYaw = plan.yaw;
  sl.colY = plan.home.y;

  /* ---- the core ------------------------------------------------------ */
  // Laid bare by the burst; the light in the stack's well, rising with it;
  // over the last plate; then down the tower's well, and the heart of the
  // stone that closes round it.
  plan.free = S >= CUT[0] && !landed;
  plan.coreK = 0.4;
  plan.coreY = sl.y + STONE.centerY;
  if (S >= BUILD[0]) {
    plan.coreK = lerp(0.4, 0.62, smoother(range(S, BUILD[0] + 0.2, BUILD[1])));
    plan.coreY = lerp(plan.coreY, TOWER_TOP + 1.5, smoother(range(S, BUILD[1] - 0.16, BUILD[1] + 0.02)));
  }
  if (S >= AI[0]) plan.coreY = lightAt(S);
  if (vault) {
    const f = smoother(range(S, FALL[0], 6.5));
    plan.coreY = lerp(lightAt(S), COL_C.y + plan.sink, f);
  }
  out.formation.a = plan.a;
  out.formation.b = plan.b;
  out.formation.mix = plan.mix;

  /* ---- the place: the studio, all the way ---------------------------- */
  // Paper and a mirror floor. After the hero the page shows a faint cove (the
  // floor meeting the backdrop) and a soft pool of light behind the subject.
  env.mirror = vault && S < 8.86 ? 0 : 1;
  env.sky = 0;
  env.inCloud = 0;
  env.flat = 0;
  env.flood = 0;
  env.floodX = 0.5;
  env.floodY = 0.5;
  env.ripple = 0;
  env.hole = 0;
  env.cove = smoother(range(S, 2.3, 2.9));
  env.lake = 0;
  env.plain = 0;
  env.void = 0;
  env.floodLight = 0;

  /* ---- material uniforms --------------------------------------------- */
  // Mark seams: they wake in the pass, burn before the shatter, flare as the
  // lens leaves the colossus, and draw it at rest.
  let seam = 0.35 * range(S, 0.5, 0.62) * (1 - range(S, 1.0, 1.3)) + 0.9 * bump(S, 1.95, 2.2, 2.4);
  if (colossal) seam = 0.55 * smoother(range(S, 9.2, 9.9)) + 0.5 * bump(S, HEAL[0] - 0.02, HEAL[1], 9.6);
  u.seam = seam;
  u.levelSeam = 0;

  // The cut faces: dark polished windows, only a whisper of the light inside
  // (a lit cut face reads as flat purple — "a 90s game").
  let glow = 0.4 * range(S, 2.0, 2.25);
  if (S >= SHATTER[0]) glow = 0.22;
  u.cutGlow = glow;
  u.spill = landed ? 0.35 * smoother(range(S, 9.3, 9.9)) : 0.5 * bump(S, 2.0, 2.25, 2.5);

  // Fog as alpha: never on the subject — only far behind it.
  u.fogNear = Math.max(60, out.cam.dist * 1.8);
  u.fogFar = Math.max(90, out.cam.dist * 3.6);

  u.vein = 1 + 0.9 * Math.sin(Math.PI * range(S, 0.3, 0.9)) + 0.6 * bump(S, 1.7, 2.2, 2.5) + 0.6 * bump(S, HEAL[0], HEAL[1], 9.7);
  u.dusk = 0;
  u.inner = 0.32 + 0.3 * Math.sin(Math.PI * range(S, 0.3, 0.9)) + (landed ? 0.25 * smoother(range(S, 9.6, M0 + 0.6)) : 0);
  u.floors = 0;
  // (The glow that fills the stone before it breaks is gone by the time the
  // pieces part — carried out on them it read as flat purple.)
  u.wake = landed ? 0.18 * smoother(range(S, 9.9, M0 + 0.8)) : 0.35 * bump(S, 1.9, 2.2, 2.31);
  // THE LINE OF LIGHT: the cut's own edge climbing the stone (and, at the
  // end, healing it).
  u.riseY = -2;
  u.riseAmp = 0;
  u.cutAmp = plan.cut > -10 && plan.cut < 10 ? 1 : 0;
  u.cutDir = plan.heal ? -1 : 1;
  u.cutY = plan.cut;
  // The mirror: the studio's floor, deepest at the end.
  u.reflect = vault ? 1 - smoother(range(S, FALL[0], 6.2)) + smoother(range(S, 8.9, 9.1)) : 1 + (landed ? 0.2 * smoother(range(S, 9.4, 10.0)) : 0);
  u.reflLen = colossal ? lerp(1.1, 1.7, smoother(range(S, 9.4, 10.0))) : 1.1;
  u.floorY = FLAT_Y;
  // The white room on the glass's grazing faces — from the break on.
  u.rim = (DEV_RIM ?? 0.1) * smoother(range(S, 2.15, 2.45));
  u.crisp = (DEV_CRISP ?? 1) * smoother(range(S, 2.2, 2.45));
  // Broken faces are conchoidal, and the core is a light on the glass round
  // it: from the break until the stone has closed (whole, it shows neither).
  u.conch = (DEV_CONCH ?? 1) * smoother(range(S, 2.2, 2.45));
  u.coreLight = landed ? 0 : (DEV_CORE ?? 1) * (0.9 * smoother(range(S, 2.5, 2.9)) + 0.3 * smoother(range(S, AI[0] - 0.1, AI[0] + 0.15)));
  u.coreReach = 1.7 * lerp(1, 2.2, smoother(range(S, BUILD[0], BUILD[0] + 0.3))) * lerp(1, 1.2, smoother(range(S, 6.3, 6.8)));
  u.mistAlpha = 1 - range(S, 0.3, 0.8);
  u.mistClipY = L.hero.mistClipY;
  // (At the lock nothing may give the pieces away: no light with a place of
  // its own, no lens, no reflection on the floor.)
  u.cursorLight = (S > 2.3 ? 4 : 8) * (1 - plan.lock) * (S > 8.9 ? 0 : 1);
  u.coreLight *= 1 - plan.lock;
  u.reflect *= 1 - smoother(range(S, 2.75, 3.1)) * (1 - smoother(range(S, LOCK[1], LOCK[1] + 0.2)));
  out.cam.par = 1 + 2.2 * plan.lock;
  out.cam.heal = plan.lock;

  /* ---- the lens ------------------------------------------------------ */
  // No depth of field in the hero and the statement (they are liked exactly
  // as they are); from the break on, a lens — stronger in the close passes.
  let ap = 0;
  if (S > 2.15) {
    ap = 8.5 * smoother(range(S, 2.15, 2.4));
    ap = lerp(ap, 0, smoother(range(S, 3.12, LOCK[0] - 0.06)));
    ap = lerp(ap, 4, smoother(range(S, LOCK[1], 4.2)));
    ap = lerp(ap, 3, smoother(range(S, 4.5, 4.9)));
    ap = lerp(ap, 5.5, smoother(range(S, 5.98, 6.3)));
    // In the vault: a little, for its depth. Nothing after: the whole stone
    // stands crisp, as in the hero.
    ap = lerp(ap, 3, smoother(range(S, 6.42, 6.7)));
    ap = lerp(ap, 0, smoother(range(S, 8.5, 8.8)));
  }
  out.cam.aperture = ap;

  /* ---- inside the stone ---------------------------------------------- */
  // The frame is dark glass from edge to edge.
  u.inside = S > INSIDE[0] && S < INSIDE[1] ? 1 : 0;
  // Closed round it, only the far end lets the day in.
  u.vault = smoother(range(S, 6.24, 6.6)) * (1 - smoother(range(S, 8.46, 8.7)));
  // …and quiet behind the words (their column on a wide screen, the lower part on a phone).
  u.calm = smoother(range(S, 6.75, 7.0)) * (1 - smoother(range(S, 8.42, 8.62)));
  u.calmSide = L.mode === "mobile" || upright(L) ? 1 : 0;
  // The hand's area light cannot shine through the walls.
  u.cursorLight *= 1 - u.vault;
  // The frame is glass from edge to edge: the lens's smaller target. (A phone
  // has a quarter of the pixels to fill: it keeps them all.)
  out.cam.fold = S > 6.22 && S < 8.62;
  out.cam.small = out.cam.fold && L.mode !== "mobile";

  /* ---- chapter hooks ------------------------------------------------- */
  out.tiers.visible = false;
  out.tiers.focus = ui.focusTier;

  /* ---- no bookend clip; the mark lock is retired ---------------------- */
  out.clip.active = false;
  out.mark.lock = 0;
}
