import * as THREE from "three";
import { smooth } from "./ease";

/**
 * THE LINE: where everything in the factory stands (metres; x runs along the
 * line, left to right, +z is toward the camera, y is up). One business is one
 * line; a job is a tile that travels it, standing up in a shoe and leaning
 * back a little so its face can be read. The old line is four belts with gaps
 * between them. The new one is a single loop in the same place.
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

/** A tile: a job ticket in glazed porcelain. */
export const TILE = { w: 0.64, h: 0.44, t: 0.05, r: 0.05 };
/** How far a tile leans back as it travels, and as it lies on a stamp's bed (radians from upright). */
export const LEAN = 0.24;
export const BED_LEAN = 0.86;

export const X = {
  start: -16,
  gate: 7,
  /** Where the queue's head waits. */
  head: 6.12,
  /** The end of the climb over the in-tray. */
  lip: 15.1,
  tray: 17,
  /** The slot under the tray, where the next belt starts. */
  out: 18.25,
  wheel: 24.9,
  beds: [29, 33, 37] as const,
  last: 38.3,
  end: 43.4,
  heap: 45.1,
};
export const Z = { wheel: 2.7, owner: 3.1 };

export const BELT = 1.0;
/** A tile's foot rides this far over the belt. */
export const SHOE = 0.05;

export const beltA = (x: number) => BELT + 1.7 * smooth((-5 - x) / 9) + 2.15 * smooth((x - 9) / 5.6);
export const beltB = (x: number) => 0.5 + (BELT - 0.5) * smooth((x - X.out) / 2.6);
export const beltC = (x: number) => BELT + 1.25 * smooth((x - 38.9) / 4.1);
export function beltY(x: number) {
  return x < 16 ? beltA(x) : x < 28 ? beltB(x) : beltC(x);
}

/** The tray's floor (the first tile lies on it). */
export const TRAY = V(X.tray, 0.5, 0);
/** A stamp's bed: the middle of the tile that lies on it. */
export const bedAt = (i: number, out = new THREE.Vector3()) => out.set(X.beds[i], 1.3, 0.02);

const _e = new THREE.Euler();
const _q = new THREE.Quaternion();
const X_AXIS = V(1, 0, 0);
const Y_AXIS = V(0, 1, 0);

/** A tile's turn: `ax` about its long edge (0 upright, -π/2 on its back, face up), then `yaw` about the vertical. */
export function turn(ax: number, yaw: number, out: THREE.Quaternion) {
  return out.setFromAxisAngle(Y_AXIS, yaw).multiply(_q.setFromAxisAngle(X_AXIS, ax));
}

export type Pose = { p: THREE.Vector3; q: THREE.Quaternion };
export const newPose = (): Pose => ({ p: new THREE.Vector3(), q: new THREE.Quaternion() });

/** Standing on a belt at x, leaning back by `lean`. */
export function onBelt(x: number, y: number, lean: number, out: Pose, z = 0) {
  turn(-lean, 0, out.q);
  out.p.set(x, y + SHOE + (TILE.h / 2) * Math.cos(lean), z + 0.05 - (TILE.h / 2) * Math.sin(lean));
  return out;
}

/* ---- the new line: one loop ------------------------------------------------- */

/** The loop: along the front, round the end, back above and behind, round again to the start. */
export const RING = { x0: -8, x1: 41, z: -5.4, y0: 1.02, y1: 2.5 };
const Rr = -RING.z / 2;
const STRAIGHT = RING.x1 - RING.x0;
const ARC = Math.PI * Rr;
export const RING_LEN = 2 * STRAIGHT + 2 * ARC;
/** Where along the loop a point x on the front straight is. */
export const ringS = (x: number) => x - RING.x0;

/** A point on the loop `s` metres along it (wraps), and the way it runs there. */
export function ringAt(s: number, p: THREE.Vector3, dir?: THREE.Vector3) {
  s = ((s % RING_LEN) + RING_LEN) % RING_LEN;
  if (s < STRAIGHT) {
    p.set(RING.x0 + s, RING.y0, 0);
    dir?.set(1, 0, 0);
  } else if (s < STRAIGHT + ARC) {
    const k = (s - STRAIGHT) / ARC;
    const a = k * Math.PI;
    p.set(RING.x1 + Rr * Math.sin(a), RING.y0 + (RING.y1 - RING.y0) * smooth(k), -Rr + Rr * Math.cos(a));
    dir?.set(Math.cos(a), 0, -Math.sin(a));
  } else if (s < 2 * STRAIGHT + ARC) {
    p.set(RING.x1 - (s - STRAIGHT - ARC), RING.y1, RING.z);
    dir?.set(-1, 0, 0);
  } else {
    const k = (s - 2 * STRAIGHT - ARC) / ARC;
    const a = k * Math.PI;
    p.set(RING.x0 - Rr * Math.sin(a), RING.y1 + (RING.y0 - RING.y1) * smooth(k), -Rr - Rr * Math.cos(a));
    dir?.set(-Math.cos(a), 0, Math.sin(a));
  }
  return p;
}

/** A tile on the loop: it always shows its face to the front, and floats a finger over the rail. */
export function onRing(s: number, lean: number, out: Pose, lift = 0) {
  ringAt(s, out.p);
  const L = ((s % RING_LEN) + RING_LEN) % RING_LEN;
  // Round the two ends it turns a little into the bend.
  const k1 = L > STRAIGHT && L < STRAIGHT + ARC ? (L - STRAIGHT) / ARC : 0;
  const k2 = L > 2 * STRAIGHT + ARC ? (L - 2 * STRAIGHT - ARC) / ARC : 0;
  turn(-lean, 0.75 * Math.sin(k1 * Math.PI) - 0.75 * Math.sin(k2 * Math.PI), out.q);
  out.p.y += 0.085 + lift + (TILE.h / 2) * Math.cos(lean);
  out.p.z += 0.05 - (TILE.h / 2) * Math.sin(lean);
  return out;
}

/* ---- the light: pools under the old factory's lamps -------------------------- */

/** How high the lamps hang (their rims). */
export const LAMP_Y = 10.5;
/** The lamps: where each hangs, how wide its pool is on the ground, and how bright. */
export const LAMPS: { x: number; z: number; r: number; k: number }[] = [
  { x: -3.0, z: 1.2, r: 4.6, k: 0.8 },
  { x: 5.0, z: 1.8, r: 4.6, k: 1 },
  { x: 11.6, z: 1.0, r: 3.8, k: 0.85 },
  { x: 17.0, z: 1.4, r: 4.2, k: 1.1 },
  { x: 24.6, z: 3.2, r: 4.0, k: 1.15 },
  { x: 29, z: 1.8, r: 3.3, k: 1.15 },
  { x: 33, z: 1.8, r: 3.3, k: 1.15 },
  { x: 37, z: 1.8, r: 3.3, k: 1.15 },
  { x: 44.4, z: 1.4, r: 4.4, k: 1 },
];

export { _e };
/** A small deterministic random (0..1) from a number. */
export const rnd = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};
