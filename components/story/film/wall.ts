import * as THREE from "three";
import { text, type Ctx } from "./ui";
import { AIR_FN, LIGHT, POOL_FN } from "./atmos";
import { LAMPS } from "./line";

/**
 * THE WALL: the far end of the hall is a hundred and fifteen metres of small
 * plates, seventy thousand of them, each on its own pin, dark on one face and
 * pale on the other. Turn them and they make a picture: the time, a number, a
 * moon. It is a display with weight (each plate is a sprung thing that takes
 * its moment to come round), so any change runs across it as a wave.
 *
 * It costs one flat card. The plates' springs are worked out on the graphics
 * card, a pixel to a plate; the card's shader then finds, for every point of
 * the picture, which plate the eye meets there and how it is turned.
 *
 * At night the wall is dark and its pictures pale. The turn sends one wave out
 * from the owner that leaves every plate pale side out: day. After it the dark
 * faces, out of sight, take the brand's indigo, and draw in that.
 */

export const PITCH = 0.24;
export const COLS = 480;
export const ROWS = 170;
/** Past its ends the wall goes on, with nothing to say (columns). */
const PAST = 260;
const X0 = 24.4 - (COLS * PITCH) / 2;
const Y0 = -2.6;
export const WALL_Z = -36;
const N = COLS * ROWS;
/** The picture is printed across the plates this many times finer than they are; averaged down, it says which of them must turn. */
const OVER = 4;

/** Ripples that can be running over the wall at once. */
const RIPS = 14;
export type Ripple = { x: number; y: number; /** 1 turns the plates it passes right over. */ amp: number; speed?: number; width?: number; /** How far it carries (m); Infinity: it does not tire. */ reach?: number; delay?: number };

/** Draw in metres: x along the wall, y up from the floor. */
export type Pen = {
  ctx: Ctx;
  /** Text centred on (x, y), `h` metres tall (its capitals). */
  text: (s: string, x: number, y: number, h: number, weight?: number) => void;
  disc: (x: number, y: number, r: number, on?: boolean) => void;
};

const SIZE = `vec2(${COLS}.0, ${ROWS}.0)`;
const QUAD = `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

export class Wall {
  readonly group = new THREE.Group();
  private pic: THREE.DataTexture;
  private data = new Uint8Array(N);
  /** What is printed on the plates' other faces: this picture, and the last one (it goes as they turn back). */
  private prints: THREE.DataTexture[] = [];
  private printData: Uint8Array[] = [];
  private a: THREE.WebGLRenderTarget;
  private b: THREE.WebGLRenderTarget;
  private sim: THREE.ShaderMaterial;
  private simScene = new THREE.Scene();
  private simCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private big: HTMLCanvasElement;
  private pen: Pen;
  private key = "";
  private owed = 0;
  private snap = true;
  private changed = 0;
  private since = 1e9;
  /** How much of the wall is moving (0..1), for the score. */
  activity = 0;
  readonly u = {
    tState: { value: null as THREE.Texture | null },
    tPrint: { value: null as THREE.Texture | null },
    tWas: { value: null as THREE.Texture | null },
    uWas: { value: 0 },
    uDark: { value: new THREE.Color(0.017, 0.018, 0.022) },
    uPale: { value: new THREE.Color(0.86, 0.79, 0.68) },
    uInk: { value: new THREE.Color(0.105, 0.047, 0.871) },
    /** The letters' own light by night. */
    uGlow: { value: 0 },
    /** The indigo's own light (the new line's one night). */
    uMoon: { value: 0 },
    /** Light down the wall from the roof, and up it from the lamps. */
    uTopL: { value: new THREE.Color(0, 0, 0) },
    uLampL: { value: new THREE.Color(0, 0, 0) },
    /** The day: how far its wave has got, and the sky and the sun's colours. */
    uWave: { value: 0 },
    uSky: { value: new THREE.Color(0.7, 0.72, 0.76) },
    uSun: { value: new THREE.Color(1, 0.97, 0.92) },
  };
  private s = {
    tPrev: { value: null as THREE.Texture | null },
    tPic: { value: null as THREE.Texture | null },
    uDt: { value: 0 },
    uSnap: { value: 1 },
    uFresh: { value: 0 },
    uFrom: { value: new THREE.Vector2(24, 0.014) },
    uTime: { value: 0 },
    uBreath: { value: 1 },
    uStir: { value: new THREE.Vector4(0, 0, 0, 0) },
    uRipA: { value: Array.from({ length: RIPS }, () => new THREE.Vector4(0, 0, 0, 0)) },
    uRipB: { value: Array.from({ length: RIPS }, () => new THREE.Vector2(1, 1)) },
    uRipN: { value: 0 },
  };
  private rips = Array.from({ length: RIPS }, () => ({ x: 0, y: 0, width: 1, fade: 1, age: 1e9, speed: 14, max: 0 }));
  private amps = new Float32Array(RIPS);
  private rip = 0;

  constructor() {
    this.pic = new THREE.DataTexture(this.data, COLS, ROWS, THREE.RedFormat, THREE.UnsignedByteType);
    this.pic.minFilter = this.pic.magFilter = THREE.NearestFilter;
    this.pic.unpackAlignment = 1;
    this.pic.needsUpdate = true;
    this.s.tPic.value = this.pic;
    for (let i = 0; i < 2; i++) {
      const d = new Uint8Array(N * OVER * OVER);
      const t = new THREE.DataTexture(d, COLS * OVER, ROWS * OVER, THREE.RedFormat, THREE.UnsignedByteType);
      t.minFilter = t.magFilter = THREE.LinearFilter;
      t.unpackAlignment = 1;
      t.needsUpdate = true;
      this.printData.push(d);
      this.prints.push(t);
    }
    this.u.tPrint.value = this.prints[0];
    this.u.tWas.value = this.prints[1];
    const rt = () => new THREE.WebGLRenderTarget(COLS, ROWS, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false });
    this.a = rt();
    this.b = rt();
    // x: how far round (turns of half a circle); y: how fast; z: how long it still waits; w: what else is moving it (radians).
    this.sim = new THREE.ShaderMaterial({
      depthTest: false,
      depthWrite: false,
      uniforms: this.s,
      vertexShader: QUAD,
      fragmentShader: /* glsl */ `
varying vec2 vUv;
uniform sampler2D tPrev;
uniform sampler2D tPic;
uniform float uDt;
uniform float uSnap;
uniform float uFresh;
uniform vec2 uFrom;
uniform float uTime;
uniform float uBreath;
uniform vec4 uStir;
uniform vec4 uRipA[${RIPS}];
uniform vec2 uRipB[${RIPS}];
uniform int uRipN;
float h1(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
void main() {
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec4 s = texelFetch(tPrev, c, 0);
  float cover = texelFetch(tPic, c, 0).r;
  // Any plate a letter touches turns over; the letter's edge is printed on it.
  float on = step(0.012, cover);
  vec2 w = vec2(${X0.toFixed(3)}, ${Y0.toFixed(3)}) + (vec2(c) + 0.5) * ${PITCH.toFixed(3)};
  float r = h1(vec2(c));
  if (uFresh > 0.5 && abs(on - s.x) > 0.01) s.z = abs(w.x - uFrom.x) * uFrom.y + r * 0.2 + max(0.0, 12.0 - w.y) * 0.012;
  float d = length(w - uStir.xy);
  s.y += uStir.w * exp(-d * d / (uStir.z * uStir.z)) * (0.6 + 0.8 * r);
  if (uSnap > 0.5) s = vec4(on, 0.0, 0.0, 0.0);
  else {
    s.z = max(0.0, s.z - uDt);
    float g = s.z > 0.0 ? s.x : on;
    // A touch under critical: it comes round, goes a hair past, and sits.
    for (int i = 0; i < 2; i++) {
      s.y += ((g - s.x) * 100.0 - 12.5 * s.y) * uDt * 0.5;
      s.x += s.y * uDt * 0.5;
    }
  }
  // A slow swell passes over it, so the light on it is never quite still; each sits a hair off true.
  // (By day the light is even, and every plate off true would show as a stain.)
  float a = (r - 0.5) * 0.07 * (0.2 + 0.8 * uBreath);
  a += uBreath * (0.075 * sin(w.x * 0.21 - uTime * 0.5 + sin(w.y * 0.17 + uTime * 0.23) * 1.7) + 0.05 * sin(w.x * 0.09 + w.y * 0.32 + uTime * 0.37));
  for (int i = 0; i < ${RIPS}; i++) {
    if (i >= uRipN) break;
    float e = length(w - uRipA[i].xy);
    float f = (e - uRipA[i].z + (r - 0.5) * 0.7) / uRipB[i].x;
    a += 3.14159265 * uRipA[i].w * exp(-f * f) * exp(-e / uRipB[i].y);
  }
  s.w = a;
  gl_FragColor = s;
}`,
    });
    const tri = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.sim);
    tri.frustumCulled = false;
    this.simScene.add(tri);

    const W = COLS * PITCH;
    const H = ROWS * PITCH;
    const mat = new THREE.ShaderMaterial({
      toneMapped: false,
      uniforms: { ...LIGHT, ...this.u },
      vertexShader: `varying vec3 vW; varying vec2 vC; void main() { vC = vec2(mix(-${PAST}.0, ${COLS + PAST}.0, uv.x), uv.y * ${ROWS}.0); vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }`,
      fragmentShader: /* glsl */ `
varying vec3 vW;
varying vec2 vC;
uniform sampler2D tState;
uniform sampler2D tPrint;
uniform sampler2D tWas;
uniform float uWas;
uniform vec3 uDark;
uniform vec3 uPale;
uniform vec3 uInk;
uniform float uGlow;
uniform float uMoon;
uniform vec3 uTopL;
uniform vec3 uLampL;
uniform float uWave;
uniform vec3 uSky;
uniform vec3 uSun;
${POOL_FN}
${AIR_FN}
float h1(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
const float A = 0.482;
/** A plate's edge: exact when close; from far off only as dark as the gap is wide (no moire). */
float edge(float d, float w, float half_) {
  float c = clamp((A - d) / w + 0.5, 0.0, 1.0);
  return d <= half_ ? 1.0 - (1.0 - c) * min(1.0, 2.0 * max(half_ - A, 0.0) / w) : c;
}
/**
 * The letters' own edge, drawn as a line and not as the picture's squares: the
 * print read smoothly (a cubic B-spline in four taps), and cut where it is half
 * ink, one pixel of the screen wide. (Up close a square of the print is three pixels.)
 */
float letter(sampler2D t, vec2 q, vec2 px) {
  vec2 p = q * ${OVER}.0 - 0.5;
  vec2 i = floor(p), f = p - i;
  vec2 g = 1.0 - f;
  vec2 w0 = g * g * g / 6.0, w1 = 2.0 / 3.0 - f * f * (1.0 - 0.5 * f), w2 = 2.0 / 3.0 - g * g * (1.0 - 0.5 * g), w3 = f * f * f / 6.0;
  vec2 a = w0 + w1, b = w2 + w3;
  vec2 size = ${SIZE} * ${OVER}.0;
  vec2 ta = (i - 0.5 + w1 / a) / size, tb = (i + 1.5 + w3 / b) / size;
  float v = a.y * (a.x * textureLod(t, ta, 0.0).r + b.x * textureLod(t, vec2(tb.x, ta.y), 0.0).r) + b.y * (a.x * textureLod(t, vec2(ta.x, tb.y), 0.0).r + b.x * textureLod(t, tb, 0.0).r);
  return clamp((v - 0.5) * max(1.0, 1.9 / (${OVER}.0 * max(px.x, px.y))) + 0.5, 0.0, 1.0);
}
/** How much of this point a plate in row j covers, how far it stands out, and its turn. */
vec3 meet(vec2 q, float j, float slope, vec2 px, out float ang, out float pale, out float day, out float pr) {
  vec2 cell = vec2(floor(q.x), floor(q.y) + j);
  vec4 s = texelFetch(tState, ivec2(clamp(cell, vec2(0.0), ${SIZE} - 1.0)), 0);
  vec2 c = vec2(${X0.toFixed(3)}, ${Y0.toFixed(3)}) + (cell + 0.5) * ${PITCH.toFixed(3)};
  // The day's wave: past it, the ground is pale and the picture dark.
  float r = h1(cell);
  float dd = (uWave - length((c - vec2(24.4, 2.0)) * vec2(1.0, 1.15)) + r * 2.4) / 9.0;
  day = smoothstep(0.0, 1.0, dd);
  float flip = day * day * (3.0 - 2.0 * day);
  ang = 3.14159265 * (s.x + flip) + s.w;
  float ca = cos(ang), sa = sin(ang);
  float y0 = q.y - (floor(q.y) + j + 0.5);
  float k = ca - slope * sa;
  float ak = max(abs(k), 0.035);
  float t = y0 / (k < 0.0 ? -ak : ak);
  float w = max(px.y / ak, 1e-4);
  float cov = edge(abs(t), w, 0.5 / ak);
  float gx = edge(abs(fract(q.x) - 0.5), px.x, 0.5);
  pale = k < 0.0 ? 1.0 : 0.0;
  // The letter, where it crosses this plate. (One only passing round shows its whole other face.)
  // (Coming round into the day it is bare: only a letter's plates are inked.)
  float bare = 1.0 - step(0.5, day);
  pr = bare;
  if (s.x > 0.35) {
    vec2 at = vec2(q.x, floor(q.y) + j + 0.5 + clamp(k < 0.0 ? -t : t, -0.5, 0.5));
    pr = letter(tPrint, at, px);
    if (uWas > 0.0) pr = max(pr, letter(tWas, at, px) * uWas);
    pr = max(pr, bare * (1.0 - smoothstep(0.35, 0.65, s.x)));
  }
  return vec3(cov * gx, t * sa, t);
}
vec3 shade(float ang, float pale, float day, float pr, vec3 rd, vec2 cell) {
  float ca = cos(ang), sa = sin(ang);
  vec3 n = vec3(0.0, -sa, ca) * (pale > 0.5 ? -1.0 : 1.0);
  float r = h1(cell + 3.1);
  // A picture by day is the other face, in the brand's colour.
  float pn = max(pr, smoothstep(0.0, 0.3, day));
  vec3 night = pale > 0.5 ? mix(uDark, uPale, pn) : uDark;
  const vec3 clay = vec3(0.8, 0.795, 0.78);
  vec3 light = pale > 0.5 ? clay : mix(clay, uInk, pr);
  vec3 alb = mix(night, light, step(0.5, day)) * (1.0 + (0.08 * r - 0.04) * (1.0 - 0.6 * day) + pr * (0.02 - 0.05 * r));
  vec3 rfl = reflect(rd, n);
  float fr = 0.04 + 0.96 * pow(clamp(1.0 + dot(rd, n), 0.0, 1.0), 5.0);
  // Night: a cold light falls down it from the roof, the lamps' warmth comes up it from the line.
  vec3 c = vec3(0.0);
  if (day < 1.0) {
    float top = smoothstep(2.0, 30.0, vW.y);
    vec3 top_ = uTopL * (0.22 + 1.5 * top * top);
    float lamp = 0.0;
    for (int i = 0; i < ${LAMPS.length}; i++) {
      vec2 d = (vW.xy - vec2(uPools[i].x + (uPools[i].x - 24.0) * 0.35, 1.0)) / vec2(8.5, 9.0);
      lamp += uPools[i].w * exp(-dot(d, d));
    }
    vec3 low = uLampL * lamp;
    float dt_ = max(0.0, dot(n, normalize(vec3(0.0, 0.86, 0.5))));
    float dl = max(0.0, dot(n, normalize(vec3(0.0, -0.32, 0.94))));
    c = alb * (top_ * (0.18 + dt_) + low * (0.25 + dl) + 0.05);
    float sh = pale > 0.5 ? mix(1.0, 0.25, pn) : 1.0;
    float gt = max(0.0, dot(rfl, normalize(vec3(0.12, 0.62, 0.78))));
    float gLow = max(0.0, dot(rfl, normalize(vec3(-0.1, -0.05, 1.0))));
    float g8 = gt * gt; g8 *= g8; g8 *= g8;
    float l8 = gLow * gLow; l8 *= l8; l8 *= l8;
    c += sh * (top_ * g8 * 0.2 + low * l8 * 0.13);
    c += pale * pr * uPale * uGlow * (0.94 + 0.06 * r) * (0.55 + 0.45 * clamp(abs(ca) * 1.2, 0.0, 1.0));
  }
  if (day > 0.0) {
    float sky = 0.62 + 0.38 * n.y + 0.1 * n.z;
    vec3 L = uSunDir;
    float su = max(0.0, dot(n, normalize(vec3(L.x, L.y, max(L.z, 0.25)))));
    float win = windowAt(vec3(vW.x, vW.y, ${WALL_Z.toFixed(1)}));
    vec3 d = alb * (uSky * sky + uSun * su * win);
    d += fr * uSky * 0.35;
    if (pale < 0.5) d += uInk * uMoon * pr;
    // A sheen where a plate turns the window back at you.
    float gl = max(0.0, dot(rfl, normalize(vec3(L.x * 0.6, 0.42, 0.8))));
    gl *= gl; gl *= gl; gl *= gl;
    d += uSun * gl * gl * 0.3;
    // The ink is ink: no light on it washes it out.
    if (pale < 0.5) d = mix(d, uInk * (0.62 + 0.5 * su * win + 0.12 * sky + uMoon * 0.5), pr);
    c = mix(c, d, day);
  }
  return c;
}
void main() {
  vec3 rd = normalize(vW - cameraPosition);
  float slope = rd.y / min(rd.z, -0.05);
  vec2 px = max(fwidth(vC), vec2(1e-4));
  vec2 q = vC;
  // What is behind the plates: a dark cavity, a little light in it when they turn.
  vec3 back = mix(vec3(0.0016, 0.0018, 0.0024) + uTopL * 0.004, uSky * 1.02, smoothstep(0.0, 12.0, uWave - length((vW.xy - vec2(24.4, 2.0)))));
  // The day comes through them edge on, as each turns.
  float front = uWave - length((vW.xy - vec2(24.4, 2.0)) * vec2(1.0, 1.15)) - 4.5;
  back += vec3(9.0, 8.2, 7.2) * exp(-front * front / 9.0);
  vec3 col = back;
  vec3 A0, B0, C0;
  float an0, an1, an2, p0, p1, p2, d0, d1, d2, r0, r1, r2;
  A0 = meet(q, 0.0, slope, px, an0, p0, d0, r0);
  B0 = meet(q, 1.0, slope, px, an1, p1, d1, r1);
  C0 = meet(q, -1.0, slope, px, an2, p2, d2, r2);
  vec2 cell = floor(q);
  // By day the letters are ink: no pale lines between their plates, and little of the air over them.
  float ink = p0 < 0.5 && d0 > 0.5 ? letter(tPrint, q, px) * smoothstep(0.5, 1.0, d0) : 0.0;
  col = mix(col, uInk * 0.55, ink);
  vec3 c0 = shade(an0, p0, d0, r0, rd, cell);
  vec3 c1 = B0.x > 0.0 ? shade(an1, p1, d1, r1, rd, cell + vec2(0.0, 1.0)) : vec3(0.0);
  vec3 c2 = C0.x > 0.0 ? shade(an2, p2, d2, r2, rd, cell - vec2(0.0, 1.0)) : vec3(0.0);
  // The furthest back first.
  col = mix(col, c1, B0.y < A0.y ? B0.x : 0.0);
  col = mix(col, c2, C0.y < A0.y ? C0.x : 0.0);
  col = mix(col, c0, A0.x);
  col = mix(col, c1, B0.y >= A0.y ? B0.x : 0.0);
  col = mix(col, c2, C0.y >= A0.y ? C0.x : 0.0);
  // It goes up out of sight.
  col = mix(col, uAirHi, smoothstep(17.0, 34.0, vW.y));
  vec4 air = airTo(cameraPosition, vW);
  air.a *= 1.0 - 0.72 * ink;
  gl_FragColor = vec4(mix(col, air.rgb, air.a), 1.0);
}`,
    });
    const card = new THREE.Mesh(new THREE.PlaneGeometry(W + 2 * PAST * PITCH, H), mat);
    card.position.set(X0 + W / 2, Y0 + H / 2, WALL_Z);
    card.renderOrder = 4;
    this.group.add(card);

    this.big = document.createElement("canvas");
    this.big.width = COLS * OVER;
    this.big.height = ROWS * OVER;
    const ctx = this.big.getContext("2d", { willReadFrequently: true })!;
    const pxx = (x: number) => ((x - X0) / PITCH) * OVER;
    const pyy = (y: number) => (ROWS - (y - Y0) / PITCH) * OVER;
    const k = OVER / PITCH;
    this.pen = {
      ctx,
      text: (s, x, y, h, weight = 600) => {
        // Inter's capitals are 0.727 of its size.
        const size = (h * k) / 0.727;
        text(ctx, s, pxx(x), pyy(y) + (h * k) / 2, { size, weight, color: "#fff", align: "center", track: -size * 0.03 });
      },
      disc: (x, y, r, on = true) => {
        ctx.beginPath();
        ctx.arc(pxx(x), pyy(y), r * k, 0, Math.PI * 2);
        ctx.fillStyle = on ? "#fff" : "#000";
        ctx.fill();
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
    // The last picture stays on its plates while they turn back.
    this.prints.reverse();
    this.printData.reverse();
    const W = COLS * OVER;
    const H = ROWS * OVER;
    const src = ctx.getImageData(0, 0, W, H).data;
    const out = this.printData[0];
    const sum = new Uint16Array(N);
    for (let y = 0; y < H; y++) {
      const to = (H - 1 - y) * W;
      const row = Math.floor((H - 1 - y) / OVER) * COLS;
      for (let x = 0, i = y * W * 4; x < W; x++, i += 4) {
        const v = src[i];
        out[to + x] = v;
        if (v) sum[row + ((x / OVER) | 0)] += v;
      }
    }
    let n = 0;
    for (let i = 0; i < N; i++) {
      const v = Math.ceil(sum[i] / (OVER * OVER));
      if (v > 3 !== this.data[i] > 3) n++;
      this.data[i] = v;
    }
    this.prints[0].needsUpdate = true;
    this.u.tPrint.value = this.prints[0];
    this.u.tWas.value = this.prints[1];
    this.u.uWas.value = 1;
    this.pic.needsUpdate = true;
    this.s.uFresh.value = 1;
    this.s.uFrom.value.set(from, spread);
    this.changed = n / N;
    this.since = 0;
  }

  /** The turn's wave: how far it has got from the owner over the wall (0 none … 1 all of it). */
  wave(k: number) {
    this.u.uWave.value = k >= 1 ? 1000 : k <= 0 ? -100 : k * 92;
  }

  /** The pointer passes over the wall: the plates under it stir. */
  stir(x: number, y: number, v: number) {
    this.s.uStir.value.set(x, y, 2.6, v * 2.4);
  }

  /** Something has happened at (x, y): send it out over the wall. */
  ripple(r: Ripple) {
    const i = this.rip;
    this.rip = (i + 1) % RIPS;
    const speed = r.speed ?? 20;
    const reach = r.reach ?? 20;
    this.rips[i] = { x: r.x, y: r.y, width: r.width ?? 1.6, fade: Number.isFinite(reach) ? reach : 1e6, age: -(r.delay ?? 0), speed, max: Number.isFinite(reach) ? reach * 3.4 : 220 };
    this.amps[i] = r.amp;
  }
  /** Stop them all (a jump along the film). */
  calm() {
    this.rips.forEach((r) => (r.age = 1e9));
  }

  update(dt: number, time: number, snap: boolean, breath: number) {
    this.s.uTime.value = time;
    this.s.uBreath.value = breath;
    const step = Math.min(dt, 1 / 30);
    this.owed = Math.min(0.05, this.owed + step);
    this.snap ||= snap;
    let running = 0;
    let n = 0;
    for (let i = 0; i < RIPS; i++) {
      const r = this.rips[i];
      r.age += step;
      const far = r.age * r.speed;
      if (r.age <= 0 || far >= r.max) continue;
      // It comes up as it starts and dies away at the end of its reach.
      this.s.uRipA.value[n].set(r.x, r.y, far, this.amps[i] * Math.min(1, r.age * 9) * Math.min(1, (r.max - far) / 4));
      this.s.uRipB.value[n++].set(r.width, r.fade);
      running += 0.05 * this.amps[i];
    }
    this.s.uRipN.value = n;
    this.since += step;
    this.u.uWas.value = snap ? 0 : 1 - Math.min(1, Math.max(0, (this.since - 0.7) / 0.5));
    this.activity = Math.min(0.2, running) + this.changed * 2.4 * Math.exp(-this.since * 2.6);
  }

  /** Move the plates on (once a frame, before the picture is drawn). */
  step(gl: THREE.WebGLRenderer) {
    this.s.uDt.value = this.owed;
    this.s.uSnap.value = this.snap ? 1 : 0;
    this.s.tPrev.value = this.a.texture;
    const was = gl.getRenderTarget();
    const auto = gl.shadowMap.autoUpdate;
    gl.shadowMap.autoUpdate = false;
    gl.setRenderTarget(this.b);
    gl.render(this.simScene, this.simCam);
    gl.setRenderTarget(was);
    gl.shadowMap.autoUpdate = auto;
    [this.a, this.b] = [this.b, this.a];
    this.u.tState.value = this.a.texture;
    this.owed = 0;
    this.snap = false;
    this.s.uFresh.value = 0;
    this.s.uStir.value.w = 0;
  }
}
