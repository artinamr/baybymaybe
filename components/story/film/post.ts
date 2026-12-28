import * as THREE from "three";
import { LIGHT, POOL_FN } from "./atmos";
import type { GpuTimer } from "@/components/stage/gpuTimer";

/**
 * THE FILM'S LOOK. In order:
 *
 *  1. The scene, in linear HDR, multisampled, at the size this machine can
 *     hold (`setScale`: 1 is the screen's own pixels).
 *  2. Its depth once more at half that size, for the shade where things meet
 *     and for the light standing in the air.
 *  3. Bloom: only what is brighter than the paper (a mip chain: 13-tap
 *     downsamples, tent upsamples; the Call of Duty / Jimenez method).
 *  4. The composite: exposure, the filmic curve, the chapter's grade.
 *  5. Up to the screen's own pixels along the picture's edges, then a touch
 *     of sharpening and the grain (AMD's FSR 1, MIT licence: EASU and RCAS).
 *
 * THE CANVAS IS NEVER RESIZED BUT WITH THE WINDOW. A canvas that is given a
 * new size is empty until it is drawn again, and the browser shows that: a
 * black frame. How sharp the picture is drawn is the scene target's size, not
 * the canvas's. And nothing is out of focus: every word in the hall is there
 * to be read.
 */

export type Grade = {
  exposure: number;
  bloom: number;
  /** The bloom's threshold in linear light. */
  threshold: number;
  sat: number;
  /** 0..1 a gentle S-curve on the display values (mid-tones apart, ends kept). */
  contrast: number;
  /** Split toning: the shadows' and the highlights' tint, and how far. */
  shadow: THREE.Vector3;
  high: THREE.Vector3;
  split: number;
  vignette: number;
  grain: number;
  /** 0..1 the end: light filling the frame from its bright parts outward, and its colour; then the paper the film ends on. */
  fill: number;
  fillColor: THREE.Vector3;
  paper: number;
  /** Light standing in the air: how much, how far off it begins (m), and the lamps' and the sun's colours in it. */
  shafts: number;
  near: number;
  lampAir: THREE.Vector3;
  sunAir: THREE.Vector3;
};

export function makeGrade(): Grade {
  return {
    exposure: 1,
    bloom: 0.9,
    threshold: 0.9,
    sat: 1,
    contrast: 0,
    shadow: new THREE.Vector3(),
    high: new THREE.Vector3(),
    split: 0,
    vignette: 0.35,
    grain: 0.03,
    fill: 0,
    fillColor: new THREE.Vector3(1, 1, 1),
    paper: 0,
    shafts: 1,
    near: 5,
    lampAir: new THREE.Vector3(),
    sunAir: new THREE.Vector3(),
  };
}

const VERT = /* glsl */ `
out vec2 vUv;
void main() {
  vUv = position.xy * 0.5 + 0.5;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

// 13 taps (Jimenez 2014, "Next generation post processing in Call of Duty"),
// the first pass with a soft threshold and the Karis average (no fireflies).
const DOWN = /* glsl */ `
precision highp float;
uniform sampler2D tSrc;
uniform vec2 uTexel;
uniform float uPrefilter;
uniform float uThreshold;
in vec2 vUv;
// Any NaN or infinity a shader lets slip (a stray pixel) becomes black, and
// nothing is brighter than 64: one bad pixel can never bloom across the frame.
// (Bit test, not isnan(): D3D's compiler may optimise isnan away.)
vec3 fin(vec3 c) {
  bvec3 bad = equal(floatBitsToUint(c) & uvec3(0x7f800000u), uvec3(0x7f800000u));
  return clamp(mix(c, vec3(0.0), bad), 0.0, 64.0);
}
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
vec3 tap(vec2 uv) { return fin(texture(tSrc, uv).rgb); }
vec3 pre(vec3 c) {
  // soft knee: everything above the threshold, eased in over a knee
  float l = luma(c);
  float knee = uThreshold * 0.6;
  float soft = clamp(l - uThreshold + knee, 0.0, 2.0 * knee);
  soft = soft * soft / (4.0 * knee + 1e-4);
  float w = max(soft, l - uThreshold) / max(l, 1e-4);
  return c * w;
}
vec3 karis(vec3 a, vec3 b, vec3 c, vec3 d) {
  float wa = 1.0 / (1.0 + luma(a));
  float wb = 1.0 / (1.0 + luma(b));
  float wc = 1.0 / (1.0 + luma(c));
  float wd = 1.0 / (1.0 + luma(d));
  return (a * wa + b * wb + c * wc + d * wd) / (wa + wb + wc + wd);
}
void main() {
  vec2 t = uTexel;
  vec3 a = tap(vUv + t * vec2(-2.0, 2.0));
  vec3 b = tap(vUv + t * vec2(0.0, 2.0));
  vec3 c = tap(vUv + t * vec2(2.0, 2.0));
  vec3 d = tap(vUv + t * vec2(-2.0, 0.0));
  vec3 e = tap(vUv);
  vec3 f = tap(vUv + t * vec2(2.0, 0.0));
  vec3 g = tap(vUv + t * vec2(-2.0, -2.0));
  vec3 h = tap(vUv + t * vec2(0.0, -2.0));
  vec3 i = tap(vUv + t * vec2(2.0, -2.0));
  vec3 j = tap(vUv + t * vec2(-1.0, 1.0));
  vec3 k = tap(vUv + t * vec2(1.0, 1.0));
  vec3 l = tap(vUv + t * vec2(-1.0, -1.0));
  vec3 m = tap(vUv + t * vec2(1.0, -1.0));
  vec3 o;
  if (uPrefilter > 0.5) {
    o = karis(j, k, l, m) * 0.5 + karis(a, b, d, e) * 0.125 + karis(b, c, e, f) * 0.125 + karis(d, e, g, h) * 0.125 + karis(e, f, h, i) * 0.125;
    o = pre(min(o, vec3(64.0)));
  } else {
    o = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
  }
  gl_FragColor = vec4(o, 1.0);
}`;

const UP = /* glsl */ `
precision highp float;
uniform sampler2D tSrc;
uniform vec2 uTexel;
uniform float uWeight;
in vec2 vUv;
void main() {
  vec2 t = uTexel;
  vec3 s = texture(tSrc, vUv).rgb * 4.0;
  s += (texture(tSrc, vUv + vec2(-t.x, 0.0)).rgb + texture(tSrc, vUv + vec2(t.x, 0.0)).rgb + texture(tSrc, vUv + vec2(0.0, -t.y)).rgb + texture(tSrc, vUv + vec2(0.0, t.y)).rgb) * 2.0;
  s += texture(tSrc, vUv + vec2(-t.x, -t.y)).rgb + texture(tSrc, vUv + vec2(t.x, -t.y)).rgb + texture(tSrc, vUv + vec2(-t.x, t.y)).rgb + texture(tSrc, vUv + vec2(t.x, t.y)).rgb;
  gl_FragColor = vec4(s * (uWeight / 16.0), 1.0);
}`;

/**
 * Four by four: sixteen neighbours each ask a different sixteenth of the
 * question (which way round, how far along), and a blur of exactly four by
 * four puts the answers together. Nothing is left of the pattern: no grain,
 * no crawl.
 */
const FOUR = /* glsl */ `
float four(vec2 p) {
  const float M[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
  ivec2 i = ivec2(p) & 3;
  return (M[i.y * 4 + i.x] + 0.5) / 16.0;
}`;
/** That blur, one way at a time; what stands nearer or further does not count. (.a: how far off it is.) */
const FOUR4 = /* glsl */ `
precision highp float;
uniform sampler2D tSrc;
uniform ivec2 uDir;
void main() {
  ivec2 at = ivec2(gl_FragCoord.xy);
  ivec2 top = textureSize(tSrc, 0) - 1;
  float z = texelFetch(tSrc, at, 0).a;
  vec4 s = vec4(0.0);
  float w = 0.0;
  for (int i = -2; i <= 1; i++) {
    vec4 t = texelFetch(tSrc, clamp(at + uDir * i, ivec2(0), top), 0);
    float k = max(0.0, 1.0 - abs(t.a - z) / (0.003 + z * 0.06)) + 1e-3;
    s += t * k;
    w += k;
  }
  s /= w;
  s.a = z;
  gl_FragColor = s;
}`;

/**
 * LIGHT IN THE AIR: each pixel's line of sight is walked in a few steps; at
 * each the air asks the same questions a surface does (is it under a lamp, is
 * there a window above it, is something in the way), so beams stand under the
 * lamps, and the wheel's spokes and the tiles cut them.
 */
const SHAFT_STEPS = 16;
const SHAFTS = /* glsl */ `
precision highp float;
precision highp sampler2DShadow;
#include <packing>
uniform sampler2D tDepth;
uniform sampler2DShadow tShadow;
uniform mat4 uShadowM;
uniform mat4 uCamW;
uniform float uNear;
uniform float uFar;
uniform vec4 uProj;
uniform float uTime;
uniform vec3 uLamp;
uniform vec3 uSun;
uniform vec2 uClear;
in vec2 vUv;
${POOL_FN}
${FOUR}
float smoke(vec3 p) {
  p += vec3(uTime * 0.12, -uTime * 0.05, uTime * 0.04);
  return 0.5 + 0.5 * sin(p.x * 0.7 + 1.7 * sin(p.y * 0.55 + p.z * 0.4)) * sin(p.y * 0.9 + 1.3 * sin(p.z * 0.5 + p.x * 0.33));
}
void main() {
  float z = -perspectiveDepthToViewZ(unpackRGBAToDepth(texture(tDepth, vUv)), uNear, uFar);
  vec3 dir = vec3((vUv * 2.0 - 1.0 + uProj.zw) / uProj.xy, -1.0);
  vec3 eye = uCamW[3].xyz;
  vec3 way = mat3(uCamW) * dir;
  float len = length(way);
  // Past the line the beams stop: everything they could light is nearer than this.
  float far_ = min(z, 58.0 / len);
  float j = four(gl_FragCoord.xy);
  float dt = far_ / float(${SHAFT_STEPS});
  vec3 sum = vec3(0.0);
  for (int i = 0; i < ${SHAFT_STEPS}; i++) {
    float t = (float(i) + j) * dt;
    vec3 w = eye + way * t;
    if (w.y > 30.0) break;
    float d = dayAt(w);
    float l = d < 1.0 ? lampsAt(w) : 0.0;
    float s = d > 0.0 ? max(0.0, windowAt(w) - 0.34) : 0.0;
    if (l + s < 0.002) continue;
    vec4 sp = uShadowM * vec4(w, 1.0);
    vec3 sc = sp.xyz / sp.w;
    float lit = 1.0;
    if (sc.x > 0.0 && sc.x < 1.0 && sc.y > 0.0 && sc.y < 1.0 && sc.z < 1.0) lit = textureLod(tShadow, vec3(sc.xy, sc.z - 0.001), 0.0);
    // Close to the lens the air is clear: the beams belong to the hall, not to the subject.
    // (By day the air is clean: smoke in it would only look like dirt on the wall.)
    float m = mix(0.72 + 0.56 * smoke(w), 1.0, d) * smoothstep(uClear.x, uClear.y, t * len);
    sum += (uLamp * l * (1.0 - d) + uSun * s * d) * lit * m;
  }
  gl_FragColor = vec4(min(sum * dt * len, vec3(8.0)), clamp(z / 70.0, 0.0, 1.0));
}`;
const COMPOSITE = /* glsl */ `
precision highp float;
#include <packing>
uniform sampler2D tScene;
uniform sampler2D tBloom;
uniform vec2 uRes;
uniform float uExposure;
uniform float uBloom;
uniform float uSat;
uniform float uContrast;
uniform vec3 uShadow;
uniform vec3 uHigh;
uniform float uSplit;
uniform float uVignette;
uniform float uFill;
uniform vec3 uFillColor;
uniform float uPaper;
uniform float uFXAA;
uniform sampler2D tDepth;
uniform float uNear;
uniform float uFar;
uniform sampler2D tShafts;
uniform float uShafts;
in vec2 vUv;

// Khronos PBR Neutral: linear through the mid-tones (screens and paper keep
// their true colour and white), a soft shoulder above.
vec3 neutral(vec3 color) {
  const float startCompression = 0.8 - 0.04;
  const float desaturation = 0.15;
  float x = min(color.r, min(color.g, color.b));
  float offset = x < 0.08 ? x - 6.25 * x * x : 0.04;
  color -= offset;
  float peak = max(color.r, max(color.g, color.b));
  if (peak < startCompression) return color;
  const float d = 1.0 - startCompression;
  float newPeak = 1.0 - d * d / (peak + d - startCompression);
  color *= newPeak / peak;
  float g = 1.0 - 1.0 / (desaturation * (peak - newPeak) + 1.0);
  return mix(color, newPeak * vec3(1.0), g);
}
// Any NaN or infinity a shader lets slip (a stray pixel) becomes black, and
// nothing is brighter than 64: one bad pixel can never bloom across the frame.
// (Bit test, not isnan(): D3D's compiler may optimise isnan away.)
vec3 fin(vec3 c) {
  bvec3 bad = equal(floatBitsToUint(c) & uvec3(0x7f800000u), uvec3(0x7f800000u));
  return clamp(mix(c, vec3(0.0), bad), 0.0, 64.0);
}
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
// Used only when this GPU cannot multisample the half-float scene target.
// It follows the local edge direction; flat regions remain untouched.
vec3 sceneSample(vec2 uv) {
  vec3 centre = fin(texture(tScene, uv).rgb);
  if (uFXAA < 0.5) return centre;
  vec2 px = 1.0 / max(uRes, vec2(1.0));
  vec3 nw = fin(texture(tScene, uv + px * vec2(-1.0, 1.0)).rgb);
  vec3 ne = fin(texture(tScene, uv + px * vec2(1.0, 1.0)).rgb);
  vec3 sw = fin(texture(tScene, uv + px * vec2(-1.0, -1.0)).rgb);
  vec3 se = fin(texture(tScene, uv + px * vec2(1.0, -1.0)).rgb);
  float m = luma(centre), a = luma(nw), b = luma(ne), c = luma(sw), d = luma(se);
  float lo = min(m, min(min(a, b), min(c, d)));
  float hi = max(m, max(max(a, b), max(c, d)));
  if (hi - lo < max(0.035, hi * 0.125)) return centre;
  vec2 dir = vec2(-((a + b) - (c + d)), (a + c) - (b + d));
  float reduce = max((a + b + c + d) * 0.03125, 0.0078125);
  dir = clamp(dir / (min(abs(dir.x), abs(dir.y)) + reduce), vec2(-8.0), vec2(8.0)) * px;
  vec3 along = 0.5 * (fin(texture(tScene, uv - dir / 6.0).rgb) + fin(texture(tScene, uv + dir / 6.0).rgb));
  vec3 wider = along * 0.5 + 0.25 * (fin(texture(tScene, uv - dir * 0.5).rgb) + fin(texture(tScene, uv + dir * 0.5).rgb));
  float wl = luma(wider);
  return wl < lo || wl > hi ? along : wider;
}
vec3 toSRGB(vec3 c) {
  c = clamp(c, 0.0, 1.0);
  return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}
float hash(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

/** A smaller picture brought up: of its four nearest pixels, those that stand as far off as this one does. */
vec4 upTo(sampler2D t, float z) {
  vec2 size = vec2(textureSize(t, 0));
  // (The four-by-four's middle lies half a pixel down and left of the pixel it is kept in.)
  vec2 q = vUv * size;
  ivec2 at = ivec2(floor(q));
  vec2 f = fract(q);
  ivec2 top = ivec2(size) - 1;
  vec4 s = vec4(0.0);
  float w = 0.0;
  for (int i = 0; i < 4; i++) {
    ivec2 o = ivec2(i & 1, i >> 1);
    vec4 c = texelFetch(t, clamp(at + o, ivec2(0), top), 0);
    float b = (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y);
    float k = (b + 1e-3) / (0.004 + z * 0.02 + abs(c.a - z));
    s += c * k;
    w += k;
  }
  return s / w;
}

void main() {
  vec2 uv = vUv;
  vec3 hdr = sceneSample(uv);
  if (uShafts > 0.0) {
    float z = clamp(-perspectiveDepthToViewZ(unpackRGBAToDepth(texture(tDepth, uv)), uNear, uFar) / 70.0, 0.0, 1.0);
    hdr += upTo(tShafts, z).rgb * uShafts;
  }
  vec3 bloom = fin(texture(tBloom, uv).rgb);
  bloom /= 1.0 + luma(bloom) * 0.12;
  vec3 lit = (hdr + bloom * uBloom) * uExposure;
  vec3 col = clamp(neutral(lit), 0.0, 1.0);
  // Keep amber, indigo and gold in bright lights instead of letting every
  // chapter's brightest detail converge to the same flat white.
  float peak = max(max(lit.r, lit.g), lit.b);
  float low = min(min(lit.r, lit.g), lit.b);
  float colourLight = smoothstep(1.5, 6.0, peak) * smoothstep(0.12, 0.6, (peak - low) / max(peak, 0.001));
  col = mix(col, col * mix(vec3(1.0), lit / max(peak, 0.001), 0.28), colourLight);

  // The grade: saturation, split toning.
  float l = luma(col);
  col = mix(vec3(l), col, uSat);
  float hi = smoothstep(0.25, 0.85, l);
  col += uSplit * (uShadow * (1.0 - hi) * smoothstep(0.0, 0.12, l) * (1.0 - l) + uHigh * hi * l) * 0.35;

  vec3 o = toSRGB(col);
  o = mix(o, o * o * (3.0 - 2.0 * o), uContrast);
  // A slow vignette, deeper in the corners.
  vec2 c = uv - 0.5;
  o *= mix(1.0, 1.0 - smoothstep(0.18, 0.85, dot(c, c) * 2.2), uVignette);
  // The end's light comes out of the brights first (the machine, the windows),
  // then takes the rest: a bloom-out, not a veil.
  o = mix(o, uFillColor, clamp(uFill * (0.35 + 1.8 * luma(o)), 0.0, 1.0));
  o = mix(o, vec3(0.9647, 0.9608, 0.9490), clamp(uPaper, 0.0, 1.0));
  // (Kept in eight bits: a little dither, or the hall's long dark slopes would show their steps.)
  o += (hash(gl_FragCoord.xy) + hash(gl_FragCoord.xy + 71.3) - 1.0) / 255.0;
  gl_FragColor = vec4(o, 1.0);
}`;

/**
 * UP TO THE SCREEN'S OWN PIXELS. After AMD FidelityFX Super Resolution 1.0
 * (Copyright (c) 2021 Advanced Micro Devices, Inc., MIT licence). Twelve
 * pixels of the smaller picture say which way the edge runs here and how
 * sharp it is, and a narrow filter is laid along it.
 */
const EASU = /* glsl */ `
precision highp float;
uniform sampler2D tSrc;
uniform vec2 uIn;
uniform vec2 uOut;
vec3 at(ivec2 p) { return texelFetch(tSrc, clamp(p, ivec2(0), ivec2(uIn) - 1), 0).rgb; }
float lum(vec3 c) { return c.b * 0.5 + c.r * 0.5 + c.g; }
void side(inout vec2 dir, inout float len, float w, float lA, float lB, float lC, float lD, float lE) {
  float dx = lD - lB;
  dir.x += dx * w;
  float x = clamp(abs(dx) / max(max(abs(lD - lC), abs(lC - lB)), 1e-5), 0.0, 1.0);
  len += x * x * w;
  float dy = lE - lA;
  dir.y += dy * w;
  float y = clamp(abs(dy) / max(max(abs(lE - lC), abs(lC - lA)), 1e-5), 0.0, 1.0);
  len += y * y * w;
}
void tap(inout vec3 c, inout float w, vec2 off, vec2 dir, vec2 len, float lob, float clp, vec3 s) {
  vec2 v = vec2(dot(off, dir), dot(off, vec2(-dir.y, dir.x))) * len;
  float d2 = min(dot(v, v), clp);
  float b = 0.4 * d2 - 1.0;
  float a = lob * d2 - 1.0;
  b *= b;
  a *= a;
  float k = (1.5625 * b - 0.5625) * a;
  c += s * k;
  w += k;
}
void main() {
  vec2 pp = gl_FragCoord.xy * uIn / uOut - 0.5;
  vec2 fp = floor(pp);
  pp -= fp;
  ivec2 F = ivec2(fp);
  //    b c
  //  e f g h
  //  i j k l
  //    n o
  vec3 b = at(F + ivec2(0, -1)), c = at(F + ivec2(1, -1));
  vec3 e = at(F + ivec2(-1, 0)), f = at(F), g = at(F + ivec2(1, 0)), h = at(F + ivec2(2, 0));
  vec3 i = at(F + ivec2(-1, 1)), j = at(F + ivec2(0, 1)), k = at(F + ivec2(1, 1)), l = at(F + ivec2(2, 1));
  vec3 n = at(F + ivec2(0, 2)), o = at(F + ivec2(1, 2));
  float bL = lum(b), cL = lum(c), eL = lum(e), fL = lum(f), gL = lum(g), hL = lum(h), iL = lum(i), jL = lum(j), kL = lum(k), lL = lum(l), nL = lum(n), oL = lum(o);
  vec2 dir = vec2(0.0);
  float len = 0.0;
  side(dir, len, (1.0 - pp.x) * (1.0 - pp.y), bL, eL, fL, gL, jL);
  side(dir, len, pp.x * (1.0 - pp.y), cL, fL, gL, hL, kL);
  side(dir, len, (1.0 - pp.x) * pp.y, fL, iL, jL, kL, nL);
  side(dir, len, pp.x * pp.y, gL, jL, kL, lL, oL);
  float d2 = dot(dir, dir);
  dir = d2 < 1.0 / 32768.0 ? vec2(1.0, 0.0) : dir / sqrt(d2);
  len = len * 0.5;
  len *= len;
  float stretch = 1.0 / max(abs(dir.x), abs(dir.y));
  vec2 len2 = vec2(1.0 + (stretch - 1.0) * len, 1.0 - 0.5 * len);
  float lob = 0.5 - 0.29 * len;
  float clp = 1.0 / lob;
  vec3 s = vec3(0.0);
  float w = 0.0;
  tap(s, w, vec2(0.0, -1.0) - pp, dir, len2, lob, clp, b);
  tap(s, w, vec2(1.0, -1.0) - pp, dir, len2, lob, clp, c);
  tap(s, w, vec2(-1.0, 1.0) - pp, dir, len2, lob, clp, i);
  tap(s, w, vec2(0.0, 1.0) - pp, dir, len2, lob, clp, j);
  tap(s, w, vec2(0.0, 0.0) - pp, dir, len2, lob, clp, f);
  tap(s, w, vec2(-1.0, 0.0) - pp, dir, len2, lob, clp, e);
  tap(s, w, vec2(1.0, 1.0) - pp, dir, len2, lob, clp, k);
  tap(s, w, vec2(2.0, 1.0) - pp, dir, len2, lob, clp, l);
  tap(s, w, vec2(2.0, 0.0) - pp, dir, len2, lob, clp, h);
  tap(s, w, vec2(1.0, 0.0) - pp, dir, len2, lob, clp, g);
  tap(s, w, vec2(1.0, 2.0) - pp, dir, len2, lob, clp, o);
  tap(s, w, vec2(0.0, 2.0) - pp, dir, len2, lob, clp, n);
  gl_FragColor = vec4(clamp(s / w, min(min(f, g), min(j, k)), max(max(f, g), max(j, k))), 1.0);
}`;

/** SHARP, and last of all the grain (RCAS, from the same: as sharp as it can go without a halo, less where there is only noise). */
const RCAS = /* glsl */ `
precision highp float;
uniform sampler2D tSrc;
uniform float uSharp;
uniform float uGrain;
uniform float uPaper;
uniform float uTime;
vec3 at(ivec2 p) { return texelFetch(tSrc, clamp(p, ivec2(0), textureSize(tSrc, 0) - 1), 0).rgb; }
float hash(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

void main() {
  ivec2 p = ivec2(gl_FragCoord.xy);
  vec3 b = at(p + ivec2(0, -1)), d = at(p + ivec2(-1, 0)), e = at(p), f = at(p + ivec2(1, 0)), h = at(p + ivec2(0, 1));
  vec3 mn = min(min(b, d), min(f, h)), mx = max(max(b, d), max(f, h));
  vec3 hitMin = min(mn, e) / max(4.0 * mx, vec3(1e-4));
  vec3 hitMax = (1.0 - max(mx, e)) / min(4.0 * mn - 4.0, vec3(-1e-4));
  vec3 lobes = max(-hitMin, hitMax);
  float lobe = max(-0.1875, min(max(lobes.r, max(lobes.g, lobes.b)), 0.0)) * uSharp;
  vec3 o = (lobe * (b + d + f + h) + e) / (4.0 * lobe + 1.0);
  // Grain, strongest in the mid-tones; a little dither under it.
  float g = hash(vec2(p) + fract(floor(uTime * 24.0) * 0.731) * 913.0) - 0.5;
  float l = dot(o, vec3(0.2126, 0.7152, 0.0722));
  o += g * uGrain * (0.45 + 1.4 * l * (1.0 - l)) * (1.0 - uPaper * 0.85);
  o += (hash(vec2(p) * 1.37 + 17.0) - 0.5) / 255.0;
  gl_FragColor = vec4(o, 1.0);
}`;

function fullscreenTriangle(): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  return g;
}

function pass(frag: string, uniforms: Record<string, THREE.IUniform>, blending: THREE.Blending = THREE.NoBlending) {
  return new THREE.ShaderMaterial({
    vertexShader: VERT,
    fragmentShader: frag,
    uniforms,
    depthTest: false,
    depthWrite: false,
    blending,
    toneMapped: false,
  });
}

export class Post {
  readonly scene: THREE.WebGLRenderTarget;
  private mips: THREE.WebGLRenderTarget[] = [];
  private quad: THREE.Mesh;
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private depthRT: THREE.WebGLRenderTarget;
  private shaftA: THREE.WebGLRenderTarget;
  private shaftB: THREE.WebGLRenderTarget;
  /** The finished picture at its own size, and at the screen's. */
  private small: THREE.WebGLRenderTarget;
  private full: THREE.WebGLRenderTarget;
  private depthMat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  private depthCam = new THREE.PerspectiveCamera();
  private down: THREE.ShaderMaterial;
  private up: THREE.ShaderMaterial;
  private shaftMat: THREE.ShaderMaterial;
  private shaftBlur: THREE.ShaderMaterial;
  private comp: THREE.ShaderMaterial;
  private easu: THREE.ShaderMaterial;
  private rcas: THREE.ShaderMaterial;
  /** The light whose shadows cut the beams. */
  sun: THREE.DirectionalLight | null = null;
  /** Things that need their own way of drawing depth. */
  also: THREE.Scene | null = null;
  /** The screen's pixels; how much of them the scene is drawn at; what that comes to. */
  private W = 1;
  private H = 1;
  private k = 1;
  private w = 0;
  private h = 0;
  private aaReady = false;
  /** Look-dev (`?perf=1`): the GPU time of each pass. */
  timer: GpuTimer | null = null;

  constructor(private samples: number, private levels: number, public depthOn = true) {
    const rt = (type: THREE.TextureDataType, filter: THREE.MagnificationTextureFilter, format: THREE.PixelFormat = THREE.RGBAFormat) =>
      new THREE.WebGLRenderTarget(1, 1, { type, format, depthBuffer: false, stencilBuffer: false, minFilter: filter, magFilter: filter, generateMipmaps: false });
    this.depthRT = rt(THREE.UnsignedByteType, THREE.NearestFilter);
    this.depthRT.depthBuffer = true;
    this.shaftA = rt(THREE.HalfFloatType, THREE.NearestFilter);
    this.shaftB = rt(THREE.HalfFloatType, THREE.NearestFilter);
    this.small = rt(THREE.UnsignedByteType, THREE.NearestFilter);
    this.full = rt(THREE.UnsignedByteType, THREE.NearestFilter);
    this.shaftMat = pass(SHAFTS, {
      ...LIGHT,
      tDepth: { value: this.depthRT.texture },
      tShadow: { value: null },
      uShadowM: { value: new THREE.Matrix4() },
      uCamW: { value: new THREE.Matrix4() },
      uNear: { value: 0.1 },
      uFar: { value: 160 },
      uProj: { value: new THREE.Vector4() },
      uTime: { value: 0 },
      uLamp: { value: new THREE.Vector3() },
      uSun: { value: new THREE.Vector3() },
      uClear: { value: new THREE.Vector2() },
    });
    this.shaftBlur = pass(FOUR4, { tSrc: { value: null }, uDir: { value: new THREE.Vector2(1, 0) } });
    this.depthCam.matrixAutoUpdate = false;
    this.depthCam.layers.set(0);
    this.depthCam.layers.enable(3);
    this.scene = new THREE.WebGLRenderTarget(1, 1, {
      type: THREE.HalfFloatType,
      format: THREE.RGBAFormat,
      colorSpace: THREE.LinearSRGBColorSpace,
      samples,
      depthBuffer: true,
      stencilBuffer: false,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      generateMipmaps: false,
    });
    // Only the colour is read after the scene. Resolving a multisampled depth
    // buffer has no fast path on D3D (ANGLE draws it with a shader): it cost
    // a fifth of the scene pass on an integrated GPU, for nothing.
    this.scene.resolveDepthBuffer = false;
    for (let i = 0; i < levels; i++) this.mips.push(rt(THREE.HalfFloatType, THREE.LinearFilter));
    this.down = pass(DOWN, {
      tSrc: { value: null },
      uTexel: { value: new THREE.Vector2() },
      uPrefilter: { value: 0 },
      uThreshold: { value: 0.9 },
    });
    this.up = pass(UP, { tSrc: { value: null }, uTexel: { value: new THREE.Vector2() }, uWeight: { value: 1 } }, THREE.AdditiveBlending);
    // Additive: ONE, ONE (the material's premultiplied flag stays off).
    this.up.blending = THREE.CustomBlending;
    this.up.blendEquation = THREE.AddEquation;
    this.up.blendSrc = THREE.OneFactor;
    this.up.blendDst = THREE.OneFactor;
    this.comp = pass(COMPOSITE, {
      tScene: { value: this.scene.texture },
      tBloom: { value: this.mips[0].texture },
      uRes: { value: new THREE.Vector2() },
      uExposure: { value: 1 },
      uBloom: { value: 1 },
      uSat: { value: 1 },
      uContrast: { value: 0 },
      uShadow: { value: new THREE.Vector3() },
      uHigh: { value: new THREE.Vector3() },
      uSplit: { value: 0 },
      uVignette: { value: 0.3 },
      uFill: { value: 0 },
      uFillColor: { value: new THREE.Vector3(1, 1, 1) },
      uPaper: { value: 0 },
      uFXAA: { value: 0 },
      tDepth: { value: this.depthRT.texture },
      uNear: { value: 0.1 },
      uFar: { value: 160 },
      tShafts: { value: this.shaftA.texture },
      uShafts: { value: 0 },
    });
    this.easu = pass(EASU, { tSrc: { value: this.small.texture }, uIn: { value: new THREE.Vector2() }, uOut: { value: new THREE.Vector2() } });
    this.rcas = pass(RCAS, { tSrc: { value: null }, uSharp: { value: 0.7 }, uGrain: { value: 0.03 }, uPaper: { value: 0 }, uTime: { value: 0 } });
    this.quad = new THREE.Mesh(fullscreenTriangle(), this.comp);
    this.quad.frustumCulled = false;
  }

  /** The canvas's own pixels. */
  setSize(W: number, H: number) {
    this.W = Math.max(1, Math.round(W));
    this.H = Math.max(1, Math.round(H));
    this.fit();
  }
  /** How much of them the scene is drawn at, each way (1: all of them). The canvas is not touched. */
  setScale(k: number) {
    this.k = k;
    this.fit();
  }
  get scale() {
    return this.k;
  }
  private fit() {
    const w = Math.max(8, Math.round(this.W * this.k));
    const h = Math.max(8, Math.round(this.H * this.k));
    this.full.setSize(this.k < 1 ? this.W : 1, this.k < 1 ? this.H : 1);
    (this.easu.uniforms.uOut.value as THREE.Vector2).set(this.W, this.H);
    if (w === this.w && h === this.h) return;
    this.w = w;
    this.h = h;
    this.scene.setSize(w, h);
    this.small.setSize(w, h);
    let mw = w;
    let mh = h;
    for (const m of this.mips) {
      mw = Math.max(1, Math.round(mw / 2));
      mh = Math.max(1, Math.round(mh / 2));
      m.setSize(mw, mh);
    }
    (this.comp.uniforms.uRes.value as THREE.Vector2).set(w, h);
    (this.easu.uniforms.uIn.value as THREE.Vector2).set(w, h);
    const hw = Math.max(1, Math.round(w / 2));
    const hh = Math.max(1, Math.round(h / 2));
    this.depthRT.setSize(hw, hh);
    const qw = Math.max(1, Math.round(w / 4));
    const qh = Math.max(1, Math.round(h / 4));
    this.shaftA.setSize(qw, qh);
    this.shaftB.setSize(qw, qh);
  }

  private blit(r: THREE.WebGLRenderer, mat: THREE.ShaderMaterial, target: THREE.WebGLRenderTarget | null) {
    this.quad.material = mat;
    r.setRenderTarget(target);
    r.render(this.quad, this.cam);
  }
  /** One way, then the other. */
  private four(r: THREE.WebGLRenderer, mat: THREE.ShaderMaterial, a: THREE.WebGLRenderTarget, b: THREE.WebGLRenderTarget) {
    const u = mat.uniforms;
    u.tSrc.value = a.texture;
    (u.uDir.value as THREE.Vector2).set(1, 0);
    this.blit(r, mat, b);
    u.tSrc.value = b.texture;
    (u.uDir.value as THREE.Vector2).set(0, 1);
    this.blit(r, mat, a);
  }

  /** Which numbers the scene is kept in, and how many samples a pixel gets, on this card. */
  private antialias(r: THREE.WebGLRenderer) {
    const gl = r.getContext() as WebGL2RenderingContext;
    const depth = Array.from(gl.getInternalformatParameter(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, gl.SAMPLES) as Int32Array);
    const pick = (format: number) => {
      const colour = Array.from((gl.getInternalformatParameter(gl.RENDERBUFFER, format, gl.SAMPLES) as Int32Array | null) ?? []);
      const allowed = colour.filter((n) => n <= this.samples && n <= r.capabilities.maxSamples && depth.includes(n));
      return allowed.length ? Math.max(...allowed) : 0;
    };
    // The scene's HDR in 32 bits (R11G11B10F) where it can be drawn to and
    // multisampled as well as RGBA16F: half the bandwidth of a 4x target,
    // which an integrated GPU spends most of its frame on. The picture is
    // the same (measured: mean 0.2/255); the alpha was never read.
    const wide = pick(gl.RGBA16F);
    const compact = r.extensions.has("EXT_color_buffer_float") ? pick(gl.R11F_G11F_B10F) : 0;
    this.scene.dispose();
    if (compact >= wide && compact > 0) {
      this.scene.texture.format = THREE.RGBFormat;
      this.scene.texture.type = THREE.UnsignedInt101111Type;
    }
    this.scene.samples = Math.max(compact, wide);
    this.comp.uniforms.uFXAA.value = this.scene.samples > 0 ? 0 : 1;
    this.aaReady = true;
  }

  /** Draw a frame: the scene, what stands in its light, the picture, and that on the screen. */
  render(r: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.PerspectiveCamera, g: Grade, time: number) {
    if (!this.aaReady) this.antialias(r);
    const auto = r.autoClear;
    r.autoClear = true;
    const T = this.timer;
    T?.poll();
    T?.begin("scene");
    r.setRenderTarget(this.scene);
    r.render(scene, camera);
    T?.end();

    const shadow = this.sun?.shadow.map?.depthTexture;
    const beams = this.depthOn && !!shadow && g.shafts > 0.001;
    const e = camera.projectionMatrix.elements;
    const c = this.comp.uniforms;
    c.uShafts.value = beams ? g.shafts : 0;
    c.uNear.value = camera.near;
    c.uFar.value = camera.far;
    if (beams) {
      T?.begin("depth");
      const dc = this.depthCam;
      dc.near = camera.near;
      dc.far = camera.far;
      dc.projectionMatrix.copy(camera.projectionMatrix);
      dc.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
      dc.matrixWorld.copy(camera.matrixWorld);
      dc.matrixWorldInverse.copy(camera.matrixWorldInverse);
      const clear = r.getClearColor(_c);
      const alpha = r.getClearAlpha();
      r.setClearColor(0xffffff, 1);
      r.setRenderTarget(this.depthRT);
      const override = scene.overrideMaterial;
      const bg = scene.background;
      scene.background = null;
      scene.overrideMaterial = this.depthMat;
      // (The sea only by its own depth, below: it places itself.)
      dc.layers.disable(3);
      r.render(scene, dc);
      dc.layers.enable(3);
      r.autoClear = false;
      if (this.also) r.render(this.also, dc);
      scene.overrideMaterial = override;
      scene.background = bg;
      r.setClearColor(clear, alpha);
      T?.end();
    }
    r.autoClear = false;
    if (beams) {
      T?.begin("shafts");
      const u = this.shaftMat.uniforms;
      u.tShadow.value = shadow;
      (u.uShadowM.value as THREE.Matrix4).copy(this.sun!.shadow.matrix);
      (u.uCamW.value as THREE.Matrix4).copy(camera.matrixWorld);
      u.uNear.value = camera.near;
      u.uFar.value = camera.far;
      (u.uProj.value as THREE.Vector4).set(e[0], e[5], e[8], e[9]);
      u.uTime.value = time;
      (u.uLamp.value as THREE.Vector3).copy(g.lampAir);
      (u.uSun.value as THREE.Vector3).copy(g.sunAir);
      (u.uClear.value as THREE.Vector2).set(g.near * 0.55 + 1.5, g.near + 11);
      this.blit(r, this.shaftMat, this.shaftA);
      this.four(r, this.shaftBlur, this.shaftA, this.shaftB);
      T?.end();
    }

    // Bloom: down the chain…
    T?.begin("bloom");
    const d = this.down.uniforms;
    d.uThreshold.value = g.threshold;
    let src: THREE.Texture = this.scene.texture;
    let sw = this.w;
    let sh = this.h;
    for (let i = 0; i < this.levels; i++) {
      d.tSrc.value = src;
      (d.uTexel.value as THREE.Vector2).set(1 / sw, 1 / sh);
      d.uPrefilter.value = i === 0 ? 1 : 0;
      this.blit(r, this.down, this.mips[i]);
      src = this.mips[i].texture;
      sw = this.mips[i].width;
      sh = this.mips[i].height;
    }
    // …and back up, each level added onto the one above it.
    const u = this.up.uniforms;
    for (let i = this.levels - 1; i > 0; i--) {
      const m = this.mips[i];
      u.tSrc.value = m.texture;
      (u.uTexel.value as THREE.Vector2).set(1 / m.width, 1 / m.height);
      u.uWeight.value = 0.82;
      this.blit(r, this.up, this.mips[i - 1]);
    }
    T?.end();

    c.uExposure.value = g.exposure;
    c.uBloom.value = g.bloom;
    c.uSat.value = g.sat;
    c.uContrast.value = g.contrast;
    (c.uShadow.value as THREE.Vector3).copy(g.shadow);
    (c.uHigh.value as THREE.Vector3).copy(g.high);
    c.uSplit.value = g.split;
    c.uVignette.value = g.vignette;
    c.uFill.value = g.fill;
    (c.uFillColor.value as THREE.Vector3).copy(g.fillColor);
    c.uPaper.value = g.paper;
    T?.begin("picture");
    this.blit(r, this.comp, this.small);
    T?.end();
    T?.begin("screen");
    const f = this.rcas.uniforms;
    f.tSrc.value = this.small.texture;
    if (this.k < 1) {
      this.blit(r, this.easu, this.full);
      f.tSrc.value = this.full.texture;
    }
    f.uGrain.value = g.grain;
    f.uPaper.value = g.paper;
    f.uTime.value = time;
    this.blit(r, this.rcas, null);
    T?.end();
    r.autoClear = auto;
  }

  dispose() {
    for (const t of [this.scene, this.depthRT, this.shaftA, this.shaftB, this.small, this.full, ...this.mips]) t.dispose();
    for (const m of [this.depthMat, this.down, this.up, this.shaftMat, this.shaftBlur, this.comp, this.easu, this.rcas]) m.dispose();
    this.quad.geometry.dispose();
  }
}
const _c = new THREE.Color();
