import * as THREE from "three";
import { BODY, Figure } from "./figure";

/**
 * THE PEOPLE'S POSES. A pose is data: where the figure stands and faces,
 * the angles of its body, where its hands and feet go (and how they turn),
 * and what it looks at. Poses are made by the beats of the story (turning the
 * wheel, letting go of it, standing, walking) as pure functions of the film's
 * clock and real time (breath, small life), blended across each change of
 * beat, then put on a figure (two-bone IK for the limbs).
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
type E3 = [number, number, number];
export type End = { p: THREE.Vector3; pole: THREE.Vector3; q: THREE.Quaternion | null };
export type Pose = {
  root: THREE.Vector3;
  yaw: number;
  hip: THREE.Vector3;
  hipR: E3;
  spine: E3;
  chest: E3;
  neck: E3;
  head: E3;
  look: THREE.Vector3 | null;
  lookK: number;
  hands: [End, End];
  feet: [End, End];
  visible: number;
  /** How closed the hands are. */
  grip: number;
};

export function newPose(): Pose {
  const end = (): End => ({ p: new THREE.Vector3(), pole: V(0, 0, 1), q: null });
  return {
    root: new THREE.Vector3(),
    yaw: 0,
    hip: V(0, BODY.hip, 0),
    hipR: [0, 0, 0],
    spine: [0, 0, 0],
    chest: [0, 0, 0],
    neck: [0, 0, 0],
    head: [0, 0, 0],
    look: null,
    lookK: 0,
    hands: [end(), end()],
    feet: [end(), end()],
    visible: 1,
    grip: 0,
  };
}

const lerpE = (a: E3, b: E3, k: number, o: E3): E3 => {
  o[0] = a[0] + (b[0] - a[0]) * k;
  o[1] = a[1] + (b[1] - a[1]) * k;
  o[2] = a[2] + (b[2] - a[2]) * k;
  return o;
};
const wrapPi = (x: number) => x - Math.PI * 2 * Math.round(x / (Math.PI * 2));

/** Blend two poses (k = 0 → a, 1 → b) into out. */
export function blend(a: Pose, b: Pose, k: number, out: Pose): Pose {
  if (k <= 0) return copyPose(a, out);
  if (k >= 1) return copyPose(b, out);
  out.root.lerpVectors(a.root, b.root, k);
  out.yaw = a.yaw + wrapPi(b.yaw - a.yaw) * k;
  out.hip.lerpVectors(a.hip, b.hip, k);
  lerpE(a.hipR, b.hipR, k, out.hipR);
  lerpE(a.spine, b.spine, k, out.spine);
  lerpE(a.chest, b.chest, k, out.chest);
  lerpE(a.neck, b.neck, k, out.neck);
  lerpE(a.head, b.head, k, out.head);
  if (a.look && b.look) {
    out.look = (out.look ?? new THREE.Vector3()).lerpVectors(a.look, b.look, k);
    out.lookK = a.lookK + (b.lookK - a.lookK) * k;
  } else if (a.look || b.look) {
    out.look = (out.look ?? new THREE.Vector3()).copy((a.look ?? b.look)!);
    out.lookK = a.look ? a.lookK * (1 - k) : b.lookK * k;
  } else out.look = null;
  for (const key of ["hands", "feet"] as const)
    for (let i = 0; i < 2; i++) {
      const A = a[key][i];
      const B = b[key][i];
      const O = out[key][i];
      O.p.lerpVectors(A.p, B.p, k);
      O.pole.lerpVectors(A.pole, B.pole, k);
      if (A.q && B.q) O.q = (O.q ?? new THREE.Quaternion()).slerpQuaternions(A.q, B.q, k);
      else O.q = A.q ?? B.q ? (O.q ?? new THREE.Quaternion()).copy((k < 0.5 ? A.q ?? B.q : B.q ?? A.q)!) : null;
    }
  out.visible = a.visible + (b.visible - a.visible) * k;
  out.grip = a.grip + (b.grip - a.grip) * k;
  return out;
}

export function copyPose(a: Pose, o: Pose): Pose {
  o.root.copy(a.root);
  o.yaw = a.yaw;
  o.hip.copy(a.hip);
  lerpE(a.hipR, a.hipR, 0, o.hipR);
  lerpE(a.spine, a.spine, 0, o.spine);
  lerpE(a.chest, a.chest, 0, o.chest);
  lerpE(a.neck, a.neck, 0, o.neck);
  lerpE(a.head, a.head, 0, o.head);
  o.look = a.look ? (o.look ?? new THREE.Vector3()).copy(a.look) : null;
  o.lookK = a.lookK;
  for (const key of ["hands", "feet"] as const)
    for (let i = 0; i < 2; i++) {
      o[key][i].p.copy(a[key][i].p);
      o[key][i].pole.copy(a[key][i].pole);
      o[key][i].q = a[key][i].q ? (o[key][i].q ?? new THREE.Quaternion()).copy(a[key][i].q!) : null;
    }
  o.visible = a.visible;
  o.grip = a.grip;
  return o;
}

/** Put a pose on a figure. */
export function apply(fig: Figure, p: Pose) {
  fig.root.visible = p.visible > 0.01;
  if (!fig.root.visible) return;
  fig.grip = p.grip;
  fig.rest();
  fig.place(p.root.x, p.root.y, p.root.z, p.yaw);
  fig.body(p.hipR[0], p.hipR[1], p.hipR[2], p.spine, p.chest, p.neck, p.head, p.hip);
  fig.root.updateMatrixWorld(true);
  for (let i = 0; i < 2; i++) fig.reach(fig.legs[i], p.feet[i].p, p.feet[i].pole, p.feet[i].q);
  for (let i = 0; i < 2; i++) fig.reach(fig.arms[i], p.hands[i].p, p.hands[i].pole, p.hands[i].q);
  if (p.look) fig.look(p.look, p.lookK);
  fig.skin();
}

/* ------------------------------------------------------------------ */
/* Helpers in a person's own frame (+Z forward, +X their left)          */
/* ------------------------------------------------------------------ */

export function frame(root: THREE.Vector3, yaw: number) {
  const c = Math.cos(yaw);
  const s = Math.sin(yaw);
  return {
    p: (x: number, y: number, z: number, out = new THREE.Vector3()) => out.set(root.x + x * c + z * s, root.y + y, root.z - x * s + z * c),
    /** A unit direction in the frame. */
    d: (x: number, y: number, z: number, out = new THREE.Vector3()) => out.set(x * c + z * s, y, -x * s + z * c).normalize(),
    /** An offset in the frame (not normalised). */
    o: (x: number, y: number, z: number, out = new THREE.Vector3()) => out.set(x * c + z * s, y, -x * s + z * c),
    q: (rx: number, ry: number, rz: number, out = new THREE.Quaternion()) => out.setFromEuler(new THREE.Euler(rx, ry + yaw, rz, "YXZ")),
  };
}

/** Slow breath: 0..1, about 15 a minute. */
const breath = (t: number) => 0.5 + 0.5 * Math.sin(t * 1.6);
/** A smooth noise in time (a few sines), roughly -1..1. */
export const wob = (t: number, seed = 0) => (Math.sin(t * 0.73 + seed * 1.7) * 0.55 + Math.sin(t * 1.31 + seed * 3.1) * 0.3 + Math.sin(t * 2.17 + seed * 0.4) * 0.15);

/** STANDING, arms at rest. */
export function stand(o: Pose, at: THREE.Vector3, yaw: number, t: number, look: THREE.Vector3 | null = null) {
  const F = frame(at, yaw);
  o.root.copy(at);
  o.yaw = yaw;
  const br = breath(t);
  const sway = wob(t * 0.4, 7) * 0.012;
  o.hip.set(sway, BODY.hip - 0.006, 0);
  o.hipR = [0.02, 0, sway * 0.6];
  o.spine = [-0.02, 0, -sway * 0.4];
  o.chest = [-0.02 - br * 0.01, 0, 0];
  o.neck = [0.04, 0, 0];
  o.head = [0.05, 0, 0];
  o.look = look ? look.clone() : null;
  o.lookK = look ? 0.8 : 0;
  for (let i = 0; i < 2; i++) {
    const sg = i === 0 ? 1 : -1;
    o.hands[i].p.copy(F.p(sg * 0.235 + sway, BODY.hip - 0.12, 0.03));
    o.hands[i].pole.copy(F.d(sg * 0.3, 0, -1));
    o.hands[i].q = Figure.handQ(F.d(0, -1, 0.05), F.d(-sg, 0, 0), o.hands[i].q ?? new THREE.Quaternion());
    o.feet[i].p.copy(F.p(sg * 0.105, 0.075, i === 0 ? 0.02 : -0.03));
    o.feet[i].pole.copy(F.d(sg * 0.1, 0, 1));
    o.feet[i].q = Figure.footQ(F.d(sg * 0.16, 0, 1), o.feet[i].q ?? new THREE.Quaternion());
  }
  o.visible = 1;
  o.grip = 0.08;
  return o;
}

/**
 * WALKING along a path (world points on the floor) at `s` metres along it.
 * Each foot is planted where it lands and stays there while the body passes
 * over it, then swings to its next mark: no sliding. The hips bob and sway,
 * the arms swing against the legs.
 */
export function walk(o: Pose, path: THREE.Vector3[], s: number, t: number, floor = 0, look: THREE.Vector3 | null = null, floorAt?: (x: number, z: number) => number) {
  const L = 0.66;
  // The ground under a point (a step up onto a deck, a threshold), or one level.
  const fl = (x: number, z: number) => (floorAt ? floorAt(x, z) : floor);
  const total = pathLength(path);
  const ss = Math.max(0, Math.min(total, s));
  const at = pointAt(path, ss);
  const ahead = pointAt(path, Math.min(total, ss + 0.4));
  const behind = pointAt(path, Math.max(0, ss - 0.4));
  const dir = ahead.clone().sub(behind);
  dir.y = 0;
  if (dir.lengthSq() < 1e-6) dir.set(0, 0, 1);
  dir.normalize();
  const yaw = Math.atan2(dir.x, dir.z);
  const moving = Math.min(1, ss / 0.4, (total - ss) / 0.4);
  stand(o, V(at.x, fl(at.x, at.z), at.z), yaw, t, look);
  const side = V(dir.z, 0, -dir.x);
  const phase = ss / (2 * L);
  for (let i = 0; i < 2; i++) {
    const off = i === 0 ? 0 : 0.5;
    const c = phase - off;
    const n = Math.floor(c);
    const f = c - n;
    const stance = 0.6;
    const land = (m: number) => {
      const sp = Math.max(0, Math.min(total, (m + off) * 2 * L + L * 0.3));
      const p = pointAt(path, sp);
      return V(p.x, 0, p.z).addScaledVector(side, (i === 0 ? 1 : -1) * 0.1);
    };
    let p: THREE.Vector3;
    let lift = 0;
    if (f < stance) p = land(n);
    else {
      const u = (f - stance) / (1 - stance);
      const e = u * u * (3 - 2 * u);
      p = land(n).lerp(land(n + 1), e);
      lift = Math.sin(u * Math.PI) * 0.12;
    }
    // Standing still at either end: both feet beside each other.
    const restP = V(at.x, 0, at.z).addScaledVector(side, (i === 0 ? 1 : -1) * 0.105);
    p.lerp(restP, 1 - moving);
    p.y = fl(p.x, p.z) + 0.075 + lift * moving;
    o.feet[i].p.copy(p);
    o.feet[i].pole.copy(dir);
    o.feet[i].q = Figure.footQ(dir, o.feet[i].q ?? new THREE.Quaternion());
    // Arms swing against the legs.
    const swing = Math.sin((phase - off) * Math.PI * 2) * 0.2 * moving;
    o.hands[1 - i].p.addScaledVector(dir, swing);
  }
  // The body: down at double support, up over each foot; a little sway.
  const bob = (Math.cos(phase * Math.PI * 4) * 0.5 + 0.5) * 0.035 * moving;
  o.hip.y = BODY.hip - 0.04 - bob + 0.02 * (1 - moving);
  o.hip.x += Math.sin(phase * Math.PI * 2) * 0.02 * moving;
  o.hipR[1] += Math.sin(phase * Math.PI * 2) * 0.1 * moving;
  o.chest[1] -= Math.sin(phase * Math.PI * 2) * 0.12 * moving;
  o.spine[0] += 0.04 * moving;
  return o;
}

export function pathLength(path: THREE.Vector3[]) {
  let L = 0;
  for (let i = 1; i < path.length; i++) L += Math.hypot(path[i].x - path[i - 1].x, path[i].z - path[i - 1].z);
  return L;
}
export function pointAt(path: THREE.Vector3[], s: number) {
  let acc = 0;
  for (let i = 1; i < path.length; i++) {
    const d = Math.hypot(path[i].x - path[i - 1].x, path[i].z - path[i - 1].z);
    if (s <= acc + d) return path[i - 1].clone().lerp(path[i], d > 0 ? (s - acc) / d : 0);
    acc += d;
  }
  return path[path.length - 1].clone();
}

/** The great wheel: its middle, how far out its bars are, and how many. */
export const WHEEL = { x: 21.12, y: 2.28, z: 2.72, r: 2.92, n: 20 };

/**
 * TURNING THE WHEEL. It is half as tall again as the person at it, who stands
 * at its rim (facing -x), takes a bar with one hand as it comes over, leans
 * their weight on it all the way down, and reaches up with the other for the
 * next. `a` is how far the wheel has turned (it comes down on this side).
 */
export function haul(o: Pose, at: THREE.Vector3, a: number, t: number, tired: number) {
  const yaw = -Math.PI / 2;
  const F = frame(at, yaw);
  o.root.copy(at);
  o.yaw = yaw;
  const step = (Math.PI * 2) / WHEEL.n;
  // Each hand has every other bar: two bars' turn from one catch to the next.
  const from = 0.0;
  const hold = 0.58;
  let lean = 0;
  let low = 0;
  let twist = 0;
  for (let i = 0; i < 2; i++) {
    const c = a / (2 * step) + (i ? 0.5 : 0);
    const f = c - Math.floor(c);
    const bar = (ang: number, out: THREE.Vector3) => out.set(WHEEL.x + WHEEL.r * Math.cos(ang), WHEEL.y + WHEEL.r * Math.sin(ang), WHEEL.z + (i === 0 ? 0.17 : -0.17));
    const p = _h;
    let up: number;
    if (f < hold) {
      const ang = from - f * 2 * step;
      bar(ang, p);
      up = 1 - f / hold;
      const k = Math.sin((f / hold) * Math.PI);
      lean += k * 0.6;
      low += (f / hold) * k;
      twist += (i ? -1 : 1) * (0.5 - f / hold) * 0.5;
    } else {
      // Let go, back past the shoulder, up to the next one.
      const u = (f - hold) / (1 - hold);
      const e = u * u * (3 - 2 * u);
      bar(from - hold * 2 * step, _h1);
      bar(from + (1 - f) * 2 * step, _h2);
      p.lerpVectors(_h1, _h2, e);
      p.x += Math.sin(u * Math.PI) * 0.2;
      p.y += Math.sin(u * Math.PI) * 0.05;
      up = e;
    }
    // Fingers over the bar; the wrist goes with the arm.
    const ang = -0.75 + up * 1.35;
    const fx = -Math.cos(ang);
    const fy = Math.sin(ang);
    const fing = _h1.set(fx, fy, 0);
    const palm = _h2.set(-fy, fx, 0);
    o.hands[i].q = Figure.handQ(fing, palm, o.hands[i].q ?? new THREE.Quaternion());
    fing.set(fx, fy, 0);
    palm.set(-fy, fx, 0);
    o.hands[i].p.copy(p).addScaledVector(fing, -0.088).addScaledVector(palm, -0.034);
    o.hands[i].pole.copy(F.d(i === 0 ? 0.7 : -0.7, -0.8, -0.25));
  }
  const br = 0.5 + 0.5 * Math.sin(t * 2.1);
  o.hip.set(0.015 * wob(t, 3), BODY.hip - 0.055 - low * 0.07, -0.02 + lean * 0.05);
  o.hipR = [0.1 + lean * 0.1 + low * 0.1 + tired * 0.04, twist * 0.12, 0];
  o.spine = [0.06 + lean * 0.06 + low * 0.14 + tired * 0.05, twist * 0.16, 0];
  o.chest = [0.02 + low * 0.12 + br * 0.015, twist * 0.22, 0];
  o.neck = [-0.06 + tired * 0.16 + low * 0.05, -twist * 0.2, 0];
  o.head = [-0.08 + tired * 0.24, -twist * 0.2 + 0.05 * wob(t * 0.5, 4), 0];
  o.look = null;
  o.lookK = 0;
  for (let i = 0; i < 2; i++) {
    const sg = i === 0 ? 1 : -1;
    // Braced: one foot forward, against the pull.
    o.feet[i].p.copy(F.p(sg * 0.13, 0.073, i === 0 ? 0.2 : -0.3));
    o.feet[i].pole.copy(F.d(sg * 0.15, 0.1, 1));
    o.feet[i].q = Figure.footQ(F.d(sg * 0.25, 0, 1), o.feet[i].q ?? new THREE.Quaternion());
  }
  o.visible = 1;
  o.grip = 0.86;
  return o;
}
const _h = new THREE.Vector3();
const _h1 = new THREE.Vector3();
const _h2 = new THREE.Vector3();
