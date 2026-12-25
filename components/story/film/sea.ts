import * as THREE from "three";
import { shared, tablet } from "./model";
import { hook, LIGHT } from "./mats";
import { ATLAS, JOBS } from "./faces";
import { TILE, X } from "./line";
import { smooth } from "./ease";

/**
 * THE SEA: every job the line has ever dropped. Some twenty-seven thousand
 * tiles lie in dunes under it and away into the mist, each with a name on it,
 * each lying where it would lie if it had been let fall there (they are laid
 * one after another on a map of heights, every one resting on those below).
 *
 * At the turn every one of them lifts, goes round the owner in one great slow
 * storm, and comes down again in order, side by side: the same tiles are the
 * new floor. All of it is worked out on the graphics card from where a tile
 * lay and where it is going, so it costs nothing to run and any moment of it
 * can be scrubbed.
 */

/** The middle of the turn: the one who runs the line. */
export const EYE = { x: 24.4, z: 3 };
/** The storm: its open middle, how far out it goes past that, how high it starts, how steeply it climbs. */
export const STORM = { r0: 5.4, r1: 30, y0: 0.6, up: 0.4 };
/** When the floor is down, by how far out it is: a small round of it first, under the owner's feet; the rest with the day. */
export const LAY_AT = /* glsl */ `float layAt(float r) { return r * 0.9 + 6.0 * smoothstep(2.5, 3.3, r); }`;
/** The floor they lay: tiles side by side. */
export const PAVE = { w: 0.665, h: 0.465, cols: 202, rows: 133, x0: 24.4 - 67.2, z0: -34.4 };
const N = PAVE.cols * PAVE.rows;
const X0 = -43;
const X1 = 92;
const Z0 = -35;
const Z1 = 27;

function hash(ix: number, iz: number) {
  let h = (ix * 374761393 + iz * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
function noise(x: number, z: number) {
  const ix = Math.floor(x);
  const iz = Math.floor(z);
  const fx = x - ix;
  const fz = z - iz;
  const u = fx * fx * (3 - 2 * fx);
  const v = fz * fz * (3 - 2 * fz);
  const a = hash(ix, iz);
  const b = hash(ix + 1, iz);
  const c = hash(ix, iz + 1);
  const d = hash(ix + 1, iz + 1);
  return (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v) * 2 - 1;
}
const bump = (x: number, z: number, cx: number, cz: number, rx: number, rz: number) => Math.exp(-(((x - cx) / rx) ** 2) - ((z - cz) / rz) ** 2);

/** The ground of it: low along the line, heaped where the line drops most, dunes behind. */
export function seaY(x: number, z: number) {
  const n = noise(x * 0.062 + 3.3, z * 0.085 + 1.7);
  const m = noise(x * 0.19 + 7.1, z * 0.23 + 4.2);
  const back = smooth((-z - 3.5) / 24);
  const front = smooth((z - 4.5) / 14);
  let y = -1.02 + 0.13 * m;
  y += back * (1.9 + 2.9 * n + 0.5 * m);
  y += front * (-0.35 + 0.55 * n);
  // Where the jobs fall: by the slow page, round the inbox, under the claws, off the end.
  y += 0.62 * bump(x, z, 3.2, 1.9, 4.6, 1.5);
  y += 0.5 * bump(x, z, X.tray + 0.2, 2.1, 2.4, 1.3);
  y += 0.34 * bump(x, z, 33, 2.0, 6.2, 1.2);
  y += 1.95 * bump(x, z, X.heap, 0.55, 2.5, 1.9);
  y += 0.8 * bump(x, z, X.heap + 2.2, -2.2, 5, 3.2);
  return y;
}

const _n = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const _y = new THREE.Vector3(0, 1, 0);
const _z = new THREE.Vector3(0, 0, 1);

type Laid = { pos: Float32Array; quat: Float32Array; seed: Float32Array; slot: Float32Array };
let laid: Laid | null = null;
let tops: ((x: number, z: number) => number) | null = null;
/** How high the tiles lie at a point (something falling there lands on them). */
export function topAt(x: number, z: number) {
  laid ??= lay();
  let m = -99;
  for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) m = Math.max(m, tops!(x + i * 0.12, z + j * 0.1));
  return Math.max(m, seaY(x, z));
}

/** Lay them, one on another. */
function lay(): Laid {
  let s = 20261225;
  const rand = () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  // Where: thick along the line, thinner away, hardly any where no shot looks.
  const C = 0.42;
  const cand: [number, number, number][] = [];
  for (let z = Z0; z < Z1; z += C)
    for (let x = X0; x < X1; x += C) {
      const px = x + rand() * C;
      const pz = z + rand() * C;
      const seen = Math.abs(px - 17.5) < (28.5 - pz) * 0.8 + 9;
      let d = seen ? (pz < -22 ? 2.1 : pz < -9 ? 3.0 : pz < 8 && px > -20 && px < 54 ? 6.4 : 4.4) : 0.35;
      if (px > 40 && px < 49 && Math.abs(pz) < 4) d = 9;
      cand.push([px, pz, rand() / d]);
    }
  cand.sort((a, b) => a[2] - b[2]);
  const pick = cand.slice(0, N);
  // Laid in no order.
  for (let i = N - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [pick[i], pick[j]] = [pick[j], pick[i]];
  }
  const G = 0.1;
  const W = Math.ceil((X1 - X0 + 4) / G);
  const H = Math.ceil((Z1 - Z0 + 4) / G);
  const map = new Float32Array(W * H).fill(-99);
  const cell = (x: number, z: number) => Math.floor((z - Z0 + 2) / G) * W + Math.floor((x - X0 + 2) / G);
  const pos = new Float32Array(N * 3);
  const quat = new Float32Array(N * 4);
  const seed = new Float32Array(N * 4);
  const top = new Float32Array(N);
  const US = [-0.48, -0.24, 0, 0.24, 0.48];
  const VS = [-0.47, -0.16, 0.16, 0.47];
  for (let i = 0; i < N; i++) {
    const [x, z] = pick[i];
    const yaw = rand() * Math.PI * 2;
    const c = Math.cos(yaw);
    const sn = Math.sin(yaw);
    // The heights under it, and the plane that fits them.
    let sy = 0, suu = 0, svv = 0, suy = 0, svy = 0, nn = 0;
    const base = seaY(x, z);
    const hs: number[] = [];
    for (const u of US)
      for (const v of VS) {
        const du = u * TILE.w;
        const dv = v * TILE.h;
        const wx = x + du * c + dv * sn;
        const wz = z - du * sn + dv * c;
        const m = map[cell(wx, wz)];
        const g = seaY(wx, wz);
        const h = m > g ? m : g;
        hs.push(h);
        sy += h;
        suu += du * du;
        svv += dv * dv;
        suy += du * h;
        svy += dv * h;
        nn++;
      }
    const y0 = sy / nn;
    // (It leans the way they do, not quite as far.)
    const a = Math.max(-0.62, Math.min(0.62, suy / suu));
    const b = Math.max(-0.62, Math.min(0.62, svy / svv));
    let lift = -1;
    let q = 0;
    for (const u of US) for (const v of VS) lift = Math.max(lift, hs[q++] - (y0 + a * u * TILE.w + b * v * TILE.h));
    const y = y0 + lift * 0.72 + TILE.t / 2;
    // Which way up it is, and the turn that lays it so.
    const nx = -a * c - b * sn;
    const nz = a * sn - b * c;
    _n.set(nx, 1, nz).normalize();
    const down = rand() < 0.16;
    _q.setFromUnitVectors(_y, _n);
    _q2.setFromAxisAngle(_y, yaw);
    _q.multiply(_q2);
    _q2.setFromUnitVectors(_z, down ? _n.set(0, -1, 0) : _y);
    _q.multiply(_q2);
    pos[i * 3] = x;
    pos[i * 3 + 1] = y;
    pos[i * 3 + 2] = z;
    _q.toArray(quat, i * 4);
    seed[i * 4] = rand();
    seed[i * 4 + 1] = rand();
    seed[i * 4 + 2] = Math.floor(rand() * JOBS.length);
    top[i] = y - base;
    for (let u = -0.45; u <= 0.46; u += 0.15)
      for (let v = -0.42; v <= 0.43; v += 0.21) {
        const du = u * TILE.w;
        const dv = v * TILE.h;
        const k = cell(x + du * c + dv * sn, z - du * sn + dv * c);
        const h = y + a * du + b * dv + TILE.t / 2;
        if (h > map[k]) map[k] = h;
      }
  }
  tops = (x, z) => map[cell(x, z)] ?? -99;
  // How deep each lies under the others: the buried are in shade.
  for (let i = 0; i < N; i++) {
    const x = pos[i * 3];
    const y = pos[i * 3 + 1];
    const z = pos[i * 3 + 2];
    let o = 0;
    for (let k = 0; k < 9; k++) {
      const h = map[cell(x + ((k % 3) - 1) * 0.3, z + (Math.floor(k / 3) - 1) * 0.3)];
      o += Math.max(0, Math.min(1, (h - y - 0.02) / 0.16));
    }
    seed[i * 4 + 3] = 1 - 0.86 * (o / 9);
  }
  // Where each one goes: the nearest to the owner take the nearest places.
  const byR = Array.from({ length: N }, (_, i) => i).sort((p, q) => Math.hypot(pos[p * 3] - EYE.x, pos[p * 3 + 2] - EYE.z) - Math.hypot(pos[q * 3] - EYE.x, pos[q * 3 + 2] - EYE.z));
  const sx = (k: number) => PAVE.x0 + ((k % PAVE.cols) + 0.5) * PAVE.w;
  const sz = (k: number) => PAVE.z0 + (Math.floor(k / PAVE.cols) + 0.5) * PAVE.h;
  const slots = Array.from({ length: N }, (_, k) => k).sort((p, q) => Math.hypot(sx(p) - EYE.x, sz(p) - EYE.z) - Math.hypot(sx(q) - EYE.x, sz(q) - EYE.z));
  const slot = new Float32Array(N * 3);
  byR.forEach((i, r) => {
    slot[i * 3] = sx(slots[r]);
    slot[i * 3 + 1] = sz(slots[r]);
    slot[i * 3 + 2] = r / N;
  });
  return { pos, quat, seed, slot };
}

/** Blows felt in the sea at once. */
const HITS = 8;

const U = {
  /** The turn: off the ground (0..1), round (radians), and down again (how far out, in metres). */
  uRise: { value: 0 },
  uSpin: { value: 0 },
  uLay: { value: 0 },
  uTime: { value: 0 },
  uLive: { value: 1 },
  /** Blows: where (x, z), how far the ring has got, how strong. */
  uHit: { value: Array.from({ length: HITS }, () => new THREE.Vector4(0, 0, 0, 0)) },
  uHitN: { value: 0 },
  /** Under the pointer they stir: where, and how much. */
  uTouch: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** The lens: in the storm they keep clear of it. */
  uLens: { value: new THREE.Vector3(0, 0, 0) },
  /** Every tile's pose this frame. */
  tPose: { value: null as THREE.Texture | null },
};

/** Where a tile is, and which way up (from where it lay and where it goes): worked out once a frame for every tile (Sea.step), and read from there. */
const POSE = /* glsl */ `
uniform float uRise;
uniform float uSpin;
uniform float uLay;
uniform float uTime;
uniform float uLive;
uniform vec4 uHit[${HITS}];
uniform int uHitN;
uniform vec4 uTouch;
uniform vec3 uLens;
vec4 qmix(vec4 a, vec4 b, float k) { b *= dot(a, b) < 0.0 ? -1.0 : 1.0; return normalize(mix(a, b, k)); }
vec4 qturn(vec3 ax, float a) { return vec4(ax * sin(a * 0.5), cos(a * 0.5)); }
vec4 qmul(vec4 a, vec4 b) { return vec4(a.w * b.xyz + b.w * a.xyz + cross(a.xyz, b.xyz), a.w * b.w - dot(a.xyz, b.xyz)); }
float ez(float x) { x = clamp(x, 0.0, 1.0); return x * x * x * (x * (x * 6.0 - 15.0) + 10.0); }
${LAY_AT}
void poseOf(vec3 iPos, vec4 iQuat, vec4 iSeed, vec3 iSlot, out vec3 seaP, out vec4 seaQ, out float seaK, out float vNew) {
  vec3 p = iPos;
  vec4 q = iQuat;
  seaK = 1.0;
  vNew = 0.0;
  // A blow on the line is felt here: a ring of tiles jumps, and settles.
  for (int i = 0; i < ${HITS}; i++) {
    if (i >= uHitN) break;
    vec2 v = p.xz - uHit[i].xy;
    float d = length(v);
    float f = (d - uHit[i].z) / 0.9;
    float a = uHit[i].w * exp(-f * f) / (1.0 + d * 0.32);
    p.y += a * (0.3 + 0.5 * iSeed.x);
    q = qmul(qturn(normalize(vec3(v.y, 0.001, -v.x)), a * (0.5 + iSeed.y)), q);
  }
  if (uTouch.w > 0.001) {
    vec2 v = p.xz - uTouch.xz;
    float d = length(v);
    float a = uTouch.w * exp(-d * d * 0.5);
    p.y += a * (0.22 + 0.34 * iSeed.x);
    q = qmul(qturn(normalize(vec3(v.y, 0.001, -v.x)), a * (0.7 + 0.7 * iSeed.y)), q);
  }
  if (uRise > 0.0) {
    vec2 w1 = iSlot.xy - vec2(${EYE.x.toFixed(1)}, ${EYE.z.toFixed(1)});
    float out_ = length(w1);
    float left_ = uLay - layAt(out_) - 3.0 * iSeed.x;
    float dn = clamp(left_ / mix(3.4, 13.0, smoothstep(2.8, 9.0, out_)), 0.0, 1.0);
    if (dn >= 1.0) {
      // Down, and in its place; and once the day is well past it the floor itself takes over (floor.ts draws the same tiles).
      seaP = vec3(iSlot.x, ${(-TILE.t / 2).toFixed(4)}, iSlot.y);
      seaQ = vec4(-0.70710678, 0.0, 0.0, 0.70710678);
      seaK = left_ > 16.5 ? 0.0 : 1.0;
      vNew = 1.0;
      return;
    }
    vec2 c = vec2(${EYE.x.toFixed(1)}, ${EYE.z.toFixed(1)});
    vec2 v0 = p.xz - c;
    float r0 = length(v0);
    float a0 = atan(v0.y, v0.x);
    float k = iSlot.z;
    // Nearest first, each in its own time.
    float up = ez((uRise * 1.75 - 0.42 * k - 0.33 * iSeed.x) / 1.0);
    // Its place in the storm: one great bowl of them turning about the owner, open in the middle, in long arms.
    float R = ${STORM.r0.toFixed(2)} + ${STORM.r1.toFixed(1)} * pow(k, 0.72);
    float ang = a0 + uSpin * (1.0 + 2.6 / (1.0 + R * 0.14)) + up * 0.5;
    ang += up * 0.22 * sin(4.0 * a0 + R * 0.5);
    float wave_ = sin(ang * 3.0 + R * 0.4 - uTime * uLive * 0.5);
    float r = mix(r0, R + 0.9 * (iSeed.y - 0.5), up);
    float ys = ${STORM.y0.toFixed(2)} + (R - ${STORM.r0.toFixed(2)}) * ${STORM.up.toFixed(2)} + (iSeed.x - 0.5) * (1.6 + 0.2 * (R - ${STORM.r0.toFixed(2)})) + wave_ * (0.3 + 0.05 * R);
    float y = mix(p.y, ys, up) + sin(up * 3.14159) * 0.8 * iSeed.x;
    // They fly with it: along the current, faces in to the light, each with its own flutter.
    float fl = sin(uTime * uLive * (0.7 + iSeed.x) + iSeed.y * 40.0);
    float tau = 0.72 + 0.34 * wave_ + (iSeed.x - 0.5) * 1.5 + 0.3 * fl;
    vec4 qs = qmul(qturn(vec3(0.0, 1.0, 0.0), -ang - 1.5707963 + (iSeed.y - 0.5) * 0.5), qmul(qturn(vec3(1.0, 0.0, 0.0), -tau), qturn(vec3(0.0, 0.0, 1.0), (fract(iSeed.x * 7.3) - 0.5) * 0.7)));
    q = qmix(q, qs, up);
    // Down again, from the middle out, each into its place.
    float r1 = out_;
    float a1 = atan(w1.y, w1.x);
    float e = ez(dn);
    float da = a1 - ang;
    da -= 6.2831853 * floor(da / 6.2831853);
    ang += da * e;
    r = mix(r, r1, e);
    // It comes in over its place and sets down.
    y = mix(y, 0.0, pow(e, 1.7)) + sin(e * 3.14159) * 0.6;
    y -= ${(TILE.t / 2).toFixed(4)} * e;
    q = qmix(q, vec4(-0.70710678, 0.0, 0.0, 0.70710678), ez(dn * 1.12));
    p = vec3(c.x + cos(ang) * r, y, c.y + sin(ang) * r);
    // Not in the lens's face, nor between it and the one in the middle: the storm opens along the look.
    vec3 to_ = vec3(c.x, 1.3, c.y) - uLens;
    float al = clamp(dot(p - uLens, to_) / dot(to_, to_), 0.0, 1.0);
    vec3 lv = p - (uLens + to_ * al);
    float ld = max(length(lv), 1e-3);
    p += lv * (sqrt(ld * ld + mix(22.0, 5.0, al) * up * (1.0 - e)) / ld - 1.0);
    vNew = e;
  }
  seaP = p;
  seaQ = q;
}`;

/** Every tile's place in the pose texture: its position (and how new it is; -1 once it is gone), then its turn. */
const TEX = Math.ceil(Math.sqrt(N));
const vert = (direct: boolean) => /* glsl */ `
varying float vNew;
vec3 qrot(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
float seaK;
vec4 seaQ;
vec3 seaP;
attribute vec4 iSeed;
${
  direct
    ? `attribute vec3 iPos;\nattribute vec4 iQuat;\nattribute vec3 iSlot;\n${POSE}\nvoid seaPose() { poseOf(iPos, iQuat, iSeed, iSlot, seaP, seaQ, seaK, vNew); }`
    : `attribute float iId;
uniform highp sampler2D tPose;
void seaPose() {
  int i = int(iId + 0.5);
  ivec2 at = ivec2(i % ${TEX}, i / ${TEX});
  vec4 a = texelFetch(tPose, at, 0);
  seaQ = texelFetch(tPose, at + ivec2(${TEX}, 0), 0);
  seaP = a.xyz;
  seaK = a.w < 0.0 ? 0.0 : 1.0;
  vNew = max(a.w, 0.0);
}`
}`;

/** Tiles in each block of the sea (drawn, or not, together). */
const BLOCK = 9;

export class Sea {
  readonly group = new THREE.Group();
  /** The same tiles for the lens's depth (post.ts): drawn there with their own places. */
  readonly depth = new THREE.Group();
  readonly u = U;
  private blocks: { near: THREE.Mesh; far: THREE.Mesh; dNear: THREE.Mesh; dFar: THREE.Mesh; c: THREE.Vector3; r: number }[] = [];
  private storm: { mesh: THREE.Mesh; depth: THREE.Mesh; first: THREE.Mesh }[] = [];
  private under: THREE.Mesh;
  private hits = Array.from({ length: HITS }, () => ({ x: 0, z: 0, age: 1e9, amp: 0, speed: 11 }));
  private hit = 0;
  private spin = 0;
  /** The poses: a target twice as wide as it is high (places, turns), and the one triangle that fills it. */
  private poses: THREE.WebGLRenderTarget | null = null;
  private poseScene = new THREE.Scene();
  private poseCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  /** Is anything moving, or was it a moment ago? */
  private stirred = 2;

  /** `direct`: no way to write 32-bit numbers to a texture on this card; every corner works its own tile out. */
  constructor(face: THREE.IUniform, clay: THREE.IUniform, direct = false) {
    const L = (laid ??= lay());
    const VERT = vert(direct);
    if (!direct) {
      const tex = (src: Float32Array, n: number) => {
        const a = new Float32Array(TEX * TEX * 4);
        for (let i = 0; i < N; i++) for (let e = 0; e < n; e++) a[i * 4 + e] = src[i * n + e];
        const t = new THREE.DataTexture(a, TEX, TEX, THREE.RGBAFormat, THREE.FloatType);
        t.minFilter = t.magFilter = THREE.NearestFilter;
        t.needsUpdate = true;
        return { value: t };
      };
      this.poses = new THREE.WebGLRenderTarget(TEX * 2, TEX, { type: THREE.FloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false });
      U.tPose.value = this.poses.texture;
      const { tPose, ...rest } = U;
      void tPose;
      const tri = new THREE.Mesh(
        new THREE.PlaneGeometry(2, 2),
        new THREE.ShaderMaterial({
          depthTest: false,
          depthWrite: false,
          blending: THREE.NoBlending,
          uniforms: { ...rest, tPos: tex(L.pos, 3), tQuat: tex(L.quat, 4), tSeed: tex(L.seed, 4), tSlot: tex(L.slot, 3) },
          vertexShader: "void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }",
          fragmentShader: /* glsl */ `
precision highp float;
precision highp sampler2D;
uniform sampler2D tPos;
uniform sampler2D tQuat;
uniform sampler2D tSeed;
uniform sampler2D tSlot;
${POSE}
void main() {
  ivec2 c = ivec2(gl_FragCoord.xy);
  bool turn = c.x >= ${TEX};
  if (turn) c.x -= ${TEX};
  vec3 p; vec4 q; float k; float fresh;
  poseOf(texelFetch(tPos, c, 0).xyz, texelFetch(tQuat, c, 0), texelFetch(tSeed, c, 0), texelFetch(tSlot, c, 0).xyz, p, q, k, fresh);
  gl_FragColor = turn ? q : vec4(p, k > 0.0 ? fresh : -1.0);
}`,
        })
      );
      tri.frustumCulled = false;
      this.poseScene.add(tri);
    }
    const plain = (g: THREE.BufferGeometry) => {
      g.deleteAttribute("uv");
      return shared(g);
    };
    const near = plain(tablet(TILE.w, TILE.h, TILE.t, TILE.r, 0.009, 4));
    const far = plain(new THREE.BoxGeometry(TILE.w, TILE.h, TILE.t).toNonIndexed());
    // (For the lens's depth of the storm, at half the size and on the move, the edge's bevel is not there to be seen.)
    const shape = plain(tablet(TILE.w, TILE.h, TILE.t, TILE.r, 0, 2));
    const mat = seaMat(face, clay, VERT);
    const dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
    dm.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace("#include <common>", `#include <common>\n${VERT}`).replace("#include <begin_vertex>", `seaPose();\nvec3 transformed = qrot(seaQ, position) * seaK + seaP;`);
    };
    dm.customProgramCacheKey = () => "sea-depth";
    // The storm is many tiles deep: which one is in front is settled first, so only that one is lit.
    const pre = dm.clone();
    pre.onBeforeCompile = (s, gl) => {
      dm.onBeforeCompile(s, gl);
      s.vertexShader = s.vertexShader.replace("void main() {", "invariant gl_Position;\nvoid main() {");
    };
    pre.customProgramCacheKey = () => "sea-first";
    pre.colorWrite = false;

    const inst = (g: THREE.BufferGeometry, ids: number[]) => {
      const o = new THREE.InstancedBufferGeometry();
      o.setIndex(g.index);
      for (const k of ["position", "normal"]) o.setAttribute(k, g.getAttribute(k));
      const pack = (src: Float32Array, n: number) => {
        const a = new Float32Array(ids.length * n);
        ids.forEach((i, j) => {
          for (let e = 0; e < n; e++) a[j * n + e] = src[i * n + e];
        });
        return new THREE.InstancedBufferAttribute(a, n);
      };
      o.setAttribute("iSeed", pack(L.seed, 4));
      if (direct) {
        o.setAttribute("iPos", pack(L.pos, 3));
        o.setAttribute("iQuat", pack(L.quat, 4));
        o.setAttribute("iSlot", pack(L.slot, 3));
      } else o.setAttribute("iId", new THREE.InstancedBufferAttribute(new Float32Array(ids), 1));
      o.instanceCount = ids.length;
      return o;
    };
    const share = (g: THREE.BufferGeometry, from: THREE.InstancedBufferGeometry) => {
      const o = new THREE.InstancedBufferGeometry();
      o.setIndex(g.index);
      for (const k of ["position", "normal"]) o.setAttribute(k, g.getAttribute(k));
      for (const k of direct ? ["iPos", "iQuat", "iSeed", "iSlot"] : ["iSeed", "iId"]) o.setAttribute(k, from.getAttribute(k));
      o.instanceCount = from.instanceCount;
      return o;
    };
    const mesh = (g: THREE.BufferGeometry, m: THREE.Material, parent: THREE.Group, order = 1) => {
      const o = new THREE.Mesh(g, m);
      o.receiveShadow = true;
      o.renderOrder = order;
      // (The lens's depth and the shadow map have their own way of drawing these.)
      o.layers.set(SEA);
      parent.add(o);
      return o;
    };
    const cells = new Map<string, number[]>();
    for (let i = 0; i < N; i++) {
      const k = `${Math.floor(L.pos[i * 3] / BLOCK)}|${Math.floor(L.pos[i * 3 + 2] / BLOCK)}`;
      let c = cells.get(k);
      if (!c) cells.set(k, (c = []));
      c.push(i);
    }
    for (const ids of cells.values()) {
      // (Those on top first: what they cover is then never lit.)
      ids.sort((p, q) => L.seed[q * 4 + 3] - L.seed[p * 4 + 3]);
      const c = new THREE.Vector3();
      const box = new THREE.Box3();
      ids.forEach((i) => box.expandByPoint(c.set(L.pos[i * 3], L.pos[i * 3 + 1], L.pos[i * 3 + 2])));
      const ball = box.getBoundingSphere(new THREE.Sphere());
      ball.radius += 1.2;
      const ng = inst(near, ids);
      const fg = share(far, ng);
      ng.boundingSphere = fg.boundingSphere = ball;
      this.blocks.push({ near: mesh(ng, mat, this.group), far: mesh(fg, mat, this.group), dNear: mesh(ng, dm, this.depth), dFar: mesh(fg, dm, this.depth), c: ball.center, r: ball.radius });
    }
    // In the storm any tile may pass the lens: the ones that come closest are the well-made ones.
    const all = Array.from({ length: N }, (_, i) => i);
    const soft = plain(tablet(TILE.w, TILE.h, TILE.t, TILE.r, 0.009, 2));
    const from = (a: number, b: number) => all.filter((i) => L.slot[i * 3 + 2] >= a && L.slot[i * 3 + 2] < b);
    for (const [g, ids] of [
      [near, from(0, 0.045)],
      [soft, from(0.045, 0.17)],
      [far, from(0.17, 2)],
    ] as const) {
      const ig = inst(g, ids);
      const m = mesh(ig, mat, this.group);
      const d = mesh(g === far ? ig : share(shape, ig), dm, this.depth);
      const f = mesh(ig, pre, this.group, 0.5);
      m.frustumCulled = d.frustumCulled = f.frustumCulled = false;
      this.storm.push({ mesh: m, depth: d, first: f });
    }
    // What shows between them: more of the same, in the dark.
    const cols = 150;
    const rows = 70;
    const ug = new THREE.PlaneGeometry(X1 - X0 + 60, Z1 - Z0 + 14, cols, rows);
    ug.rotateX(-Math.PI / 2);
    ug.translate((X0 + X1) / 2, 0, (Z0 + Z1) / 2);
    const up = ug.getAttribute("position") as THREE.BufferAttribute;
    for (let i = 0; i < up.count; i++) up.setY(i, seaY(up.getX(i), up.getZ(i)) - 0.07);
    ug.computeVertexNormals();
    ug.deleteAttribute("uv");
    this.under = new THREE.Mesh(ug, hook(new THREE.MeshStandardMaterial({ color: new THREE.Color(0.1, 0.088, 0.07), roughness: 0.95, envMapIntensity: 0.25 }), {}));
    this.under.renderOrder = 2;
    this.under.receiveShadow = true;
    this.group.add(this.under);
  }

  /** Something heavy came down at (x, z). */
  strike(x: number, z: number, amp: number, speed = 11) {
    const h = this.hits[this.hit];
    this.hit = (this.hit + 1) % HITS;
    Object.assign(h, { x, z, amp, speed, age: 0 });
  }
  calm() {
    for (const h of this.hits) h.age = 1e9;
  }

  /** Work out where every tile is (once a frame, before the picture is drawn; not at all while they lie still). */
  step(gl: THREE.WebGLRenderer) {
    if (!this.poses) return;
    if (!this.group.visible) {
      this.stirred = 2;
      return;
    }
    const moving = U.uRise.value > 0 || U.uHitN.value > 0 || U.uTouch.value.w > 0.001;
    this.stirred = moving ? 2 : Math.max(0, this.stirred - 1);
    if (!this.stirred) return;
    const was = gl.getRenderTarget();
    const auto = gl.shadowMap.autoUpdate;
    gl.shadowMap.autoUpdate = false;
    gl.setRenderTarget(this.poses);
    gl.render(this.poseScene, this.poseCam);
    gl.setRenderTarget(was);
    gl.shadowMap.autoUpdate = auto;
  }

  /** What lies under it goes dark as they leave it. */
  update(o: { dt: number; time: number; rise: number; spin: number; lay: number; live: number; eye: THREE.Vector3; touch: THREE.Vector4; day: boolean }) {
    U.uLens.value.copy(o.eye);
    this.group.visible = this.depth.visible = !o.day;
    if (o.day) return;
    (this.under.material as THREE.MeshStandardMaterial).color.setRGB(0.1, 0.088, 0.07).multiplyScalar(1 - 0.9 * smooth(o.rise * 1.5));
    U.uTime.value = o.time;
    U.uLive.value = o.live;
    U.uRise.value = o.rise;
    U.uLay.value = o.lay;
    // It goes round on its own as well, as long as it hangs there.
    this.spin = o.rise > 0 ? this.spin + o.dt * 0.05 * o.live * (o.lay > 0 ? 0 : 1) : 0;
    U.uSpin.value = o.spin + this.spin;
    U.uTouch.value.copy(o.touch);
    let n = 0;
    for (const h of this.hits) {
      h.age += Math.min(o.dt, 1 / 30);
      const far = h.age * h.speed;
      if (far > 26) continue;
      U.uHit.value[n++].set(h.x, h.z, far, h.amp * Math.min(1, h.age * 14) * Math.exp(-h.age * 1.1));
    }
    U.uHitN.value = n;
    const storm = o.rise > 0;
    for (const s of this.storm) s.mesh.visible = s.depth.visible = s.first.visible = storm;
    for (const b of this.blocks) {
      const d = b.c.distanceTo(o.eye) - b.r;
      // (And the nearest patch first.)
      b.near.renderOrder = b.far.renderOrder = 1 + Math.min(0.9, b.c.distanceTo(o.eye) * 0.005);
      b.near.visible = b.dNear.visible = !storm && d < 9;
      b.far.visible = b.dFar.visible = !storm && d >= 9;
    }
    // The ground goes down into the dark as they leave it.
    this.under.visible = o.rise < 1;
    this.under.position.y = -6 * o.rise * o.rise;
  }
}
/** The sea's own layer (the lens sees it; the depth pass draws it with its own shader). */
export const SEA = 3;

function seaMat(face: THREE.IUniform, clay: THREE.IUniform, VERT: string) {
  const m = hook(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.3, metalness: 0, envMapIntensity: 1 }), {
    key: "sea",
    uniforms: { ...U, tFace: face, uClay: clay },
    vert: {
      pars: `invariant gl_Position;\n${VERT}\nvarying vec2 vTile;\nvarying float vFront;\nvarying vec3 vSeed;`,
      normal: `seaPose();\nobjectNormal = qrot(seaQ, objectNormal);`,
      begin: `vTile = position.xy / vec2(${TILE.w}, ${TILE.h}) + 0.5;\nvFront = step(0.5, normal.z);\nvSeed = iSeed.xzw;\ntransformed = qrot(seaQ, position) * seaK + seaP;`,
    },
    frag: {
      pars: `uniform float uRise;\nuniform sampler2D tFace;\nuniform vec3 uClay;\nvarying vec2 vTile;\nvarying float vFront;\nvarying vec3 vSeed;\nvarying float vNew;\nfloat seaAO;`,
      color: /* glsl */ `
vec3 clay = mix(uClay * (0.8 + 0.24 * vSeed.x), vec3(0.86, 0.855, 0.84), vNew);
seaAO = mix(vSeed.z, 1.0, min(1.0, uRise * 3.0));
if (vFront > 0.5) {
  vec2 cell = vec2(mod(vSeed.y + 0.5, ${ATLAS.cols}.0), floor((vSeed.y + 0.5) / ${ATLAS.cols}.0));
  cell.x = floor(cell.x);
  vec2 k = 1.0 / vec2(${ATLAS.cols}.0, ${ATLAS.rows}.0);
  vec2 uvT = (cell + clamp(vec2(vTile.x, 1.0 - vTile.y), 0.004, 0.996)) * k;
  vec2 dx = dFdx(vTile) * vec2(1.0, -1.0) * k;
  vec2 dy = dFdy(vTile) * vec2(1.0, -1.0) * k;
  vec3 ink = textureGrad(tFace, uvT, dx, dy).rgb;
  clay *= mix(ink, vec3(1.0), smoothstep(0.35, 0.95, vNew));
}
diffuseColor.rgb = clay;`,
      rough: `roughnessFactor = vFront > 0.5 ? 0.42 : 0.3;`,
      lit: `reflectedLight.indirectDiffuse *= seaAO;\nreflectedLight.directDiffuse *= mix(1.0, seaAO, 0.75);\nreflectedLight.indirectSpecular *= seaAO * seaAO;\nreflectedLight.directSpecular *= seaAO;`,
    },
  });
  return m;
}
export { LIGHT };
