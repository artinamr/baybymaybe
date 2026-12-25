import * as THREE from "three";
import type { Layout } from "./layout";
import type { Formation, SceneState } from "./sceneState";
import { ui } from "./stores";
import { DEG, easeInOutSine, lerp, range } from "./ease";
import { SLICE_COUNT, STONE } from "./geo/types";
import { devNum } from "./dev";
import { COL_C, COL_HOME, COL_K, FLAT_Y, LIFT_Y, TOWER_C, TOWER_TOP, plateY, sl } from "./formations";
import { COL_YAW, PATH, crystalRow, crystalState } from "./crystal";

/**
 * THE FILM — every scroll-driven value of the home page's 3D, as a pure
 * function of S (film time). Time-based life (the core, the cursor, glints,
 * springs) lives in the Director. The story and the reasons: docs/FILM-34.md.
 *
 *   HERO          the stone on its mirror.
 *   STATEMENT     look up; the pass; the stone crosses the sentence; a
 *                 hairline of light, and it SHATTERS, the lens diving in.
 *   WHAT WE BUILD websites: THE LOCK. The wreckage hangs in the room; the lens
 *                 comes round to the one place to stand, and it is a perfect
 *                 stone. platforms: a line of light climbs it, cutting it into
 *                 24 exact plates, and in one wave from the foot up it unscrews
 *                 into a twisted tower, which closes, the lens drawing back,
 *                 into the whole stone again, colossal and black.
 *   ONE THING INSIDE (lib/crystal.ts, the traced glass)
 *                 AI automation: the black draws in on itself and leaves clear
 *                 cut glass; the one black stone is small, and alive, inside.
 *                 why nerodyn: the lens goes in through the front facet; every
 *                 facet shows the same one; and out, as the black grows back
 *                 until it fills the glass: whole.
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
   */
  cut: -10,
  /** Which form the plates are in (for the hand and the light): 0 none · 1 stack · 2 tower · 3 closing. */
  form: 0,
  /** The core, once it is free of the shards: its height (world) and size. */
  free: false,
  coreY: 0,
  coreK: 0.34,
  /** THE LOCK: the place to stand (world), the same in the stone's own space, and 0..1 how close the film is to standing there. */
  lockC: new THREE.Vector3(),
  lockEye: new THREE.Vector3(),
  lock: 0,
  /** True on the frame the place to stand was (re)computed. */
  lockNew: false,
};

/** Film time of "let's talk" (where its scene's type arrives). */
export const M0 = 9.95;
/* The film's beats, in S. */
const SHATTER = [2.25, 2.8];
/** The shards drift to their places on the rays; the lens stands on the spot from LOCK[0] to LOCK[1]. */
const HOMING = [2.8, 3.24];
const LOCK = [3.42, 3.88];
/** The line of light climbs the stone, cutting it. */
const CUT = [3.7, 3.88];
/** The stone unscrews into the tower, in one wave from the foot up. */
const BUILD = [3.88, 4.62];
/** The tower closes into the whole stone. */
const CLOSE = [4.74, 5.07];
/** The plates' last frame: from here on the stone is one piece. */
const WHOLE = 5.3;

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

/** How far the stone has unscrewed into the tower (0..1). */
const riseAt = (S: number) => {
  const x = range(S, BUILD[0], BUILD[1]);
  return lerp(x, easeInOutSine(x), 0.35);
};
/** Where the stone's origin stands (world y): it rises off its reflection as it breaks. */
const stackY = (S: number) => LIFT_Y * smoother(range(S, 2.2, 2.9));

/** A tablet held upright (home.css has the same test). */
const upright = (L: Layout) => L.mode !== "mobile" && L.vw < 1100 && L.vh >= L.vw * 1.2;

/** Where the clear stone's own table has the lens at S, as a key. */
function pathKey(S: number, L: Layout): Key {
  const r = crystalRow(S, L, new Array<number>(NCH).fill(0));
  return { S, pivot: [r[0], r[1], r[2]], az: r[3], el: r[4], dist: Math.exp(r[5]) / (2 * Math.tan((r[6] * DEG) / 2)), fov: r[6], pp: [r[7], r[8]], roll: r[9] };
}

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
    // PLATFORMS: the lens stays on it as it unscrews, the same size in the
    // frame all the way, sinking to the floor until the tower climbs over it…
    { S: 4.02, pivot: [0, mob ? lY + 0.6 : lY + 0.05, 0], az: -303, el: mob ? 3 : 1, dist: mob ? D(8.6) : T(7.0), fov: 34, pp: pp(0.6, 0.5), roll: 0.8 },
    { S: 4.2, pivot: [0, mob ? 1.9 : 0.75, 0], az: -310, el: mob ? 0 : -8, dist: mob ? 22 : T(7.7), fov: mob ? 36 : 45, pp: pp(0.42, 0.5), roll: 1.8 },
    { S: 4.42, pivot: [0, mob ? TOWER_C.y - 0.5 : 1.95, 0], az: -320, el: mob ? -4 : -20, dist: mob ? 37 : T(8.4), fov: mob ? 36 : 56, pp: pp(0.33, 0.5), roll: 1.8 },
    { S: 4.7, pivot: [0, mob ? TOWER_C.y : 2.9, 0], az: -332, el: mob ? -5 : -28, dist: mob ? 40 : T(8.6), fov: mob ? 36 : 60, pp: pp(0.33, 0.5) },
    // The lens draws back as it closes: the stone fills what the lens gives up.
    { S: 4.88, pivot: [0, lerp(TOWER_C.y, pathKey(PATH[0], L).pivot[1], 0.4), 0], az: -350, el: mob ? -2 : -7, dist: mob ? D(24) : T(25), fov: mob ? 34 : 40, pp: pp(0.56, 0.5) },
    // …and it closes into the whole stone.
    pathKey(PATH[0], L),
    pathKey(PATH[0] + 0.12, L),
    // (…ONE THING INSIDE is filmed by its own table, lib/crystal.ts…)
    pathKey(PATH[1] - 0.12, L),
    pathKey(PATH[1], L),
    // …and whole again.
    { S: 9.3, pivot: [0, 7.7, 0], az: -628, el: -16, dist: D(31), fov: 44, pp: pp(0.7, 0.52) },
    // LET'S TALK: down to the floor's own level: the stone whole on its
    // reflection, the words standing on the floor with it (Audit.tsx).
    { S: 9.75, pivot: [COL_C.x, FLAT_Y + 1.2, COL_C.z], az: -642, el: 0.6, dist: floorD(56), fov: 30, pp: mob ? [0.5, 0.47] : [0.52, 0.7] },
    { S: M0 + 0.5, pivot: [COL_C.x, FLAT_Y + 1.2, COL_C.z], az: -644, el: 0.6, dist: mob ? floorD(60) : 60, fov: 30, pp: mob ? [0.5, 0.47] : [0.52, 0.7] },
    { S: M0 + 1.0, pivot: [COL_C.x, FLAT_Y + 1.2, COL_C.z], az: -634, el: 1.0, dist: mob ? floorD(65) : 64, fov: 30, pp: mob ? [0.5, 0.46] : [0.52, 0.7] },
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
export function evaluate(S: number, time: number, L: Layout, out: SceneState): void {
  const spl = splineFor(L);
  plan.lockNew = findLock(spl);
  const r = S > PATH[0] && S < PATH[1] ? crystalRow(S, L, _r) : sampleSpline(spl, S, _r);
  writeCamera(r, out);
  out.cam.cut = false;
  const u = out.u;
  const env = out.env;
  // The plates are leaving the tower for the whole stone…
  const closing = S >= CLOSE[0] && S < WHOLE;
  // …and it is one piece.
  const landed = S >= WHOLE;
  const colossal = closing || landed;
  crystalState(S, time);
  // (Under the traced glass nothing of the scene is drawn: the stone's own look only matters at its ends.)
  const back = smoother(range(S, 8.9, 9.1));

  /* ---- the stone: where it stands, how big, how turned ----------------- */
  plan.lift = 0.22 * Math.sin(Math.PI * easeInOutSine(range(S, 0.05, 0.7)));
  if (!colossal) {
    // It rises off its reflection as it breaks, and holds there, opened.
    plan.home.set(0, stackY(S), 0);
    plan.K = 1;
  } else {
    plan.home.copy(COL_HOME);
    plan.K = COL_K;
  }
  // At rest on the floor it lifts off its reflection, a little, for the last word.
  const float = smoother(range(S, 9.9, M0 + 1.0));
  if (landed) plan.home.y += 0.3 * COL_K * float;
  out.stone.home.copy(plan.home);
  if (S < 1.2) out.stone.home.y = plan.lift;
  if (S >= BUILD[0] && !colossal) out.stone.home.set(0, 0, 0);
  // The size the floor sees (its shadow, its reflection's reach).
  out.stone.scale = landed ? COL_K : lerp(lerp(1, 3, smoother(range(S, BUILD[0], BUILD[0] + 0.3))), COL_K, smoother(range(S, CLOSE[0], CLOSE[1])));
  out.stone.visible = true;
  // One continuous turn: the hero's, the statement's, the stack's; the
  // colossus stands showing a corner (like the hero), and turns slowly at the end.
  plan.yaw =
    colossal
      ? (COL_YAW + 30 * smoother(range(S, 9.3, M0 + 1.2))) * DEG
      : (20 - 80 * smoother(range(S, 0.05, 0.7)) - 40 * smoother(range(S, 1.0, 2.2)) - 60 * smoother(range(S, BUILD[0], BUILD[1]))) * DEG;
  plan.burstT = range(S, SHATTER[0] + 0.12, HOMING[1]);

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
  } else if (!landed) set("F4", "F4", 0, 0);
  else set("F7", "F7", 0, 0);

  /* ---- the plates ---------------------------------------------------- */
  // The cut climbs from the point to the crown; behind it the plates part.
  const cutY0 = STONE.culet[1] - 0.05;
  const cutY1 = STONE.apex[1] + 0.05;
  plan.cut = landed ? -10 : S < CUT[0] ? -10 : S > CUT[1] ? 10 : lerp(cutY0, cutY1, easeInOutSine(range(S, CUT[0], CUT[1])));
  plan.form = landed || S < CUT[0] ? 0 : S < BUILD[0] ? 1 : closing ? 3 : 2;
  // The plate the cut is at, a little behind it: joints open once they are cut.
  const at = ((lerp(cutY0, cutY1, easeInOutSine(range(S, CUT[0], CUT[1]))) - cutY0) / (cutY1 - cutY0)) * SLICE_COUNT;
  sl.open = S < CUT[0] ? -4 : at - 1.2 + 5 * range(S, CUT[1], CUT[1] + 0.1);
  sl.gap = 0.052;
  sl.fan = 2 * DEG * smoother(range(S, CUT[1] - 0.06, BUILD[0] + 0.2));
  plan.lock = smoother(range(S, LOCK[0] - 0.12, LOCK[0])) * (1 - smoother(range(S, LOCK[1] - 0.04, LOCK[1] + 0.06)));
  sl.y = stackY(S);
  sl.yaw = plan.yaw;
  sl.rise = riseAt(S);
  sl.towerYaw = (-190 + 24 * smoother(range(S, BUILD[0], CLOSE[1]))) * DEG;
  sl.close = range(S, CLOSE[0], CLOSE[1]);
  sl.colYaw = plan.yaw;
  sl.colY = plan.home.y;

  /* ---- the core ------------------------------------------------------ */
  // Laid bare by the burst; the light in the stack's well, rising with it;
  // over the last plate; then down into the stone that closes round it.
  plan.free = S >= CUT[0] && !landed;
  plan.coreK = 0.4;
  plan.coreY = sl.y + STONE.centerY;
  if (S >= BUILD[0]) {
    // It climbs the well at the head of the wave, and stands over the last plate.
    const up = smoother(range(S, BUILD[0], BUILD[1] - 0.04));
    plan.coreK = lerp(0.4, 0.62, up);
    plan.coreY = lerp(plan.coreY, lerp(plateY(7 + (SLICE_COUNT - 8) * up), TOWER_TOP + 1.5, smoother(range(up, 0.8, 1))), smoother(range(up, 0, 0.25)));
  }
  if (closing) plan.coreY = lerp(TOWER_TOP + 1.5, COL_C.y, smoother(range(S, CLOSE[0], CLOSE[0] + 0.2)));
  out.formation.a = plan.a;
  out.formation.b = plan.b;
  out.formation.mix = plan.mix;

  /* ---- the place: the studio, all the way ---------------------------- */
  // Paper and a mirror floor. After the hero the page shows a faint cove (the
  // floor meeting the backdrop) and a soft pool of light behind the subject.
  env.mirror = 1;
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
  // Mark seams: they wake in the pass, burn before the shatter, and draw the
  // whole stone at rest.
  let seam = 0.35 * range(S, 0.5, 0.62) * (1 - range(S, 1.0, 1.3)) + 0.9 * bump(S, 1.95, 2.2, 2.4);
  if (landed) seam = 0.55 * smoother(range(S, 9.2, 9.9));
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

  u.vein = 1 + 0.9 * Math.sin(Math.PI * range(S, 0.3, 0.9)) + 0.6 * bump(S, 1.7, 2.2, 2.5);
  u.dusk = 0;
  u.inner = 0.32 + 0.3 * Math.sin(Math.PI * range(S, 0.3, 0.9)) + (landed ? 0.25 * smoother(range(S, 9.6, M0 + 0.6)) : 0);
  u.floors = 0;
  // (The glow that fills the stone before it breaks is gone by the time the
  // pieces part — carried out on them it read as flat purple.)
  u.wake = landed ? 0.18 * smoother(range(S, 9.9, M0 + 0.8)) : 0.35 * bump(S, 1.9, 2.2, 2.31);
  // THE LINE OF LIGHT: the cut's own edge climbing the stone.
  u.riseY = -2;
  u.riseAmp = 0;
  u.cutAmp = plan.cut > -10 && plan.cut < 10 ? 1 : 0;
  u.cutDir = 1;
  u.cutY = plan.cut;
  // The mirror: the studio's floor, deepest at the end.
  // (Drawn back from, the closing stone lifts clear of it: the clear glass hangs in the white.)
  u.reflect = colossal ? 1 - smoother(range(S, CLOSE[0], 4.98)) + back + 0.2 * smoother(range(S, 9.4, 10.0)) : 1;
  u.reflLen = colossal ? lerp(1.1, 1.7, smoother(range(S, 9.4, 10.0))) : 1.1;
  u.floorY = FLAT_Y;
  // The white room on the glass's grazing faces — from the break on.
  u.rim = (DEV_RIM ?? 0.1) * smoother(range(S, 2.15, 2.45));
  u.crisp = (DEV_CRISP ?? 1) * smoother(range(S, 2.2, 2.45));
  // Broken faces are conchoidal, and the core is a light on the glass round
  // it: from the break until the stone has closed (whole, it shows neither).
  u.conch = landed ? 0 : (DEV_CONCH ?? 1) * smoother(range(S, 2.2, 2.45));
  u.coreLight = landed ? 0 : (DEV_CORE ?? 1) * 0.9 * smoother(range(S, 2.5, 2.9)) * (1 - smoother(range(S, CLOSE[1] - 0.12, CLOSE[1])));
  u.coreReach = 1.7 * lerp(1, 2.2, smoother(range(S, BUILD[0], BUILD[0] + 0.3)));
  u.mistAlpha = 1 - range(S, 0.3, 0.8);
  u.mistClipY = L.hero.mistClipY;
  // (At the lock nothing may give the pieces away: no light with a place of
  // its own, no lens, no reflection on the floor.)
  u.cursorLight = (S > 2.3 ? 4 : 8) * (1 - plan.lock) * (S > 4.9 ? 0 : 1);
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
    // Nothing once it is whole: the stone stands crisp, as in the hero, and the clear glass is its own optics.
    ap = lerp(ap, 0, smoother(range(S, 4.66, 4.92)));
  }
  out.cam.aperture = ap;

  /* ---- chapter hooks ------------------------------------------------- */
  out.tiers.visible = false;
  out.tiers.focus = ui.focusTier;

  /* ---- no bookend clip; the mark lock is retired ---------------------- */
  out.clip.active = false;
  out.mark.lock = 0;
}
