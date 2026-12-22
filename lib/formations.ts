import * as THREE from "three";
import { CORE_SCALE } from "./geo/crystal";
import { CORE, SHARD_COUNT, SLICE0, SLICE_COUNT, STONE, type FragInfo, type StoneBuild } from "./geo/types";
import type { Formation } from "./sceneState";
import { DEG, clamp01, easeInOutCubic, easeLock, lerp, mulberry32 } from "./ease";

/**
 * THE FORMS OF THE STONE (home film, lib/choreo.ts, docs/FILM-33.md). One
 * stone, cut two ways:
 *
 *   the SHARDS (40)  how it breaks: whole (F0), thrown out (F1), THE LOCK (F4),
 *                    and, at the end, whole again at colossal scale (F7).
 *                    F4: every shard is slid and sized along its own ray from
 *                    ONE place to stand. From anywhere else it is wreckage hung
 *                    in the room; from there, a perfect stone. Its reflections
 *                    depend on direction alone, so the picture is exact.
 *   the SLICES (24)  how it is built: polished plates, square frames round an
 *                    open well, all on ONE axis:
 *       stack   WEBSITES: the whole stone cut level and held open, exact, its
 *               light burning in the well
 *       tower   PLATFORMS: plate by plate from the floor up it grows into a
 *               tower, each plate turned a little further than the one below
 *               AI AUTOMATION: the light sinks down the well; every plate it
 *               passes turns a notch, like a lock
 *       closed  THE FALL: the plates close, colossal, round the falling lens
 *
 * A slice's pose is four numbers on the axis (height, turn, width, thickness),
 * blended as numbers, never as matrices: every move is exact and the plates
 * always stay nested. The shards' poses are world space (blendPose).
 */

export type Pose = { pos: THREE.Vector3; quat: THREE.Quaternion; scale: THREE.Vector3 };

export function pose(): Pose {
  return { pos: new THREE.Vector3(), quat: new THREE.Quaternion(), scale: new THREE.Vector3(1, 1, 1) };
}

export type FormationCtx = {
  /** The stone's current rotation (stone-relative forms). */
  stoneQuat: THREE.Quaternion;
  /** Where the stone's origin stands. */
  home: THREE.Vector3;
  /** The stone's scale (1 in the studio; colossal at the end). */
  K: number;
  /** F0: push along `out` (the cracks opening). */
  gap: number;
  /** F0/F1: how far the stone has risen off its reflection (world y). */
  lift: number;
  /** The core's own turn (rad, integrated by the Director). */
  coreSpin: number;
  /** F1: how far into the slow-motion drift of the burst (0..1): it never freezes. */
  burstT: number;
  /** F4: the one place to stand (world): from here the scattered pieces are a perfect stone. */
  lockC: THREE.Vector3;
};

/* ------------------------------------------------------------------------ */
/* Places + scales                                                           */
/* ------------------------------------------------------------------------ */

/** The studio's floor (the mirror everything stands on: the hero's floor). */
export const FLAT_Y = STONE.floorY;
/** How far the stone rises off its reflection as it breaks. */
export const LIFT_Y = 0.75;

/* THE TOWER. World units, on the stone's own axis, standing on the floor.
   Its plates are slices TOWER_LO … TOWER_HI: the tips' own few (solid, or
   nearly) go into the light instead, so the well runs clear from top to floor. */
export const TOWER_LO = 3;
export const TOWER_HI = 20;
export const TOWER_N = TOWER_HI - TOWER_LO + 1;
/** A plate's thickness scale, the distance between plates, and the tower's half-diagonal. */
const TOWER_K = 3;
const PITCH = 0.74;
const TOWER_R = 2.05;
/** The first plate's middle, over the floor. */
const TOWER_Y0 = 0.62;
/** Each plate is turned this far from the one below. */
const TOWER_TWIST = 8 * DEG;
/** A plate the light has passed has turned this much (a square: half a quarter). */
const NOTCH = 45 * DEG;

/** The closed stone opens under this plate: at its heart. */
export const SLIT_K = 13;

/** World height of tower plate k's middle (fractional k is fine). */
export const towerY = (k: number) => FLAT_Y + TOWER_Y0 + (k - TOWER_LO) * PITCH;
export const TOWER_TOP = towerY(TOWER_HI);
export const TOWER_C = new THREE.Vector3(0, (FLAT_Y + TOWER_TOP) / 2, 0);

/* THE COLOSSUS (F7): the stone at colossal scale, standing on the same floor. */
export const COL_K = 7;
/** The colossus's origin: its culet just touches the floor. */
export const COL_HOME = new THREE.Vector3(0, FLAT_Y - STONE.floorY * COL_K, 0);
/** The colossus's centre (world). */
export const COL_C = new THREE.Vector3(0, COL_HOME.y + STONE.centerY * COL_K, 0);
/** The heart of the sealed colossus, as a fraction of the stone: small enough for the lens to stand beside it inside. */
export const HEART_IN = 0.07;
/** THE FALL happens this far below the colossus's own place, so the lens has the whole tower to fall through; the film steps back up in the dark, when nothing can be seen to move (choreo.ts). */
export const SINK = -7.4;

const Y = new THREE.Vector3(0, 1, 0);
const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const stoneMid = new THREE.Vector3(0, STONE.centerY, 0);

/** Per-fragment constants, precomputed once from the stone. */
type Prep = {
  /** F1 */
  burst: THREE.Vector3;
  spin: THREE.Quaternion;
  tumble: THREE.Vector3;
  /** 0..1 distance from the crack origin (burst stagger). */
  crackK: number;
  rand: number;
  /** F4: how far along its ray from the place to stand this shard hangs (1: its true place). */
  lockK: number;
};

/** A slice's own numbers (stone units). */
type SlicePrep = { k: number; cx: number; cy: number; cz: number; r: number; inTower: boolean };

let prep: Prep[] = [];
let slices: SlicePrep[] = [];

/** Build the per-fragment constants. Deterministic; call once. */
export function prepareFormations(stone: StoneBuild): void {
  const frags = stone.frags;
  const crackOrigin = stone.crackOrigin;
  const rand = mulberry32(0x5b3df0);
  const shards = frags.filter((f) => f.index < SHARD_COUNT);
  const maxCrack = Math.max(...shards.map((f) => f.centroid.distanceTo(crackOrigin)));

  prep = frags.map((f) => {
    const axis = new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).normalize();
    const spin = new THREE.Quaternion().setFromAxisAngle(axis, (rand() * 40 * Math.PI) / 180);
    const burst = f.out.clone().multiplyScalar(1.1 + 1.6 * rand());
    if (f.piece === "crown") burst.y += 0.42;
    if (f.piece === "bladeL") burst.x -= 0.5;
    if (f.piece === "bladeR") burst.x += 0.5;
    // Nothing may fly into the mirror floor, and nothing piles up on it: the
    // lowest pieces are thrown wide and up in a ring instead, each at its own
    // height (they used to gather in a heap at the foot of the frame).
    const low = STONE.floorY - LIFT_Y + 0.7;
    if (f.centroid.y + burst.y < low) {
      const h = Math.hypot(burst.x, burst.z) || 1;
      const reach = 1.1 + 1.5 * rand();
      burst.x = (burst.x / h) * reach;
      burst.z = (burst.z / h) * reach;
      burst.y = low - f.centroid.y + 1.5 * rand();
    }
    const r = rand();
    const tumble = new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).normalize();
    return {
      burst,
      spin,
      tumble,
      crackK: f.index >= SHARD_COUNT ? 0 : f.centroid.distanceTo(crackOrigin) / maxCrack,
      rand: r,
      lockK: 1,
    };
  });

  slices = frags
    .filter((f) => f.slice)
    .map((f) => ({
      k: f.slice!.k,
      cx: f.centroid.x,
      cy: f.centroid.y,
      cz: f.centroid.z,
      r: (f.slice!.r0 + f.slice!.r1) / 2,
      inTower: f.slice!.k >= TOWER_LO && f.slice!.k <= TOWER_HI,
    }));
}

/** The nearest and the farthest shard hang this far along their rays. */
const LOCK_NEAR = 0.5;
const LOCK_FAR = 1.55;

/** Each shard's corners and the planes it was cut by (stone object space), read once from the geometry. */
type Solid = { pts: number[]; cuts: [number, number, number, number][] };
let solids: Solid[] | null = null;
function readSolids(stone: StoneBuild): Solid[] {
  if (solids) return solids;
  const g = stone.geometry;
  const obj = g.getAttribute("aObj");
  const nor = g.getAttribute("normal");
  const kind = g.getAttribute("aKind");
  const frag = g.getAttribute("aFrag");
  const out: Solid[] = Array.from({ length: SHARD_COUNT }, () => ({ pts: [], cuts: [] }));
  const seen = Array.from({ length: SHARD_COUNT }, () => new Set<string>());
  for (let i = 0; i < obj.count; i++) {
    const f = Math.round(frag.getX(i));
    if (f >= SHARD_COUNT) continue;
    const x = obj.getX(i);
    const y = obj.getY(i);
    const z = obj.getZ(i);
    const key = `${Math.round(x * 60)},${Math.round(y * 60)},${Math.round(z * 60)}`;
    if (!seen[f].has(key)) {
      seen[f].add(key);
      out[f].pts.push(x, y, z);
    }
    if (kind.getX(i) === 2) {
      const a = nor.getX(i);
      const b = nor.getY(i);
      const c = nor.getZ(i);
      const w = a * x + b * y + c * z;
      if (!out[f].cuts.some((p) => p[0] * a + p[1] * b + p[2] * c > 0.9995 && Math.abs(p[3] - w) < 1e-3)) out[f].cuts.push([a, b, c, w]);
    }
  }
  solids = out;
  return out;
}

/**
 * F4: order the shards front to back as seen from the place to stand (stone
 * object space), so whatever covered what in the whole stone still does: two
 * shards are parted by one of their cuts, and the one on the lens's side of
 * it comes first.
 */
export function prepareLock(stone: StoneBuild, eye: THREE.Vector3): void {
  const S = readSolids(stone);
  const n = SHARD_COUNT;
  const before: Set<number>[] = Array.from({ length: n }, () => new Set());
  const EPS = 4e-3;
  // Each shard's outline as the lens sees it: its reach along a fan of
  // directions across the view. Only shards that overlap there can cover one
  // another; the rest need no order.
  const DIRS = 48;
  const f = _v.set(-eye.x, STONE.centerY - eye.y, -eye.z).normalize().clone();
  const rt = new THREE.Vector3(0, 1, 0).cross(f).normalize();
  const up = new THREE.Vector3().crossVectors(f, rt);
  const reach = S.map(({ pts }) => {
    const lo = new Float64Array(DIRS).fill(Infinity);
    const hi = new Float64Array(DIRS).fill(-Infinity);
    for (let k = 0; k < pts.length; k += 3) {
      const x = pts[k] - eye.x;
      const y = pts[k + 1] - eye.y;
      const z = pts[k + 2] - eye.z;
      const d = x * f.x + y * f.y + z * f.z;
      const u = (x * rt.x + y * rt.y + z * rt.z) / d;
      const v = (x * up.x + y * up.y + z * up.z) / d;
      for (let j = 0; j < DIRS; j++) {
        const t = (j / DIRS) * Math.PI;
        const q = u * Math.cos(t) + v * Math.sin(t);
        if (q < lo[j]) lo[j] = q;
        if (q > hi[j]) hi[j] = q;
      }
    }
    return { lo, hi };
  });
  const overlap = (a: number, b: number) => {
    for (let j = 0; j < DIRS; j++) {
      if (reach[a].hi[j] - reach[b].lo[j] < 2e-4 || reach[b].hi[j] - reach[a].lo[j] < 2e-4) return false;
    }
    return true;
  };
  for (let a = 0; a < n; a++) {
    for (const [x, y, z, w] of S[a].cuts) {
      const side = x * eye.x + y * eye.y + z * eye.z - w;
      if (Math.abs(side) < 0.02) continue;
      for (let b = 0; b < n; b++) {
        if (b === a || !overlap(a, b)) continue;
        const p = S[b].pts;
        let out = true;
        for (let k = 0; k < p.length && out; k += 3) out = x * p[k] + y * p[k + 1] + z * p[k + 2] > w - EPS;
        if (!out) continue;
        // b lies beyond a's cut: if the lens is there too, b covers a.
        if (side > 0) before[a].add(b);
        else before[b].add(a);
      }
    }
  }
  // (Parted by two cuts that disagree: neither can cover the other.)
  for (let a = 0; a < n; a++) {
    for (const b of [...before[a]]) {
      if (!before[b].has(a)) continue;
      before[a].delete(b);
      before[b].delete(a);
    }
  }
  const dist = stone.frags.slice(0, n).map((f) => f.centroid.distanceTo(eye));
  const left = new Set(dist.keys());
  const order: number[] = [];
  while (left.size) {
    let best = -1;
    let bestScore = Infinity;
    for (const i of left) {
      let wait = 0;
      for (const q of before[i]) if (left.has(q)) wait++;
      const score = wait * 100 + dist[i];
      if (score < bestScore) {
        bestScore = score;
        best = i;
      }
    }
    order.push(best);
    left.delete(best);
  }
  // (The middle of the stone, where its light is, keeps its own place.)
  const dc = _v.set(0, STONE.centerY, 0).distanceTo(eye);
  const mid = Math.max(1, order.findIndex((i) => dist[i] > dc));
  order.forEach((i, r) => {
    prep[i].lockK = r < mid ? lerp(LOCK_NEAR, 1, r / mid) : lerp(1, LOCK_FAR, (r - mid) / Math.max(1, n - 1 - mid));
  });
}

export function prepared(i: number): Prep {
  return prep[i];
}

/** Ease in and out, with a gentle middle: every leg starts and lands softly. */
export const glide = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * x * (x * (x * 6 - 15) + 10));

/* ------------------------------------------------------------------------ */
/* The slices                                                                */
/* ------------------------------------------------------------------------ */

/** Everything the plates do, as numbers (choreo.ts writes the scroll's part, the Director the time's and the hand's). */
export const sl = {
  /** The stack: how far the cut has climbed (in plates), the joint it leaves (stone units), its turn per plate. */
  open: -4,
  gap: 0.05,
  fan: 0,
  /** Where the stack's origin stands (world y) and its turn. */
  y: 0,
  yaw: 0,
  /** The tower: the plate being laid right now (continuous). */
  rise: -10,
  towerYaw: 0,
  /** The well's own slow turn, already in towerYaw: the plates close to the nearest quarter from there. */
  turn: 0,
  /** Where the light is in the well (world y). */
  lightY: 100,
  /** 0..1 the plates closing round the lens; the crown's tip after it is through; the point (the last square of daylight) last of all. */
  fall: 0,
  lid: 0,
  point: 0,
  /** Closed: 0..1 every other plate turned the other way (a star of frames), and the slit it opens at its heart (world units). */
  star: 0,
  slit: 0,
  colYaw: 0,
  /** Where the closed stone's origin stands (world y). */
  colY: 0,
  /** The hand: each plate's own share of the tower's twist (rad), and how far it is drawn aside (world x, z) with its lean (the Director runs the wave along the plates). */
  wind: new Float32Array(SLICE_COUNT),
  bendX: new Float32Array(SLICE_COUNT),
  bendZ: new Float32Array(SLICE_COUNT),
};

/** What a slice says about its light, beyond its pose (read right after sliceTarget). */
export const sfx = {
  /** 0..1 this plate is laid in the tower · it has turned its notch · the light is passing it now · light left in it */
  seat: 0,
  done: 0,
  pass: 0,
  trail: 0,
};

/** How open joint j is (the cut's front passes it from below). */
const jointOpen = (j: number) => (j <= 0 || j >= SLICE_COUNT ? 0 : easeLock(clamp01((sl.open - j) / 3.2)));

/** The stack's joints below plate k, summed (its rise off its closed place, before centring). */
function opened(k: number): number {
  let s = 0;
  for (let j = 1; j <= k; j++) s += jointOpen(j);
  return s;
}
let openAll = 0;
let openStamp = -1e9;

/** Laid plates: progress 0..1 of plate k going from the stack to the tower. */
export const laid = (k: number) => clamp01((sl.rise - k) / 2.3);

/** The stack's height above its closed place at the plate now leaving it (stone units): so it can ride over the tower. */
export function stackFoot(rise: number): number {
  const k = Math.max(0, Math.min(SLICE_COUNT - 1, rise + 0.6));
  const a = slices[Math.floor(k)];
  const b = slices[Math.min(SLICE_COUNT - 1, Math.floor(k) + 1)];
  if (!a) return 0;
  const f = k - Math.floor(k);
  return lerp(a.cy, b.cy, f) + sl.gap * (k - (SLICE_COUNT - 1) / 2);
}

/** Fill `out` with slice `i`'s world pose. Allocation-free. Also sets `sfx`. */
export function sliceTarget(i: number, out: Pose): void {
  const p = slices[i];
  const k = p.k;
  if (openStamp !== sl.open) {
    openStamp = sl.open;
    openAll = opened(SLICE_COUNT - 1);
  }
  /* the stack */
  const off = opened(k);
  const jo = Math.max(jointOpen(k), jointOpen(k + 1));
  let y = sl.y + p.cy + sl.gap * (off - openAll / 2);
  let rot = sl.yaw + sl.fan * (k - (SLICE_COUNT - 1) / 2) * jo;
  let w = 1;
  let h = 1;
  let ax = 1; // how much of its own offset from the axis (the crown leans a hair)
  let wob = 0;
  /* the tower */
  const m = laid(k);
  sfx.seat = m;
  sfx.done = 0;
  sfx.pass = 0;
  sfx.trail = 0;
  if (m > 0) {
    const e = easeLock(m);
    const g = clamp01(e);
    if (p.inTower) {
      const mid = (k - (TOWER_LO + TOWER_HI) / 2) / (TOWER_N / 2);
      const tw = (TOWER_R * (1 - 0.13 * mid * mid)) / p.r;
      const ty = towerY(k);
      // The light sinks past it: it turns a notch behind the light.
      const dy = (ty - sl.lightY) / PITCH;
      sfx.done = easeLock(clamp01((dy + 0.2) / 1.7));
      sfx.pass = Math.exp(-dy * dy * 0.22);
      sfx.trail = dy > 0 ? Math.min(1, dy / 1.2) * Math.exp(-dy / 7) : 0;
      const trot = sl.towerYaw + TOWER_TWIST * (k - (TOWER_LO + TOWER_HI) / 2) + NOTCH * sfx.done + sl.wind[k];
      y = lerp(y, ty, e);
      // It screws home: most of a quarter turn as it drops into place.
      rot = lerp(rot, trot, g) - (1 - g) * g * 2.6;
      w = Math.exp(lerp(0, Math.log(tw), g));
      h = lerp(1, TOWER_K, g);
      wob = Math.sin(Math.PI * clamp01(m)) * 0.16;
      ax = 1 - g;
    } else {
      // The tips' plates go into the light.
      const g2 = easeInOutCubic(m);
      y = lerp(y, sl.y + STONE.centerY, g2);
      w = h = Math.max(0.0005, 1 - g2);
      rot -= 2 * g2;
    }
  }
  /* closed, colossal */
  if (sl.fall > 0) {
    // From the top down: the plates the lens has passed close first; the
    // crown's own tip only once the lens is under it.
    const d = 0.42 * (1 - k / (SLICE_COUNT - 1));
    const c = k > TOWER_HI ? glide(sl.lid) : k === 0 ? glide(sl.point) : glide(clamp01((sl.fall - d) / 0.58));
    if (c > 0) {
      const still = -190 * DEG + sl.turn + TOWER_TWIST * (k - (TOWER_LO + TOWER_HI) / 2) + NOTCH;
      const q = Math.PI / 2;
      // (A square: the nearest quarter is home, and one more for the turn of it.)
      let goal = sl.colYaw + (Math.round((still - sl.colYaw) / q) + 1) * q;
      if (sl.star > 0) {
        // The star: a wave from the crown down, each plate locking home.
        const e = easeLock(clamp01((sl.star - 0.5 * (1 - k / (SLICE_COUNT - 1))) / 0.5));
        goal += (k % 2 ? 1 : -1) * 22.5 * DEG * e;
      }
      goal += sl.wind[k];
      const home = sl.colY + COL_K * p.cy + (k >= SLIT_K ? 0.5 : -0.5) * sl.slit;
      // (The tips' plates, gone into the light, open again in their own places.)
      y = p.inTower ? lerp(y, home, c) : home;
      rot = lerp(rot, goal, c);
      w = p.inTower ? Math.exp(lerp(Math.log(w), Math.log(COL_K), c)) : COL_K * c + 0.0005;
      h = p.inTower ? lerp(h, COL_K, c) : COL_K * c + 0.0005;
      ax = c;
    }
  }
  const cs = Math.cos(rot);
  const sn = Math.sin(rot);
  out.pos.set((cs * p.cx + sn * p.cz) * w * ax + sl.bendX[k], y, (-sn * p.cx + cs * p.cz) * w * ax + sl.bendZ[k]);
  out.quat.setFromAxisAngle(Y, rot);
  // Drawn aside, a plate leans with the line it is on (the well is a tube, not a deck of cards).
  const kb = Math.min(SLICE_COUNT - 1, k + 1);
  const ka = Math.max(0, k - 1);
  const lx = (sl.bendX[kb] - sl.bendX[ka]) / ((kb - ka) * PITCH);
  const lz = (sl.bendZ[kb] - sl.bendZ[ka]) / ((kb - ka) * PITCH);
  if (Math.abs(lx) + Math.abs(lz) > 1e-5) {
    _q.setFromUnitVectors(Y, _v.set(lx, 1, lz).normalize());
    out.quat.premultiply(_q);
  }
  if (wob > 1e-4) {
    _q.setFromAxisAngle(_v.set(Math.cos(k * 2.4), 0, Math.sin(k * 2.4)), wob);
    out.quat.premultiply(_q);
  }
  out.scale.set(w, h, w);
}

/* ------------------------------------------------------------------------ */
/* The shards and the core                                                   */
/* ------------------------------------------------------------------------ */

function coreTarget(F: Formation, ctx: FormationCtx, out: Pose) {
  if (F === "F7") {
    // The heart of the colossus.
    _v.copy(stoneMid).multiplyScalar(ctx.K).applyQuaternion(ctx.stoneQuat);
    out.pos.copy(ctx.home).add(_v);
    out.quat.setFromAxisAngle(Y, ctx.coreSpin).premultiply(ctx.stoneQuat);
    out.scale.setScalar(HEART_IN * ctx.K);
    return;
  }
  // Inside the stone, turning with it; laid bare by the burst.
  _v.copy(stoneMid).multiplyScalar(ctx.K).applyQuaternion(ctx.stoneQuat);
  out.pos.copy(ctx.home).add(_v);
  out.pos.y += ctx.lift;
  out.quat.copy(ctx.stoneQuat);
  out.scale.setScalar((F === "F1" ? 0.62 : F === "F4" ? 0.4 : CORE_SCALE) * ctx.K);
}

/** Fill `out` with fragment `f`'s world pose in formation `F` (shards and the core). Allocation-free. */
export function fragTarget(F: Formation, f: FragInfo, ctx: FormationCtx, out: Pose): void {
  out.scale.set(1, 1, 1);
  if (f.index === CORE) {
    coreTarget(F, ctx, out);
    return;
  }
  const p = prep[f.index];
  switch (F) {
    case "F0": {
      _v.copy(f.centroid).addScaledVector(f.out, ctx.gap).multiplyScalar(ctx.K).applyQuaternion(ctx.stoneQuat);
      out.pos.copy(ctx.home).add(_v);
      out.pos.y += ctx.lift;
      out.quat.copy(ctx.stoneQuat);
      out.scale.setScalar(ctx.K);
      return;
    }
    case "F1": {
      // In slow motion the burst never stops: every piece keeps drifting out
      // along its line and tumbling on, however slowly you scroll.
      const t = ctx.burstT;
      _v.copy(p.burst).multiplyScalar(1 + 0.42 * t).add(f.centroid).applyQuaternion(ctx.stoneQuat);
      out.pos.copy(ctx.home).add(_v);
      out.pos.y += ctx.lift;
      out.quat.copy(ctx.stoneQuat).multiply(p.spin);
      if (t > 0) {
        _q.setFromAxisAngle(p.tumble, (0.9 + 1.3 * p.rand) * t);
        out.quat.multiply(_q);
      }
      return;
    }
    case "F4": {
      _v.copy(f.centroid).multiplyScalar(ctx.K).applyQuaternion(ctx.stoneQuat).add(ctx.home);
      _v.y += ctx.lift;
      out.pos.copy(ctx.lockC).addScaledVector(_v.sub(ctx.lockC), p.lockK);
      out.quat.copy(ctx.stoneQuat);
      out.scale.setScalar(ctx.K * p.lockK);
      return;
    }
    default: {
      // F7: whole, colossal.
      _v.copy(f.centroid).multiplyScalar(ctx.K).applyQuaternion(ctx.stoneQuat).add(ctx.home);
      out.pos.copy(_v);
      out.quat.copy(ctx.stoneQuat);
      out.scale.setScalar(ctx.K);
    }
  }
}

/** True for the fragments that are plates. */
export const isSlice = (i: number) => i >= SLICE0;

/**
 * Blend two world poses along a quadratic Bézier arc whose control point is
 * pushed along the fragment's burst direction — pieces swing out and around
 * rather than sliding in straight lines.
 */
export function blendPose(a: Pose, b: Pose, t: number, dir: THREE.Vector3, arc: number, out: Pose): void {
  const u = 1 - t;
  const dist = _v2.subVectors(b.pos, a.pos).length();
  const cx = (a.pos.x + b.pos.x) * 0.5 + dir.x * arc * dist;
  const cy = (a.pos.y + b.pos.y) * 0.5 + dir.y * arc * dist;
  const cz = (a.pos.z + b.pos.z) * 0.5 + dir.z * arc * dist;
  out.pos.set(
    u * u * a.pos.x + 2 * u * t * cx + t * t * b.pos.x,
    u * u * a.pos.y + 2 * u * t * cy + t * t * b.pos.y,
    u * u * a.pos.z + 2 * u * t * cz + t * t * b.pos.z
  );
  _q2.copy(a.quat);
  out.quat.copy(_q2).slerp(b.quat, t);
  out.scale.copy(a.scale).lerp(b.scale, t);
}

/** Compose T·R·S into `m` for a plate (its width and thickness are its own axes'). */
export function sliceMatrix(p: Pose, m: THREE.Matrix4): THREE.Matrix4 {
  return m.compose(p.pos, p.quat, p.scale);
}

const _S = new THREE.Matrix4();
const _R = new THREE.Matrix4();

/** Compose T·S·R into `m` for the shards and the core (uniform scales only). */
export function poseMatrix(p: Pose, m: THREE.Matrix4): THREE.Matrix4 {
  _R.makeRotationFromQuaternion(p.quat);
  _S.makeScale(p.scale.x, p.scale.y, p.scale.z);
  m.multiplyMatrices(_S, _R);
  m.elements[12] = p.pos.x;
  m.elements[13] = p.pos.y;
  m.elements[14] = p.pos.z;
  return m;
}
