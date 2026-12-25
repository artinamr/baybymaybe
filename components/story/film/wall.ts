import * as THREE from "three";
import { text, type Ctx } from "./ui";
import { hook } from "./mats";
import { LAMPS, rnd } from "./line";

/**
 * THE WALL: the factory's back wall is twenty thousand small plates, each on
 * its own pin, dark on one face and pale on the other. Turn them and they
 * make a picture: the time, a number, a moon. It is a display with weight
 * (each plate is a sprung thing that takes its moment to come round), so any
 * change runs across it as a wave, and scrubbing back plays it back.
 *
 * At night the wall is dark and its pictures pale. The turn sends one wave
 * out from the owner that leaves every plate pale side out: day. After it the
 * dark faces, out of sight, take the brand's indigo, and draw in that.
 */

export const PITCH = 0.27;
export const COLS = 342;
export const ROWS = 60;
const X0 = -23.5;
const Y0 = 0.1;
export const WALL_Z = -10;
const N = COLS * ROWS;
/** The picture is drawn this many times larger, then averaged down to one value a plate. */
const OVER = 4;

export const wallX = (col: number) => X0 + (col + 0.5) * PITCH;
export const wallY = (row: number) => Y0 + (row + 0.5) * PITCH;

/** Ripples that can be running over the wall at once. */
const RIPS = 14;
export type Ripple = { x: number; y: number; /** 1 turns the plates it passes right over. */ amp: number; speed?: number; width?: number; /** How far it carries (m); Infinity: it does not tire. */ reach?: number; delay?: number };

/** Draw in metres: x along the wall, y up from the floor. */
export type Pen = {
  ctx: Ctx;
  /** Text centred on (x, y), `h` metres tall (its capitals). */
  text: (s: string, x: number, y: number, h: number, weight?: number) => void;
  disc: (x: number, y: number, r: number, on?: boolean) => void;
  star: (x: number, y: number, r: number) => void;
  rect: (x: number, y: number, w: number, h: number) => void;
  check: (x: number, y: number, s: number) => void;
};

/** The plates are drawn a block at a time, so a close shot draws only the blocks in it, and a still block is left alone. */
const BLOCK = { c: 18, r: 30 };
const BC = COLS / BLOCK.c;
const BLOCKS = BC * (ROWS / BLOCK.r);
const PER = BLOCK.c * BLOCK.r;
const blockOf = (r: number, c: number) => Math.floor(r / BLOCK.r) * BC + Math.floor(c / BLOCK.c);

/** The plates' layer: the camera and the mirror see it; the depth pass does not. */
export const PLATES = 2;

export class Wall {
  readonly group = new THREE.Group();
  /** Each block's turns (all in one array, a block after another), which plate each entry is, and whether anything in the block moves. */
  private turns = new Float32Array(N * 2);
  private angles: THREE.InstancedBufferAttribute[] = [];
  private plate = new Int32Array(N);
  private awake = new Uint8Array(BLOCKS).fill(1);
  private cur = new Float32Array(N);
  private vel = new Float32Array(N);
  private pic = new Float32Array(N);
  private base = new Uint8Array(N);
  private wait = new Float32Array(N);
  private kick = new Float32Array(N);
  private big: HTMLCanvasElement;
  private small: HTMLCanvasElement;
  private pen: Pen;
  private smallCtx: Ctx;
  private key = "";
  private waveK = 0;
  /** How much of the wall is moving (0..1), for the score. */
  activity = 0;
  readonly u = {
    uDark: { value: new THREE.Color(0.016, 0.0165, 0.021) },
    uPale: { value: new THREE.Color(0.78, 0.72, 0.6) },
    uGlow: { value: 0 },
    /** The indigo faces' own light (the moon, on the new line's one night). */
    uMoon: { value: 0 },
    uWash: { value: 0 },
    uDayK: { value: 0 },
    uTime: { value: 0 },
    uBreath: { value: 1 },
    /** Each ripple: where it starts (x, y), how far its front has got, how strong; and its width and reach. */
    uRipA: { value: Array.from({ length: RIPS }, () => new THREE.Vector4(0, 0, 0, 0)) },
    uRipB: { value: Array.from({ length: RIPS }, () => new THREE.Vector2(1, 1)) },
    /** How many are running (they come first in the two lists). */
    uRipN: { value: 0 },
  };
  private rips = Array.from({ length: RIPS }, () => ({ x: 0, y: 0, width: 1, fade: 1, age: 1e9, speed: 14, max: 0 }));
  private rip = 0;
  private back: THREE.MeshStandardMaterial;

  constructor() {
    const g = new THREE.BoxGeometry(PITCH * 0.93, PITCH * 0.93, 0.02);
    g.deleteAttribute("uv");
    const mat = hook(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.42, metalness: 0.0, envMapIntensity: 2.4 }), {
      key: "wall",
      uniforms: this.u,
      vert: {
        pars: `attribute vec2 aTurn;
attribute vec3 aSeat;
uniform float uTime;
uniform float uBreath;
uniform vec4 uRipA[${RIPS}];
uniform vec2 uRipB[${RIPS}];
uniform int uRipN;
varying float vFace;
varying float vEdge;
float plateAngle() {
  float a = aTurn.x * 3.14159265 + aSeat.z;
  vec2 cr = (aSeat.xy - vec2(${X0.toFixed(2)}, ${Y0.toFixed(2)})) / ${PITCH.toFixed(3)};
  // A slow swell passes over it, so the light on it is never quite still.
  a += uBreath * 0.035 * sin(cr.x * 0.09 - uTime * 0.55 + sin(cr.y * 0.21 + uTime * 0.2) * 1.4);
  a += aTurn.y * 0.9 * sin(uTime * 9.0 - (cr.x + cr.y) * 0.5);
  // What happens on the line runs out over the wall: a front of plates turning over and back.
  for (int i = 0; i < ${RIPS}; i++) {
    if (i >= uRipN) break;
    float d = length(aSeat.xy - uRipA[i].xy);
    float f = (d - uRipA[i].z + aSeat.z * 9.0) / uRipB[i].x;
    a += 3.14159265 * uRipA[i].w * exp(-f * f) * exp(-d / uRipB[i].y);
  }
  return a;
}`,
        normal: `float wa = plateAngle();
float wc = cos(wa), ws = sin(wa);
vFace = objectNormal.z;
vEdge = abs(objectNormal.z);
objectNormal = vec3(objectNormal.x, objectNormal.y * wc - objectNormal.z * ws, objectNormal.y * ws + objectNormal.z * wc);`,
        begin: `transformed = vec3(transformed.x, transformed.y * wc - transformed.z * ws, transformed.y * ws + transformed.z * wc);`,
      },
      frag: {
        pars: `uniform vec3 uDark;\nuniform vec3 uPale;\nuniform float uGlow;\nuniform float uMoon;\nuniform float uWash;\nuniform float uDayK;\nvarying float vFace;\nvarying float vEdge;`,
        // The front (+z) face is dark, the back pale.
        color: `float pale = step(vFace, -0.5);
diffuseColor.rgb = mix(uDark, uPale, pale);
if (vEdge < 0.5) diffuseColor.rgb = mix(uDark * (1.0 - uDayK), uPale, mix(0.18, 0.82, uDayK));`,
        rough: `roughnessFactor = mix(0.36, 0.62, pale);`,
        emissive: `totalEmissiveRadiance += uPale * uGlow * pale + vec3(0.42, 0.3, 1.0) * uMoon * (1.0 - pale) * step(0.5, vEdge);
if (uWash > 0.0) {
  // The lamps' spill: each plate sits a hair off true, so each takes the light a little differently.
  float lit = 0.35 + 0.65 * clamp(0.5 + normal.y * 5.0, 0.0, 1.0);
  float wash = 0.0;
  for (int i = 0; i < ${LAMPS.length}; i++) {
    vec2 d = (vWPos.xy - vec2(uPools[i].x, 4.6)) / vec2(5.5, 4.2);
    wash += uPools[i].w * exp(-dot(d, d));
  }
  totalEmissiveRadiance += vec3(1.0, 0.8, 0.62) * wash * lit * uWash * mix(1.0, 3.0, pale);
}`,
      },
    });
    const m = new THREE.Matrix4();
    for (let b = 0; b < BLOCKS; b++) {
      const r0 = Math.floor(b / BC) * BLOCK.r;
      const c0 = (b % BC) * BLOCK.c;
      const bg = new THREE.BufferGeometry();
      bg.setIndex(g.index);
      bg.setAttribute("position", g.getAttribute("position"));
      bg.setAttribute("normal", g.getAttribute("normal"));
      const mesh = new THREE.InstancedMesh(bg, mat, PER);
      const seat = new Float32Array(PER * 3);
      for (let j = 0; j < PER; j++) {
        const r = r0 + Math.floor(j / BLOCK.c);
        const c = c0 + (j % BLOCK.c);
        const i = r * COLS + c;
        this.plate[b * PER + j] = i;
        m.makeTranslation(wallX(c), wallY(r), WALL_Z);
        mesh.setMatrixAt(j, m);
        seat[j * 3] = wallX(c);
        seat[j * 3 + 1] = wallY(r);
        // Each sits a hair off true.
        seat[j * 3 + 2] = (rnd(i) - 0.5) * 0.075;
      }
      // x: how far round it is (0 dark side out, 1 pale); y: how hard the pointer has stirred it.
      const turn = new THREE.InstancedBufferAttribute(this.turns.subarray(b * PER * 2, (b + 1) * PER * 2), 2);
      turn.setUsage(THREE.DynamicDrawUsage);
      this.angles.push(turn);
      bg.setAttribute("aTurn", turn);
      bg.setAttribute("aSeat", new THREE.InstancedBufferAttribute(seat, 3));
      const w = (BLOCK.c * PITCH) / 2;
      const h = (BLOCK.r * PITCH) / 2;
      mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(X0 + c0 * PITCH + w, Y0 + r0 * PITCH + h, WALL_Z), Math.hypot(w, h) + PITCH);
      mesh.receiveShadow = false;
      // The lens takes its depth from the wall behind the plates: their gaps are not corners to shade.
      mesh.layers.set(PLATES);
      // Drawn after what stands in front of it (nothing hidden is shaded).
      mesh.renderOrder = 3;
      this.group.add(mesh);
    }
    this.back = hook(new THREE.MeshStandardMaterial({ color: 0x050506, roughness: 0.9 }), {});
    const back = new THREE.Mesh(new THREE.PlaneGeometry(COLS * PITCH + 60, ROWS * PITCH + 30), this.back);
    back.position.set(X0 + (COLS * PITCH) / 2, Y0 + (ROWS * PITCH) / 2, WALL_Z - 0.2);
    back.renderOrder = 4;
    this.group.add(back);

    this.big = document.createElement("canvas");
    this.big.width = COLS * OVER;
    this.big.height = ROWS * OVER;
    this.small = document.createElement("canvas");
    this.small.width = COLS;
    this.small.height = ROWS;
    const ctx = this.big.getContext("2d")!;
    this.smallCtx = this.small.getContext("2d", { willReadFrequently: true })!;
    const px = (x: number) => ((x - X0) / PITCH) * OVER;
    const py = (y: number) => (ROWS - (y - Y0) / PITCH) * OVER;
    const k = OVER / PITCH;
    this.pen = {
      ctx,
      text: (s, x, y, h, weight = 600) => {
        // Inter's capitals are 0.727 of its size.
        const size = (h * k) / 0.727;
        text(ctx, s, px(x), py(y) + (h * k) / 2, { size, weight, color: "#fff", align: "center", track: -size * 0.02 });
      },
      disc: (x, y, r, on = true) => {
        ctx.beginPath();
        ctx.arc(px(x), py(y), r * k, 0, Math.PI * 2);
        ctx.fillStyle = on ? "#fff" : "#000";
        ctx.fill();
      },
      star: (x, y, r) => {
        ctx.beginPath();
        for (let i = 0; i < 10; i++) {
          const a = -Math.PI / 2 + (i * Math.PI) / 5;
          const rr = (i % 2 ? 0.44 : 1) * r * k;
          ctx.lineTo(px(x) + Math.cos(a) * rr, py(y) + Math.sin(a) * rr);
        }
        ctx.closePath();
        ctx.fillStyle = "#fff";
        ctx.fill();
      },
      rect: (x, y, w, h) => {
        ctx.fillStyle = "#fff";
        ctx.fillRect(px(x - w / 2), py(y + h / 2), w * k, h * k);
      },
      check: (x, y, s) => {
        ctx.beginPath();
        ctx.moveTo(px(x - s * 0.5), py(y));
        ctx.lineTo(px(x - s * 0.12), py(y - s * 0.38));
        ctx.lineTo(px(x + s * 0.52), py(y + s * 0.42));
        ctx.strokeStyle = "#fff";
        ctx.lineWidth = s * k * 0.17;
        ctx.lineCap = "square";
        ctx.stroke();
      },
    };
  }

  /** Show a picture. `key` names it: the wall redraws only when the key changes; `from` is where the change starts (x). */
  show(key: string, draw: (p: Pen) => void, from = 24, spread = 0.014) {
    if (key === this.key) return;
    this.key = key;
    const { ctx } = this.pen;
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, this.big.width, this.big.height);
    draw(this.pen);
    const s = this.smallCtx;
    s.imageSmoothingEnabled = true;
    s.imageSmoothingQuality = "high";
    s.drawImage(this.big, 0, 0, COLS, ROWS);
    const d = s.getImageData(0, 0, COLS, ROWS).data;
    for (let r = 0; r < ROWS; r++)
      for (let c = 0; c < COLS; c++) {
        const i = r * COLS + c;
        // At a letter's edge a plate stops part of the way round: it shows as much of its pale face as the letter covers of it.
        const cover = Math.min(1, d[((ROWS - 1 - r) * COLS + c) * 4] / 235);
        const on = cover < 0.36 ? 0 : cover > 0.74 ? 1 : 1 - Math.acos(cover) / Math.PI;
        if (Math.abs(on - this.pic[i]) > 0.01) {
          this.pic[i] = on;
          this.awake[blockOf(r, c)] = 1;
          this.wait[i] = Math.abs(wallX(c) - from) * spread + rnd(i + 9) * 0.16 + (ROWS - r) * 0.004;
        }
      }
  }

  /** The turn's wave: how far it has got from (24, 1) over the wall, 0 none … 1 all of it. */
  wave(k: number) {
    if (k === this.waveK) return;
    this.waveK = k;
    const R = k * 50;
    for (let r = 0; r < ROWS; r++)
      for (let c = 0; c < COLS; c++) {
        const i = r * COLS + c;
        const d = Math.hypot(wallX(c) - 24.4, (wallY(r) - 1) * 1.25) + rnd(i + 3) * 1.6;
        const b = k >= 1 || (k > 0 && d < R) ? 1 : 0;
        if (b !== this.base[i]) {
          this.base[i] = b;
          this.awake[blockOf(r, c)] = 1;
          this.wait[i] = 0;
        }
      }
  }

  /** The pointer passes over the wall: the plates under it stir. */
  stir(x: number, y: number, v: number) {
    const R = 1.5;
    const c0 = Math.max(0, Math.floor((x - R - X0) / PITCH));
    const c1 = Math.min(COLS - 1, Math.ceil((x + R - X0) / PITCH));
    const r0 = Math.max(0, Math.floor((y - R - Y0) / PITCH));
    const r1 = Math.min(ROWS - 1, Math.ceil((y + R - Y0) / PITCH));
    for (let r = r0; r <= r1; r++)
      for (let c = c0; c <= c1; c++) {
        const q = 1 - Math.hypot(wallX(c) - x, wallY(r) - y) / R;
        if (q <= 0) continue;
        this.kick[r * COLS + c] = Math.max(this.kick[r * COLS + c], q * q * v);
        this.awake[blockOf(r, c)] = 1;
      }
  }

  /** Something has happened at (x, y): send it out over the wall. */
  ripple(r: Ripple) {
    const i = this.rip;
    this.rip = (i + 1) % RIPS;
    const speed = r.speed ?? 13;
    const reach = r.reach ?? 11;
    this.rips[i] = { x: r.x, y: r.y, width: r.width ?? 1.05, fade: Number.isFinite(reach) ? reach : 1e6, age: -(r.delay ?? 0), speed, max: Number.isFinite(reach) ? reach * 3.4 : 170 };
    this.amps[i] = r.amp;
  }
  private amps = new Float32Array(RIPS);
  /** Stop them all (a jump along the film). */
  calm() {
    this.rips.forEach((r) => (r.age = 1e9));
  }

  update(dt: number, time: number, snap: boolean, breath: number) {
    this.u.uTime.value = time;
    this.u.uBreath.value = breath;
    const step = Math.min(dt, 1 / 30);
    let running = 0;
    let n = 0;
    for (let i = 0; i < RIPS; i++) {
      const r = this.rips[i];
      r.age += step;
      const far = r.age * r.speed;
      if (r.age <= 0 || far >= r.max) continue;
      // It comes up as it starts and dies away at the end of its reach.
      this.u.uRipA.value[n].set(r.x, r.y, far, this.amps[i] * Math.min(1, r.age * 9) * Math.min(1, (r.max - far) / 4));
      this.u.uRipB.value[n++].set(r.width, r.fade);
      running += 0.05 * this.amps[i];
    }
    this.u.uRipN.value = n;
    this.activity = Math.min(0.2, running);
    let moving = 0;
    for (let b = 0; b < BLOCKS; b++) if (snap || this.awake[b]) moving += this.block(b, step, snap);
    this.activity += moving / N;
  }

  /** Move one block's plates on; how many of them are on their way. */
  private block(b: number, step: number, snap: boolean) {
    const a = this.turns;
    let moving = 0;
    let awake = 0;
    const w = 11;
    for (let e = b * PER; e < (b + 1) * PER; e++) {
      const i = this.plate[e];
      // Pale side out: 1. A picture is the other face from its ground.
      const g = this.base[i] ? 1 - this.pic[i] : this.pic[i];
      if (snap) {
        this.cur[i] = g;
        this.vel[i] = 0;
        this.wait[i] = 0;
        this.kick[i] = 0;
      } else if (this.wait[i] > 0) {
        this.wait[i] -= step;
        awake++;
      } else {
        const d = g - this.cur[i];
        if (Math.abs(d) > 0.0005 || Math.abs(this.vel[i]) > 0.002) {
          // A touch under critical: it comes round, goes a hair past, and sits.
          this.vel[i] += (w * w * d - 1.25 * w * this.vel[i]) * step;
          this.cur[i] += this.vel[i] * step;
          awake++;
          if (Math.abs(d) > 0.02) moving++;
        }
      }
      if (this.kick[i] > 0) {
        this.kick[i] = this.kick[i] < 0.004 ? 0 : this.kick[i] * Math.exp(-step * 2.6);
        awake++;
      }
      a[e * 2] = this.cur[i];
      a[e * 2 + 1] = this.kick[i];
    }
    this.angles[b].needsUpdate = true;
    this.awake[b] = awake ? 1 : 0;
    return moving;
  }

  colours(day: number, glow: number, waveDone: boolean, moon = 0) {
    this.u.uMoon.value = moon;
    const k = day;
    this.u.uPale.value.setRGB(0.78 + 0.08 * k, 0.72 + 0.135 * k, 0.6 + 0.245 * k);
    if (waveDone) this.u.uDark.value.setRGB(0.09, 0.043, 0.76);
    else this.u.uDark.value.setRGB(0.0165, 0.017, 0.0215);
    this.u.uGlow.value = glow;
    this.u.uWash.value = 0.011 * (1 - k);
    this.u.uDayK.value = k;
    this.back.color.setRGB(0.003 + 0.7 * k, 0.003 + 0.695 * k, 0.0035 + 0.68 * k);
  }
}
