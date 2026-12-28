import * as THREE from "three";
import { tablet, shared } from "./model";
import { hook } from "./mats";
import { ATLAS, Board, FORM_LEN, JOBS, T, drawAtlas, drawSam, type SamFace } from "./faces";
import { B, bedAt, headAt, samB, samBed, samC, samRing, samX, spacingAt } from "./script";
import { BED_LEAN, LEAN, RING_LEN, TILE, TRAY, X, beltA, beltB, beltC, beltY, newPose, onBelt, onRing, ringS, rnd, turn, type Pose } from "./line";
import { clamp01, lerp, range, settle, smooth, smoother } from "./ease";
import { topAt, STORM } from "./sea";

/**
 * THE JOBS: every tile is one customer's job. A hundred of them come down the
 * line with Sam's; the film loses them where a business does (at the page, in
 * the inbox, at the desk, after the job), and every number on screen is a
 * count of tiles that fell. Where a tile is, is a function of the film's
 * clock; the falls themselves run in real time once they start (and run back
 * if you do), so a tile always drops the way a tile drops.
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const N = 100;
const SAM = 3;
/** Those ahead of Sam at the stamps and on the last belt. (The ones lost before them are the sea: sea.ts.) */
const OLD = 7;
const USERS = 10;
/** The rest of the night's email: it lands on the same pile. */
const MAIL = 81;
const TOTAL = N + OLD + USERS + MAIL;
export const RING_N = 95;

export type Leak = "website" | "inbox" | "admin" | "followup";
export type JobEvent = { type: "lost" | "kept" | "node" | "drop" | "land"; pos: THREE.Vector3; user?: boolean; soft?: boolean };

/** Something that starts at a point of the film and then takes its own time. */
class Prog {
  readonly u: Float32Array;
  constructor(n: number) {
    this.u = new Float32Array(n);
  }
  /** `on`: it has started. Returns true the moment it starts. */
  step(i: number, on: boolean, dur: number, dt: number, snap: number | null) {
    const was = this.u[i];
    if (snap !== null) this.u[i] = snap;
    else if (on) this.u[i] = Math.min(1, was + dt / dur);
    else this.u[i] = Math.max(0, was - dt / (dur * 0.6));
    return on && was === 0 && this.u[i] > 0;
  }
}

/* ---- falling ------------------------------------------------------------------ */

const _q = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const _a = newPose();

/** Where a fallen tile lies: flat, face up (or not), any way round. */
type Rest = { x: number; y: number; z: number; yaw: number; tilt: number; roll: number; down: boolean };
function restPose(r: Rest, out: Pose) {
  out.p.set(r.x, r.y + TILE.t / 2 + 0.002, r.z);
  turn(r.down ? Math.PI / 2 : -Math.PI / 2, r.yaw, out.q);
  _q2.setFromEuler(_e.set(r.tilt, 0, r.roll));
  out.q.premultiply(_q2);
  return out;
}
const _e = new THREE.Euler();

/**
 * Off the front of a belt: it tips over its foot, drops tumbling forward,
 * lands on an edge, slaps flat and rocks still. `u` runs 0..1 over the fall.
 */
function fallOff(from: Pose, rest: Rest, u: number, out: Pose, turns = 0) {
  restPose(rest, _a);
  if (u >= 1) {
    out.p.copy(_a.p);
    out.q.copy(_a.q);
    return out;
  }
  // The tip: about the foot's front edge, slow then fast.
  const tip = Math.pow(clamp01(u / 0.36), 2.4);
  const fly = clamp01((u - 0.36) / 0.36);
  const rock = clamp01((u - 0.72) / 0.28);
  const lean0 = -LEAN;
  const a1 = 1.15;
  const target = (rest.down ? Math.PI / 2 : (3 * Math.PI) / 2) + turns * Math.PI * 2;
  const ang = u < 0.36 ? lean0 + (a1 - lean0) * tip : lerp(a1, target, Math.pow(fly, 0.92));
  const yaw = rest.yaw * smooth(clamp01((u - 0.3) / 0.42));
  turn(ang, yaw, out.q);
  // The foot, and the middle of the tile over it.
  const fy = from.p.y - (TILE.h / 2) * Math.cos(LEAN);
  const fz = from.p.z + (TILE.h / 2) * Math.sin(LEAN) + 0.03;
  const tx = from.p.x;
  const pyA = fy + (TILE.h / 2) * Math.cos(Math.min(ang, a1));
  const pzA = fz + (TILE.h / 2) * Math.sin(Math.min(ang, a1));
  if (u < 0.36) out.p.set(tx, pyA, pzA);
  else {
    const g = fly * fly;
    out.p.set(lerp(tx, rest.x, fly), lerp(pyA, _a.p.y + 0.06, g), lerp(pzA, rest.z, fly * (1.25 - 0.25 * fly)));
    if (rock > 0) {
      // A slap, a small bounce, a rattle.
      const d = Math.exp(-rock * 4.5);
      out.p.set(rest.x, _a.p.y + 0.09 * d * Math.abs(Math.cos(rock * 9)), rest.z);
      out.q.copy(_a.q);
      _q.setFromEuler(_e.set(0.32 * d * Math.cos(rock * 17), 0, 0.2 * d * Math.sin(rock * 15)));
      out.q.premultiply(_q);
    }
  }
  return out;
}

/** An arc from one pose to another, turning the short way (a claw's carry, a drop into the tray). */
function arc(a: Pose, b: Pose, k: number, up: number, out: Pose) {
  out.p.lerpVectors(a.p, b.p, k);
  out.p.y += Math.sin(k * Math.PI) * up;
  out.q.slerpQuaternions(a.q, b.q, smooth(k));
  return out;
}

/** Off the belt's end and into the inbox: over the middle first, then straight down between the rods (never through the cage). */
function dropIn(a: Pose, b: Pose, u: number, out: Pose) {
  arc(a, b, u, 0, out);
  const q = 1 - Math.pow(1 - Math.min(1, u / 0.68), 1.3);
  out.p.x = lerp(a.p.x, b.p.x, q);
  out.p.z = lerp(a.p.z, b.p.z, q);
  if (u < 1) out.p.y = lerp(a.p.y + Math.sin(u * Math.PI) * 0.3, b.p.y, Math.pow(u, 1.9));
  return out;
}

/* ---- the crowd's plan ------------------------------------------------------------ */

type Live = {
  /** Place in the queue (its x when the queue has stopped). */
  x0: number;
  tip: number;
  rest: Rest;
  /** Those that get through: how far the belt must run to bring them to the tray, their place in the pile, when they slide off it. */
  run: number;
  pile: number;
  slide: number;
  slideRest: Rest;
};

function plan() {
  const live: Live[] = [];
  // Who gives up at the gate: fifty-three of the hundred, the three before Sam among them.
  const order = Array.from({ length: N }, (_, i) => i).filter((i) => i !== SAM);
  const score = (i: number) => (i < SAM ? -1 : rnd(i * 3.7 + 1) * (i < 44 ? 0.9 : 1.1));
  const gone = new Set(order.slice().sort((a, b) => score(a) - score(b)).slice(0, 53));
  let n = 0;
  const tips = [...gone].sort((a, b) => rnd(a + 40) - rnd(b + 40));
  const tipAt = new Map(tips.map((i, k) => [i, B.tip[0] + ((k + 0.5) / 53) * (B.tip[1] - B.tip[0])]));
  for (let i = 0; i < N; i++) {
    const x0 = X.head - i * spacingAt(4);
    const t = tipAt.get(i) ?? Infinity;
    live.push({
      x0,
      tip: t,
      rest: { x: x0 + (rnd(i) - 0.5) * 0.7, y: 0, z: 2.1 + rnd(i + 7) * 1.7, yaw: (rnd(i + 5) - 0.5) * 2.4, tilt: (rnd(i + 11) - 0.5) * 0.14, roll: (rnd(i + 12) - 0.5) * 0.12, down: rnd(i + 3) < 0.22 },
      run: t === Infinity ? X.lip - x0 : Infinity,
      pile: -1,
      slide: Infinity,
      slideRest: { x: X.tray + (rnd(i + 21) - 0.5) * 2.6, y: 0, z: 2.15 + rnd(i + 23) * 1.4, yaw: (rnd(i + 24) - 0.5) * 2.6, tilt: (rnd(i + 25) - 0.5) * 0.14, roll: (rnd(i + 26) - 0.5) * 0.1, down: rnd(i + 27) < 0.2 },
    });
    if (t === Infinity) live[i].pile = n++;
  }
  return live;
}
const LIVE = plan();
const PILED = LIVE.map((l, i) => ({ l, i })).filter((x) => x.l.pile >= 0);

/** How far the first belt has run since the gate opened (Sam rides it; then it races through the night). */
function beltRun(P: number) {
  if (P < B.drop) return samX(P) - LIVE[SAM].x0;
  const d0 = X.lip - LIVE[SAM].x0;
  const d1 = X.lip - LIVE[N - 1].x0 + 0.5;
  return lerp(d0, d1, Math.pow(range(P, B.drop + 0.12, B.night[0] + 0.66), 1.1));
}
/** When the belt brings tile i to the lip. */
const ARRIVE = LIVE.map((l) => {
  if (l.run === Infinity) return Infinity;
  let a: number = B.open[0];
  let b = 7.05;
  for (let k = 0; k < 40; k++) {
    const m = (a + b) / 2;
    if (beltRun(m) < l.run - 1e-3) a = m;
    else b = m;
  }
  return b;
});

/* ---- the pile: everything that came in overnight, one on another ---- */

type Heap = { at: number; level: number; slide: number; slideRest: Rest; job: boolean };
const HEAP: Heap[] = [
  ...PILED.map((p) => ({ at: ARRIVE[p.i], level: 0, slide: Infinity, slideRest: p.l.slideRest, job: true })),
  ...Array.from({ length: MAIL }, (_, i) => ({
    // A few through the evening, most of it once the belt has run dry.
    at: lerp(B.drop + 0.3, B.night[1] + 0.02, Math.pow((i + 0.5) / MAIL, 0.62)),
    level: 0,
    slide: Infinity,
    slideRest: { x: X.tray + (rnd(i + 321) - 0.5) * 4.4, y: 0, z: 2.0 + Math.pow(rnd(i + 323), 1.4) * 3.2, yaw: (rnd(i + 324) - 0.5) * 3, tilt: (rnd(i + 325) - 0.5) * 0.2, roll: (rnd(i + 326) - 0.5) * 0.16, down: rnd(i + 327) < 0.3 },
    job: false,
  })),
];
HEAP.slice()
  .sort((a, b) => a.at - b.at)
  .forEach((h, n) => (h.level = n));
/** Its top goes over in the night: some of the enquiries with it. Never the lowest ones. */
{
  const pick = HEAP.filter((h) => h.level > (h.job ? 12 : 60))
    .sort((a, b) => rnd(a.level + 70) - rnd(b.level + 70));
  const go = [...pick.filter((h) => h.job).slice(0, 11), ...pick.filter((h) => !h.job).slice(0, 25)].sort((a, b) => rnd(a.level + 7) - rnd(b.level + 7));
  // (None before it has landed.)
  go.forEach((h, k) => (h.slide = Math.max(h.at + 0.12, B.slip[0] + 0.08 + Math.pow(k / go.length, 0.8) * (B.slip[1] - B.slip[0] - 0.14))));
}
PILED.forEach((p, k) => {
  p.l.pile = k;
  p.l.slide = HEAP[k].slide;
});
/** What the inbox says it holds. */
const unreadAt = (P: number) => HEAP.reduce((n, h) => n + (P >= h.at + 0.02 ? 1 : 0), 0);
/** The pile stands a little crooked, and leans more the higher it gets. */
const crook = (level: number, time: number, out: THREE.Vector3) =>
  out.set(0.05 * Math.sin(level * 0.19) + 0.045 * (rnd(level + 80) - 0.5) + 0.012 * Math.sin(time * 0.9 + level * 0.03) * (level / 60), 0, 0.035 * Math.sin(level * 0.13 + 1.2) + 0.05 * (rnd(level + 81) - 0.5));

/* ---- the other tiles of the day: ahead of Sam at the stamps and on the last belt ---- */

/** Ahead of Sam: [bed it starts on, when each claw takes it, where it falls]. */
const AHEAD: { bed: number; hops: number[]; slip?: number; end?: number; startX?: number }[] = [
  { bed: 0, hops: [7.98, 8.56], slip: 8.62 },
  { bed: 1, hops: [7.92, 9.12] },
  { bed: 2, hops: [7.86], slip: 7.93 },
  { bed: 3, hops: [], startX: 39.3 },
  { bed: 3, hops: [], startX: 40.2 },
  { bed: 3, hops: [], startX: 41.1 },
  { bed: 3, hops: [], startX: 42.0 },
];
const HOP = 0.17;
/** The last belt starts up and carries them off together, evenly spaced, one over the end after another. */
const RUN = { at: 10.02, ramp: 0.25, v: 3.2 };
const runC = (P: number) => {
  const t = Math.max(0, P - RUN.at);
  return RUN.v * (t < RUN.ramp ? (t * t) / (2 * RUN.ramp) : t - RUN.ramp / 2);
};
const EDGE = X.end - 0.05;
const startC = (a: { startX?: number }) => a.startX ?? X.last + 0.25;
for (const a of AHEAD) if (a.slip === undefined) a.end = RUN.at + RUN.ramp / 2 + (EDGE - startC(a)) / RUN.v;

/** Where Sam's comes down, on the heap past the end. */
const SAM_REST: Rest = { x: X.heap - 0.12, y: 0, z: 0.92, yaw: 0.32, tilt: 0.34, roll: 0.06, down: false };

/** The pile's height under its nth tile (they lie a little unevenly). */
const pileY = (n: number) => TRAY.y + 0.03 + n * (TILE.t + 0.007);

/* ---- the turn: every fallen tile rises -------------------------------------------- */

const cloudAt = (i: number, home: THREE.Vector3, P: number, time: number, still: boolean, out: Pose) => {
  // The same storm as the sea's (sea.ts): the inner arms of it, along the current, faces to the light.
  const R = STORM.r0 + 0.3 + Math.pow(rnd(i + 33), 0.8) * 6.5;
  const t = still ? 0 : time;
  const a = Math.atan2(home.z - 3, home.x - X.wheel) + (rnd(i + 31) - 0.5) * 2.4 + (1.1 * range(P, B.rise[0], B.settle[1]) + 0.012 * t) * (1 + 2.6 / (1 + R * 0.14));
  const w = Math.sin(a * 3 + R * 0.4 - t * 0.5);
  out.p.set(X.wheel + Math.cos(a) * R, STORM.y0 + (R - STORM.r0) * STORM.up + (rnd(i + 35) - 0.3) * 1.5 + w * 0.4, 3 + Math.sin(a) * R);
  _q2.setFromAxisAngle(_yy, -a - Math.PI / 2 + (rnd(i + 55) - 0.5) * 0.5);
  out.q.setFromAxisAngle(_xx, -(0.72 + 0.34 * w + (rnd(i + 56) - 0.5) * 0.9 + 0.2 * Math.sin(t * (0.7 + rnd(i + 57)) + i)));
  out.q.premultiply(_q2);
  return out;
};
const _xx = new THREE.Vector3(1, 0, 0);
const _yy = new THREE.Vector3(0, 1, 0);

export type Counts = {
  lost: Record<Leak, number>;
  kept: number;
  yoursIn: number;
  yoursLost: number;
  yoursKept: number;
  drop: (stage: string) => boolean;
};
type User = { t0: number; x: number; old: boolean; lost: boolean; done: boolean; stage: Leak; job: number };

const _p = newPose();
const _p2 = newPose();
const _p4 = newPose();
const _p3 = newPose();
const _v = new THREE.Vector3();
const _m = new THREE.Matrix4();
const _one = new THREE.Vector3(1, 1, 1);
const _s = new THREE.Vector3();
const _frustum = new THREE.Frustum();
const _box = new THREE.Matrix4();
const _up = new THREE.Vector3(0, 1, 0);
/** A tile, whichever way it lies, is inside this ball. */
const TILE_R = Math.hypot(TILE.w, TILE.h, TILE.t) / 2 + 0.02;
const _ball = new THREE.Sphere(new THREE.Vector3(), TILE_R);

export class Jobs {
  readonly mesh: THREE.InstancedMesh;
  readonly shoes: THREE.InstancedMesh;
  readonly sam: THREE.Mesh;
  readonly samPose = newPose();
  readonly samGlow = { value: 0 };
  readonly counts: Counts;
  readonly u = {
    tFace: { value: null as THREE.Texture | null },
    uClay: { value: new THREE.Color() },
    uInk: { value: 1 },
  };
  events: JobEvent[] = [];
  /** How far the first belt has moved, and the last two (their surfaces roll with them). */
  readonly travel = new THREE.Vector3();
  /** How far the new loop has run. */
  flow = 0;
  private face = new Board(T.w, T.h, 2);
  private atlas: Board;
  private tips = new Prog(N);
  private falls = new Prog(N);
  private slides = new Prog(HEAP.length);
  private rain = new Prog(MAIL);
  /** What the inbox's number says. */
  unread = 0;
  private ahead = new Prog(AHEAD.length);
  private users: User[] = [];
  /** Every tile's place this frame, and whether it is there at all; `cull` hands the renderer the ones that count. */
  private mats = new Float32Array(TOTAL * 16);
  private there = new Uint8Array(TOTAL);
  private inShot = new Uint8Array(TOTAL);
  private faces = new Float32Array(TOTAL);
  private tints = new Float32Array(TOTAL);
  private shot = 0;
  private lastTime = 0;
  private bright = false;
  private spawnX = 0;

  constructor(scene: THREE.Scene) {
    // Each lands on what already lies there.
    for (const l of LIVE) l.rest.y = topAt(l.rest.x, l.rest.z);
    for (const h of HEAP) h.slideRest.y = topAt(h.slideRest.x, h.slideRest.z);
    SAM_REST.y = topAt(SAM_REST.x, SAM_REST.z) + 0.04;
    const g = tileGeometry();
    this.atlas = new Board(ATLAS.cols * ATLAS.w, ATLAS.rows * ATLAS.h, 1);
    this.atlas.draw("a", drawAtlas);
    this.u.tFace.value = this.atlas.tex;
    for (let i = 0; i < TOTAL; i++) {
      // (Steps through the names: no two alike stand near each other.)
      this.faces[i] = (i * 11 + Math.floor(i / JOBS.length) * 5) % JOBS.length;
      this.tints[i] = rnd(i * 5.1 + 2);
    }
    this.aFace = new THREE.InstancedBufferAttribute(new Float32Array(TOTAL), 1).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    this.aTint = new THREE.InstancedBufferAttribute(new Float32Array(TOTAL), 1).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    g.setAttribute("aFace", this.aFace);
    g.setAttribute("aTint", this.aTint);
    this.mesh = new THREE.InstancedMesh(g, tileMat(this.u), TOTAL);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    // Those in the shot come first in the list: the picture draws them, the shadows and the reflection the rest as well.
    this.mesh.onBeforeRender = (_r, _s, cam) => void (this.mesh.count = cam === this.mirrorCam ? this.all : this.shot);
    this.mesh.onBeforeShadow = () => void (this.mesh.count = this.all);

    const shoe = new THREE.BoxGeometry(0.34, 0.05, 0.1);
    shoe.deleteAttribute("uv");
    this.shoes = new THREE.InstancedMesh(shoe, hook(new THREE.MeshStandardMaterial({ color: new THREE.Color(0.55, 0.36, 0.15), roughness: 0.34, metalness: 1 })), 100);
    this.shoes.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.shoes.frustumCulled = false;
    this.shoes.castShadow = true;

    this.sam = new THREE.Mesh(tileGeometry(), samMat(this.face.tex, this.samGlow));
    this.sam.castShadow = this.sam.receiveShadow = true;
    scene.add(this.mesh, this.shoes, this.sam);

    this.counts = {
      lost: { website: 0, inbox: 0, admin: 0, followup: 0 },
      kept: 0,
      yoursIn: 0,
      yoursLost: 0,
      yoursKept: 0,
      drop: (stage) => {
        if (this.users.length >= USERS) this.users.shift();
        const old = stage !== "new";
        // The page, the inbox or the last belt: it falls where that part falls. (More than half do.)
        const lost = old && rnd(this.lastTime * 91.7) < 0.62;
        this.users.push({ t0: this.lastTime, x: this.spawnX, old, lost, done: false, stage: old ? (stage as Leak) : "website", job: Math.floor(rnd(this.lastTime * 13.3) * JOBS.length) });
        this.counts.yoursIn++;
        return true;
      },
    };
  }

  private aFace!: THREE.InstancedBufferAttribute;
  private aTint!: THREE.InstancedBufferAttribute;
  private all = 0;
  /** The reflection's camera (it sees what the shot does not). */
  mirrorCam: THREE.Camera | null = null;

  /**
   * Of some five hundred tiles a close shot holds twenty. Give the renderer
   * only those in the frame, in its reflection in the floor, or near enough
   * to throw a shadow into it (`sun`: the shadow map's own box, `reach` wide).
   */
  cull(camera: THREE.Camera, sun: THREE.DirectionalLight, reach: number) {
    _frustum.setFromProjectionMatrix(_m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    _box.lookAt(sun.position, sun.target.position, _up);
    const b = _box.elements;
    const t = sun.target.position;
    const M = this.mats;
    const out = this.mesh.instanceMatrix.array as Float32Array;
    const f = this.aFace.array as Float32Array;
    const c = this.aTint.array as Float32Array;
    const R = TILE_R;
    let n = 0;
    const put = (i: number) => {
      const o = i * 16;
      for (let e = 0; e < 16; e++) out[n * 16 + e] = M[o + e];
      f[n] = this.faces[i];
      c[n++] = this.tints[i];
    };
    for (let i = 0; i < TOTAL; i++) {
      if (!this.there[i]) continue;
      const o = i * 16 + 12;
      _ball.center.set(M[o], M[o + 1], M[o + 2]);
      this.inShot[i] = _frustum.intersectsSphere(_ball) ? 1 : 0;
      if (this.inShot[i]) put(i);
    }
    this.shot = n;
    for (let i = 0; i < TOTAL; i++) {
      if (!this.there[i] || this.inShot[i]) continue;
      const o = i * 16 + 12;
      const x = M[o] - t.x;
      const y = M[o + 1] - t.y;
      const z = M[o + 2] - t.z;
      if (Math.abs(x * b[0] + y * b[1] + z * b[2]) < reach + R && Math.abs(x * b[4] + y * b[5] + z * b[6]) < reach + R) put(i);
      else {
        _ball.center.set(M[o], -M[o + 1], M[o + 2]);
        if (_frustum.intersectsSphere(_ball)) put(i);
      }
    }
    this.all = n;
    for (const [a, w] of [[this.mesh.instanceMatrix, 16], [this.aFace, 1], [this.aTint, 1]] as const) {
      a.clearUpdateRanges();
      a.addUpdateRange(0, n * w);
      a.needsUpdate = n > 0;
    }
  }

  /** The type has loaded: print everything again. */
  reprint() {
    this.atlas.redraw();
    this.face.redraw();
  }

  /** What Sam's tile says at P. */
  private samFace(P: number): SamFace {
    for (let i = 0; i < 3; i++) {
      const title = ["Spreadsheet", "Quote", "Invoice"][i];
      const [a, b] = B.type[i];
      const next = i < 2 ? B.type[i + 1][0] - 0.02 : B.settle[0];
      if (P >= a - 0.02 && P < next) return { k: "form", title, n: Math.floor(range(P, a, b) * (FORM_LEN + 1)), paid: i === 2 && P >= B.paid };
    }
    if (P < B.nSent) return { k: "job" };
    if (P < B.nReply) return { k: "pill", line: "New deck, 20 m²", foot: "", pill: "Sent 7:40pm" };
    if (P < B.nPick) return { k: "pill", line: "New deck, 20 m²", foot: "", pill: "Answered 7:41pm" };
    if (P < B.nQuote + 0.1) return { k: "pill", line: "New deck, 20 m²", foot: "", pill: "Booked Wed 2:00pm" };
    if (P < B.nAccept) return { k: "pill", line: "New deck, 20 m²", foot: "$8,950", pill: "Quote sent" };
    if (P < B.nPaid) return { k: "pill", line: "New deck, 20 m²", foot: "$8,950", pill: "Quote accepted" };
    if (P < B.nStars[0]) return { k: "pill", line: "New deck, 20 m²", foot: "$8,950", pill: "Paid online" };
    if (P < B.nYear[1]) return { k: "stars", n: Math.floor(range(P, B.nStars[0], B.nStars[1]) * 5.99) };
    if (P < B.nBooked) return { k: "year" };
    return { k: "pill", line: "Deck oil", foot: "", pill: "Booked again" };
  }

  update(f: { P: number; prevP: number; dt: number; time: number; snap: boolean; viewX: number }) {
    const { P, dt, time, snap } = f;
    this.lastTime = time;
    this.spawnX = f.viewX;
    this.events.length = 0;
    const fwd = P > f.prevP && P - f.prevP < 0.4;
    const S = (thr: number, span: number): number | null => (snap ? clamp01((P - thr) / span) : null);
    const lost = this.counts.lost;
    lost.website = lost.inbox = lost.admin = lost.followup = 0;

    const head = headAt(P);
    const sp = spacingAt(P);
    const run = beltRun(P);
    const isNew = P >= B.settle[0] && P > 16;
    const rise = P > B.rise[0];
    const old = P < B.settle[1];
    const waveK = range(P, ...B.wave);
    this.travel.set(P < 3.0 ? head : X.head + run, P < 8.2 ? samB(P) : 28.2 + smooth(range(P, 8.4, 10)) * 6, samC(P));

    // The new line moves as one: Sam's tile has its own place in it, so it
    // steps from station to station and nothing on it ever meets.
    this.idle += dt;
    this.flow = this.loopRun(P) - ((RING_N - 1) * RING_LEN) / RING_N;

    let shoe = 0;
    const setShoe = (x: number, y: number) => {
      if (shoe >= 100) return;
      _m.makeTranslation(x, y + 0.028, 0.03);
      this.shoes.setMatrixAt(shoe++, _m);
    };

    const set = (i: number, p: Pose, k = 1) => {
      _m.compose(p.p, p.q, k === 1 ? _one : _s.setScalar(Math.max(1e-4, k))).toArray(this.mats, i * 16);
      this.there[i] = 1;
    };
    const hide = (i: number) => void (this.there[i] = 0);

    /** After the silence: up off the floor, round the owner, and on to the new line (or into the wall). */
    const after = (i: number, home: Pose, ringSlot: number, out: Pose): number => {
      const k = smoother(range(P, B.rise[0] + rnd(i + 51) * 0.18, B.rise[1] - 0.14 + rnd(i + 52) * 0.14));
      cloudAt(i, home.p, P, time, this.still, _p4);
      out.p.lerpVectors(home.p, _p4.p, k);
      out.q.slerpQuaternions(home.q, _p4.q, k);
      // The wave takes them, nearest the owner first.
      const d = Math.abs(out.p.x - X.wheel) / 24;
      const g = smoother(range(P, lerp(B.wave[0] + 0.06, B.settle[0], d) + rnd(i + 58) * 0.1, lerp(B.settle[0] + 0.14, B.settle[1], d)));
      if (g <= 0) return 1;
      if (ringSlot >= 0) {
        this.ringPose(ringSlot, time, _p3);
        const kk = g;
        out.p.lerp(_p3.p, kk);
        out.p.y += Math.sin(kk * Math.PI) * 0.9;
        out.q.slerp(_p3.q, smooth(range(kk, 0.25, 1)));
        return 1;
      }
      // The rest come down with the sea, and lie under the new floor.
      const a = Math.atan2(out.p.z - 3, out.p.x - X.wheel) + (rnd(i + 61) - 0.5) * 0.7;
      const far = 4 + rnd(i + 62) * 9;
      _v.set(X.wheel + Math.cos(a) * far * 1.5, -TILE.t * 1.7, 3 + Math.sin(a) * far * 0.8);
      out.p.lerp(_v, g);
      out.p.y += Math.sin(g * Math.PI) * 0.8;
      out.q.slerp(turn(-Math.PI / 2, rnd(i + 63) * 6.28, _q), smooth(range(g, 0.2, 0.95)));
      return 1;
    };

    /* the hundred */
    for (let i = 0; i < N; i++) {
      const L = LIVE[i];
      const slot = i === SAM ? -1 : i < SAM ? i : i - 1;
      if (i === SAM) {
        hide(i);
        if (P < B.drop + 0.02) {
          const x = P < 3 ? head - i * sp : samX(P);
          setShoe(x, beltA(x));
        }
        continue;
      }
      if (P >= B.settle[1]) {
        if (slot < RING_N - 1) {
          this.ringPose(slot, time, _p);
          set(i, _p);
        } else hide(i);
        if (L.tip !== Infinity) lost.website++;
        if (L.slide !== Infinity) lost.inbox++;
        continue;
      }
      let k = 1;
      const x = P < 3 ? head - i * sp : L.x0 + run;
      const jx = P > 2.4 && P < B.open[0] ? Math.sin(time * 9 + i * 2.1) * 0.004 * smooth(range(P, 2.4, 2.9)) : 0;
      if (L.tip !== Infinity) {
        const on = P >= L.tip;
        const began = this.tips.step(i, on, 1.15, dt, S(L.tip, 0.12));
        onBelt(L.x0 + (P < 3 ? x - L.x0 : 0) + jx, beltA(L.x0), LEAN + Math.sin(time * 9 + i) * 0.006, _p);
        if (P < 3) onBelt(x + jx, beltA(x), LEAN, _p);
        if (on) lost.website++;
        if (began && fwd) this.events.push({ type: "lost", pos: _p.p.clone() });
        const u = this.tips.u[i];
        if (u > 0) fallOff(_p, L.rest, u, _p2);
        else copy(_p, _p2);
        // Its shoe goes on without it.
        const sx = P < 3 ? x : L.x0 + run;
        if (sx < X.lip - 0.2 && sx > -22) setShoe(sx, beltA(sx));
      } else {
        const arr = ARRIVE[i];
        const on = P >= arr;
        const began = this.falls.step(i, on, 0.62, dt, S(arr, 0.03));
        if (began && fwd) this.events.push({ type: "land", pos: V(X.tray, 1.5, 0), soft: true });
        const xb = Math.min(X.lip, x);
        onBelt(xb + jx, beltA(xb), LEAN + (P < B.open[0] ? Math.sin(time * 9 + i) * 0.006 : 0), _p);
        if (!on && xb > -22) setShoe(xb, beltA(xb));
        const u = this.falls.u[i];
        if (u > 0) {
          // Off the lip, over, and flat on the pile (which settles a step when Sam's is drawn out from under it).
          const heap = HEAP[L.pile];
          const out1 = smooth(range(P, B.out[0] + 0.1, B.out[1]));
          // The morning: they leave from the bottom, one by one, for the stamps.
          const leave = 7.66 + (L.pile - 1) * 0.1;
          crook(heap.level, time, _p3.p);
          _p3.p.add(_v.set(X.tray, pileY(heap.level - this.gone(heap.level, P)) - (TILE.t + 0.007) * out1, 0));
          turn(-Math.PI / 2, (rnd(i + 82) - 0.5) * 0.3, _p3.q);
          dropIn(_p, _p3, u, _p2);
          if (L.slide !== Infinity) {
            const s = P >= L.slide;
            const b2 = this.slides.step(L.pile, s, 1.25, dt, S(L.slide, 0.1));
            if (s) lost.inbox++;
            if (b2 && fwd) this.events.push({ type: "lost", pos: _p2.p.clone() });
            const su = this.slides.u[L.pile];
            if (su > 0) slideOff(_p2, heap.slideRest, su, _p2);
          } else if (P > leave - 0.4) {
            // Out through the slot and on to the queue for the stamps.
            if (P < leave) _p2.p.y -= this.left(heap.level, P) * (TILE.t + 0.007);
            else {
              const q = (L.pile - 1) % 100;
              const stop = 26.9 - q * 0.78;
              const k2 = range(P, leave, leave + 0.12);
              const xq = Math.min(stop, 19.2 + Math.max(0, P - leave - 0.1) * 17);
              if (stop > 19.4) {
                onBelt(xq, beltB(xq), LEAN, _p3);
                outOfTray(k2, _p3, _p2);
                if (k2 >= 1) setShoe(xq, beltB(xq));
              } else k = 0;
            }
          }
        } else copy(_p, _p2);
        if (x < -24 && !on) k = 0;
      }
      if (rise) {
        copy(_p2, _p3b);
        k = after(i, _p3b, slot < RING_N - 1 ? slot : -1, _p2);
      }
      if (k <= 0 || _p2.p.x < -24) hide(i);
      else set(i, _p2, k);
    }

    /* the rest of the night's email: down out of the dark, on to the same pile */
    this.unread = unreadAt(P);
    for (let i = 0; i < MAIL; i++) {
      const id = N + OLD + USERS + i;
      const h = HEAP[PILED.length + i];
      const on = P >= h.at;
      this.rain.step(i, on, 1.1, dt, S(h.at, 0.15));
      const u = this.rain.u[i];
      if (u <= 0 || P >= B.settle[1]) {
        hide(id);
        continue;
      }
      crook(h.level, time, _p2.p);
      const y = pileY(h.level - this.gone(h.level, P) - this.left(h.level, P)) - (TILE.t + 0.007) * smooth(range(P, B.out[0] + 0.1, B.out[1]));
      _p2.p.add(_v.set(X.tray, y + 7.2 * (1 - u * u), 0));
      turn(-Math.PI / 2, (rnd(i + 482) - 0.5) * 0.34, _p2.q);
      // It comes down turning, and drops flat between the rails.
      if (u < 1) {
        const w = (1 - u) * (1 - u);
        _p2.p.x += (rnd(i + 483) - 0.5) * 0.5 * w;
        _p2.p.z += (rnd(i + 484) - 0.5) * 0.9 * w;
        _q2.setFromEuler(_e.set((rnd(i + 485) - 0.5) * 3.4 * w, 0, (rnd(i + 486) - 0.5) * 2.6 * w));
        _p2.q.premultiply(_q2);
      }
      if (h.slide !== Infinity) {
        this.slides.step(PILED.length + i, P >= h.slide, 1.25, dt, S(h.slide, 0.1));
        const su = this.slides.u[PILED.length + i];
        if (su > 0) slideOff(_p2, h.slideRest, su, _p2);
      }
      let k = 1;
      if (rise) {
        copy(_p2, _p3b);
        k = after(id, _p3b, -1, _p2);
      }
      set(id, _p2, k);
    }

    /* those ahead of Sam: they borrow the last of the older tiles' numbers */
    const aheadPose = (a: number, out: Pose) => {
      const A = AHEAD[a];
      let bed = A.bed;
      let hop = -1;
      let hk = 0;
      for (let h = 0; h < A.hops.length; h++) {
        if (P < A.hops[h]) break;
        const k = range(P, A.hops[h], A.hops[h] + HOP);
        if (k < 1) {
          hop = bed;
          hk = k;
          break;
        }
        bed++;
      }
      if (hop >= 0) this.carry(hop, hk, out);
      else if (bed < 3) bedPose(bed, out);
      else {
        // On the last belt, and along it, to its end.
        const x = Math.min(EDGE, startC(A) + runC(P));
        onBelt(x, beltC(x), LEAN, out);
        if (x < EDGE) setShoe(x, beltC(x));
      }
      return out;
    };
    AHEAD.forEach((A, a) => {
      const id = N + a;
      if (!old) return hide(id);
      const thr = A.slip ?? A.end!;
      const on = P >= thr;
      const began = this.ahead.step(a, on, A.slip ? 0.95 : 1.15, dt, S(thr, 0.1));
      const u = this.ahead.u[a];
      if (on) lost[A.slip ? "admin" : "followup"]++;
      aheadPoseAt(A, P, thr, u, aheadPose.bind(null, a), this, _p2);
      if (began && fwd) this.events.push({ type: "lost", pos: _p2.p.clone() });
      if (rise) {
        copy(_p2, _p3b);
        const k = after(id, _p3b, -1, _p2);
        set(id, _p2, k);
      } else set(id, _p2);
    });
    if (!old) {
      lost.admin += 2;
      lost.followup += 5;
    }
    // (Two more slip while Sam is on the way to the first stamp: the counter's, seen from afar.)
    lost.admin += P >= 9.3 ? 2 : P >= 8.3 ? 1 : 0;
    lost.followup += P >= B.fall[0] ? 1 : 0;

    this.userTiles(time, hide, set, setShoe, fwd);
    for (; shoe < 100; shoe++) {
      _m.makeScale(0, 0, 0);
      _m.setPosition(0, -50, 0);
      this.shoes.setMatrixAt(shoe, _m);
    }
    this.shoes.visible = P < B.lampsOut[1];
    this.shoes.instanceMatrix.needsUpdate = true;

    /* Sam's */
    this.samUpdate(P, time, head, sp);
    this.counts.kept = Math.floor(94 * smooth(range(P, 18.5, 26.2))) + this.counts.yoursKept;
    if (fwd && isNew) {
      const n = (p: number) => Math.floor(p / 0.21);
      if (P > 18.5 && P < 26.6 && n(P) !== n(f.prevP)) this.events.push({ type: "kept", pos: V(f.viewX + (rnd(n(P)) - 0.5) * 8, 1.2, 0) });
    }

    // The glaze: cream and a little tired in the old light, porcelain in the new.
    const w = smooth(waveK);
    this.u.uClay.value.setRGB(lerp(0.74, 0.86, w), lerp(0.665, 0.855, w), lerp(0.53, 0.84, w));
    const bright = P >= B.settle[0];
    if (bright !== this.bright) this.bright = bright;
    const fc = this.samFace(P);
    this.face.draw(JSON.stringify(fc) + bright, (c) => drawSam(c, fc, bright));
  }
  still = false;
  /** How many have gone from under the tile at this level: over the side in the night… */
  private gone(level: number, P: number) {
    let n = 0;
    for (const h of HEAP) if (h.level < level && P >= h.slide + 0.02) n++;
    return n;
  }
  /** …and out through the slot in the morning. */
  private left(level: number, P: number) {
    if (P < 7.66) return 0;
    let n = 0;
    for (let k = 1; k < PILED.length; k++) if (HEAP[k].slide === Infinity && HEAP[k].level < level && P >= 7.66 + (k - 1) * 0.1) n++;
    return n;
  }

  /** Where the loop's nth tile is now (they keep to the back lane, past Sam's). */
  ringPose(n: number, time: number, out: Pose) {
    const s = (n * RING_LEN) / RING_N + this.flow;
    onRing(s, LEAN, out, 0.012 * Math.sin(time * 1.3 + n * 1.9));
    return out;
  }

  /** A claw's carry from bed `b` to the next (the last one sets down on the belt). */
  carry(b: number, k: number, out: Pose) {
    bedPose(b, _pa);
    if (b < 2) bedPose(b + 1, _pb);
    else onBelt(X.last + 0.25, beltC(X.last + 0.25), LEAN, _pb);
    // Up, across, down: the corners rounded.
    const e = smoother(k);
    out.p.lerpVectors(_pa.p, _pb.p, smooth(range(e, 0.16, 0.84)));
    out.p.y += 0.86 * smooth(range(e, 0, 0.3)) * (1 - smooth(range(e, 0.72, 1)));
    out.q.slerpQuaternions(_pa.q, _pb.q, smooth(range(e, 0.2, 0.8)));
    return out;
  }

  private samUpdate(P: number, time: number, head: number, sp: number) {
    const o = this.samPose;
    let glow = 0.16;
    if (P < B.drop) {
      const x = P < 3 ? head - SAM * sp : samX(P);
      const j = P > 2.4 && P < B.open[0] ? Math.sin(time * 9 + 5) * 0.004 : 0;
      onBelt(x + j, beltA(x), LEAN, o);
    } else if (P < B.out[0]) {
      onBelt(X.lip, beltA(X.lip), LEAN, _pa);
      _pb.p.set(X.tray, pileY(0), 0.02);
      turn(-Math.PI / 2, -0.08, _pb.q);
      const u = range(P, B.drop, B.land);
      dropIn(_pa, _pb, u, o);
    } else if (P < B.move[0][0] - 0.0) {
      _pb.p.set(X.tray, pileY(0), 0.02);
      turn(-Math.PI / 2, -0.08, _pb.q);
      const xb = samB(P);
      const y = beltB(xb);
      onBelt(xb, y, LEAN, _pa);
      copy(_pb, o);
      outOfTray(range(P, B.out[0], B.out[1]), _pa, o);
      if (P > B.out[1]) copy(_pa, o);
      // Onto the first bed.
      const k = smoother(range(P, 8.06, 8.17));
      if (k > 0) {
        bedPose(0, _pb);
        arc(_pa, _pb, k, 0.1, o);
      }
    } else if (P < CARRY3[0]) {
      const b = samBed(P);
      if (b.k > 0 && b.k < 1) this.carry(b.from, b.k, o);
      else bedPose(b.k >= 1 ? b.to : b.from, o);
    } else if (P < CARRY3[1]) this.carry(2, range(P, ...CARRY3), o);
    else if (P < B.fall[0]) {
      const x = samC(P);
      onBelt(x, beltC(x), LEAN, o);
      // At the very end it teeters.
      const te = smooth(range(P, B.edge - 0.04, B.fall[0]));
      if (te > 0) {
        turn(-LEAN + te * 0.2, 0, o.q);
        o.p.z += te * 0.02;
      }
    } else if (P < B.rise[0]) {
      onBelt(X.end - 0.05, beltC(X.end - 0.05), LEAN, _pa);
      endFall(_pa, range(P, ...B.fall), o);
      glow = 0.16;
    } else if (P < B.settle[1] + 0.12) {
      // Up last of all, turning to face us, and down on to the new line.
      restPose(SAM_REST, _pa);
      const k = smoother(range(P, B.rise[0] + 0.1, B.rise[1] + 0.02));
      _v.set(26.2, 2.05, 4.3);
      o.p.lerpVectors(_pa.p, _v, k);
      o.p.y += Math.sin(k * Math.PI) * 1.2;
      turn(-0.1 + Math.sin(time * 0.5) * 0.04, -0.22 + Math.sin(time * 0.37) * 0.06, _q);
      o.q.slerpQuaternions(_pa.q, _q.clone(), k);
      const g = smoother(range(P, B.wave[0] + 0.12, B.settle[1] + 0.12));
      if (g > 0) {
        this.samLane(P, _pb);
        o.p.lerp(_pb.p, g);
        o.p.y += Math.sin(g * Math.PI) * 1.5;
        o.p.z += Math.sin(g * Math.PI) * 1.2;
        o.q.slerp(_pb.q, smooth(range(g, 0.3, 1)));
      }
      glow = 0.16 + 0.7 * smooth(range(P, B.rise[0], B.rise[1])) * (1 - g * 0.7);
    } else this.samLane(P, o);
    this.samGlow.value = glow;
    this.sam.position.copy(o.p);
    this.sam.quaternion.copy(o.q);
  }

  /** On the new line, in the front lane. */
  private samLane(P: number, out: Pose) {
    onRing(this.loopRun(P), LEAN, out, 0);
    out.p.z += 0.05;
    return out;
  }

  /**
   * How far round Sam's place is. The scroll drives it from station to
   * station; in the two wide views it runs on its own as well (to a stop in the
   * first, so nothing is lost when the scroll takes over; without end in the last).
   */
  private loopRun(P: number) {
    const a = smooth(range(P, 17.4, 17.62)) * (1 - smooth(range(P, 17.84, 18.24)));
    const b = smooth(range(P, 25.86, 26.2));
    if (a + b <= 0) this.idle = 0;
    const t = this.still ? 0 : this.idle;
    return samRing(P) + a * 2.6 * (1 - Math.exp(-t * 0.17)) + b * 0.4 * t;
  }
  private idle = 0;

  /** The tiles you dropped in yourself. */
  private userTiles(time: number, hide: (i: number) => void, set: (i: number, p: Pose, k?: number) => void, setShoe: (x: number, y: number) => void, fwd: boolean) {
    for (let j = 0; j < USERS; j++) {
      const id = N + OLD + j;
      const u = this.users[j];
      if (!u) {
        hide(id);
        continue;
      }
      const t = time - u.t0;
      const drop = 0.75;
      if (u.old) {
        const x = u.x;
        const y = beltY(x);
        onBelt(x, y, LEAN, _p);
        if (t < drop) {
          _p.p.y += 3.4 * (1 - Math.pow(clamp01(t / drop), 2));
          _q.setFromAxisAngle(_v.set(0, 0, 1), (1 - clamp01(t / drop)) * 0.5);
          _p.q.multiply(_q);
          set(id, _p);
          continue;
        }
        setShoe(x, y);
        const wait = 1.1;
        if (u.lost && t > drop + wait) {
          const k = clamp01((t - drop - wait) / 1.15);
          if (!u.done) {
            u.done = true;
            this.counts.yoursLost++;
            if (fwd || true) this.events.push({ type: "lost", pos: _p.p.clone(), user: true });
          }
          fallOff(_p, { x: x + (rnd(u.t0) - 0.5) * 0.6, y: topAt(x, 2.2 + rnd(u.t0 + 1) * 0.8), z: 2.2 + rnd(u.t0 + 1) * 0.8, yaw: rnd(u.t0 + 2) - 0.5, tilt: 0.05, roll: 0.03, down: false }, k, _p2);
          set(id, _p2, 1 - smooth(clamp01((t - 16) / 2)));
        } else set(id, _p, 1 - smooth(clamp01((t - 16) / 2)));
      } else {
        const s = ringS(u.x) + 0.42 * t;
        onRing(s, LEAN, _p, 0.01 * Math.sin(time * 1.3));
        _p.p.z -= 0.17;
        const k = clamp01(t / drop);
        if (k < 1) _p.p.y += 3.2 * (1 - settle(k, 0.4));
        if (!u.done && t > drop + 0.3) {
          u.done = true;
          this.counts.yoursKept++;
          this.events.push({ type: "kept", pos: _p.p.clone(), user: true });
        }
        set(id, _p, 1 - smooth(clamp01((t - 40) / 2)));
      }
    }
    for (const u of this.users) if (u.old && this.counts.lost[u.stage] !== undefined && u.lost && u.done) this.counts.lost[u.stage]++;
  }
}

const _pa = newPose();
const _pb = newPose();
const _p3b = newPose();
export const CARRY3 = [10.2, 10.4] as const;
const copy = (a: Pose, o: Pose) => {
  o.p.copy(a.p);
  o.q.copy(a.q);
  return o;
};

function bedPose(i: number, out: Pose) {
  bedAt(i, out.p);
  turn(-BED_LEAN, 0, out.q);
  return out;
}

/** Off the top of the pile, over the tray's front edge, and down to the floor. */
function slideOff(from: Pose, rest: Rest, u: number, out: Pose) {
  restPose(rest, _a);
  if (u >= 1) return copy(_a, out);
  const sl = Math.pow(clamp01(u / 0.4), 2);
  const fly = clamp01((u - 0.4) / 0.38);
  const z = from.p.z + sl * 0.62 + (rest.z - from.p.z - 0.62) * fly;
  const y = from.p.y - 0.05 * sl;
  const x = lerp(from.p.x, rest.x, smooth(clamp01(u / 0.78)));
  const q0 = from.q.clone();
  out.p.set(x, lerp(y, _a.p.y + 0.05, fly * fly), z);
  _q.setFromAxisAngle(_v.set(1, 0, 0), 0.5 * sl + fly * (Math.PI * 2 - 0.5) * (rest.down ? 0.5 : 1));
  out.q.copy(_q).multiply(q0);
  if (fly >= 1) {
    const d = Math.exp(-clamp01((u - 0.78) / 0.22) * 4);
    out.p.copy(_a.p);
    out.p.y += 0.07 * d;
    out.q.copy(_a.q);
    _q.setFromEuler(_e.set(0.25 * d * Math.cos(u * 60), 0, 0.2 * d * Math.sin(u * 50)));
    out.q.premultiply(_q);
  } else if (fly > 0.7) out.q.slerp(_a.q, (fly - 0.7) / 0.3);
  return out;
}

/** From the bottom of the tray, out through its slot, and up on to its foot. `belt` is where it is going; `o` holds where it lies. */
function outOfTray(k: number, belt: Pose, o: Pose) {
  if (k <= 0) return o;
  const e = smooth(k);
  const lie = o.q.clone();
  const x = lerp(o.p.x, belt.p.x, e);
  const st = smooth(range(k, 0.5, 1));
  o.p.set(x, lerp(o.p.y, belt.p.y, st), lerp(o.p.z, belt.p.z, st));
  o.q.copy(lie).slerp(belt.q, st);
  return o;
}

/** Sam's tile goes off the end of the last belt: slowly, in full view, on to the heap. */
function endFall(from: Pose, u: number, out: Pose) {
  restPose(SAM_REST, _a);
  if (u >= 1) return copy(_a, out);
  const k = clamp01(u / 0.8);
  const g = Math.pow(k, 1.75);
  out.p.set(lerp(from.p.x, _a.p.x, Math.pow(k, 0.85)), lerp(from.p.y + 0.12 * Math.sin(k * Math.PI), _a.p.y, g), lerp(from.p.z, _a.p.z, k));
  // Once right over, end over end, the way it was going.
  _q.setFromAxisAngle(_v.set(0.35, 0, -1).normalize(), smooth(k) * Math.PI * 2);
  _q2.copy(from.q).slerp(_a.q, smooth(k));
  out.q.copy(_q).multiply(_q2);
  if (k >= 1) {
    const r = (u - 0.8) / 0.2;
    const d = Math.exp(-r * 3.4) * (1 - r);
    out.p.copy(_a.p);
    out.p.y += 0.12 * d * Math.abs(Math.cos(r * 7));
    _q.setFromEuler(_e.set(0.22 * d * Math.cos(r * 11), 0, 0.14 * d * Math.sin(r * 9)));
    out.q.copy(_a.q).premultiply(_q);
  }
  return out;
}

/** One of those ahead: carried, slipped from a claw, or gone off the end. */
function aheadPoseAt(A: (typeof AHEAD)[number], P: number, thr: number, u: number, pose: (o: Pose) => Pose, _j: Jobs, out: Pose) {
  if (u <= 0) return pose(out);
  const i = Math.round((A.startX ?? A.bed * 7 + 1) * 10);
  if (A.slip) {
    // From where the claw had it.
    const h = A.hops[A.hops.length - 1];
    _j.carry(A.bed + A.hops.length - 1, range(thr, h, h + HOP), out);
    const rest: Rest = { x: out.p.x + 0.25, y: topAt(out.p.x + 0.25, 2.1 + rnd(i) * 0.6), z: 2.1 + rnd(i) * 0.6, yaw: 0.5, tilt: 0.05, roll: 0.03, down: false };
    return slideOff(copy(out, _pb), rest, 0.22 + u * 0.78, out);
  }
  onBelt(X.end - 0.05, beltC(X.end - 0.05), LEAN, _pb);
  const rest: Rest = { x: X.heap + (rnd(i) - 0.5) * 1.6, y: topAt(X.heap + (rnd(i) - 0.5) * 1.6, 0.6 + rnd(i + 2) * 0.8), z: 0.6 + rnd(i + 2) * 0.8, yaw: rnd(i + 3) * 2 - 1, tilt: 0.35, roll: (rnd(i + 4) - 0.5) * 0.4, down: rnd(i + 5) < 0.3 };
  return fallOff(_pb, rest, u, out);
}

/* ---- the tile itself --------------------------------------------------------------- */

function tileGeometry() {
  return shared(tablet(TILE.w, TILE.h, TILE.t, TILE.r, 0.009));
}

const FACE_VERT = `varying vec2 vTile;\nvarying float vFront;`;
const FACE_BEGIN = `vTile = position.xy / vec2(${TILE.w}, ${TILE.h}) + 0.5;\nvFront = step(0.5, normal.z);`;

/** (In a pile, the tile above would smear a ragged line of shade along the edge of the one below.) */
const OFF = "0.05 * step(abs(normal.z), 0.5)";

function tileMat(u: Jobs["u"]) {
  return hook(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.3, metalness: 0, envMapIntensity: 1 }), {
    key: "tile",
    uniforms: u,
    vert: { pars: `attribute float aFace;\nattribute float aTint;\nvarying float vFace;\nvarying float vTint;\n${FACE_VERT}`, begin: `${FACE_BEGIN}\nvFace = aFace;\nvTint = aTint;`, off: OFF },
    frag: {
      pars: `uniform sampler2D tFace;\nuniform vec3 uClay;\nvarying float vFace;\nvarying float vTint;\nvarying vec2 vTile;\nvarying float vFront;`,
      color: /* glsl */ `
vec3 clay = uClay * (0.93 + 0.1 * vTint);
if (vFront > 0.5) {
  vec2 cell = vec2(mod(vFace + 0.5, ${ATLAS.cols}.0), floor((vFace + 0.5) / ${ATLAS.cols}.0));
  cell.x = floor(cell.x);
  vec2 uvT = (cell + clamp(vec2(vTile.x, 1.0 - vTile.y), 0.004, 0.996)) / vec2(${ATLAS.cols}.0, ${ATLAS.rows}.0);
  // The cell's own slopes: no seam where one tile's picture meets the next.
  vec2 dx = dFdx(vTile) * vec2(1.0, -1.0) / vec2(${ATLAS.cols}.0, ${ATLAS.rows}.0);
  vec2 dy = dFdy(vTile) * vec2(1.0, -1.0) / vec2(${ATLAS.cols}.0, ${ATLAS.rows}.0);
  clay *= textureGrad(tFace, uvT, dx, dy).rgb;
}
diffuseColor.rgb = clay;`,
      // The print is matt on the glaze: the lamps never wash it out.
      rough: `if (vFront > 0.5) roughnessFactor = 0.62;`,
      lit: PRINT_LIT,
    },
  });
}

/** The printed face is matt, and right under a lamp it stops short of white, so the print never washes out. */
const PRINT_LIT = /* glsl */ `if (vFront > 0.5) {
  reflectedLight.directSpecular *= 0.12;
  reflectedLight.indirectSpecular *= 0.4;
  float e = max(reflectedLight.directDiffuse.r, 1e-4) / max(diffuseColor.r, 0.02);
  reflectedLight.directDiffuse *= min(1.0, (0.62 + (e - 0.62) * 0.16) / max(e, 1e-4));
}`;

/** Sam's: the same tile, its edge glazed amber (the one warm line to follow through the film). */
function samMat(tex: THREE.Texture, glow: { value: number }) {
  return hook(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.28, metalness: 0, envMapIntensity: 1 }), {
    key: "sam",
    uniforms: { tFace: { value: tex }, uGlow: glow },
    vert: { pars: FACE_VERT, begin: FACE_BEGIN, off: OFF },
    frag: {
      pars: `uniform sampler2D tFace;\nuniform float uGlow;\nvarying vec2 vTile;\nvarying float vFront;`,
      color: /* glsl */ `
vec2 e = abs(vTile - 0.5) * vec2(${TILE.w}, ${TILE.h});
// The amber: the sides, and a fine band round the face.
vec2 half_ = vec2(${(TILE.w / 2).toFixed(3)}, ${(TILE.h / 2).toFixed(3)});
vec2 qd = e - (half_ - ${TILE.r.toFixed(3)});
float sd = length(max(qd, 0.0)) + min(max(qd.x, qd.y), 0.0) - ${TILE.r.toFixed(3)};
float aa = max(fwidth(sd), 1e-4);
float band = vFront > 0.5 ? smoothstep(-0.0135 - aa, -0.0135 + aa, sd) : 1.0;
vec3 clayS = vFront > 0.5 ? texture2D(tFace, vec2(vTile.x, 1.0 - vTile.y)).rgb : vec3(1.0);
diffuseColor.rgb = mix(clayS * 0.9, vec3(1.0, 0.36, 0.06), band);`,
      rough: `if (vFront > 0.5) roughnessFactor = 0.62;`,
      // (And never lost in a shadow: whatever stands over it, you can read whose it is.)
      lit: `${PRINT_LIT}\nif (vFront > 0.5) reflectedLight.directDiffuse = max(reflectedLight.directDiffuse, diffuseColor.rgb * 0.3);`,
      emissive: `totalEmissiveRadiance += vec3(1.0, 0.34, 0.05) * band * uGlow;`,
    },
  });
}
