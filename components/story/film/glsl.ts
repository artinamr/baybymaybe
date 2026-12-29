/**
 * The picture's shaders. Rows count from the top everywhere (a texture's first
 * row is the picture's), so nothing is ever turned over but the last step to
 * the screen.
 */

const HEAD = /* glsl */ `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
`;

/** One triangle over everything. */
export const FULL = /* glsl */ `#version 300 es
void main() {
  gl_Position = vec4(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0, 0.0, 1.0);
}`;

/** BT.709, full range: light and colour kept apart, as the film itself has them. */
const YCC = /* glsl */ `
const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);
vec3 rgb(float y, vec2 c) {
  c -= 0.50196;
  return clamp(vec3(y + 1.5748 * c.y, y - 0.187324 * c.x - 0.468124 * c.y, y + 1.8556 * c.x), 0.0, 1.0);
}
`;

/* ---- a decoded frame into its textures ------------------------------------ */

/** Where the frame's light is, whichever way it came: a colour picture, or planes. */
const FRAME = /* glsl */ `
uniform sampler2D uSrc;
#ifdef PLANES
uniform sampler2D uSrcU, uSrcV;
uniform vec4 uRange; // the light's black, and one over its span; one over the colours' span, and their middle
uniform vec3 uBits;  // what a plane's first and second byte count (ten bits have two), and how finely they are scattered on their way into eight
float value(vec4 t) { return dot(t.rg, uBits.xy); }
float lightOf(vec4 t) { return clamp((value(t) - uRange.x) * uRange.y, 0.0, 1.0); }
float lightAt(ivec2 p) { return lightOf(texelFetch(uSrc, p, 0)); }
float scatter(vec2 p) { return (fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))) - 0.5) * uBits.z; }
#else
uniform vec4 uMend; // what the way here has taken off a ten-bit picture, given back (picture.ts, mend)
vec3 whole(vec4 c) { return c.rgb * uMend.x + uMend.yzw; }
float lightAt(ivec2 p) { return dot(whole(texelFetch(uSrc, p, 0)), vec3(0.2126, 0.7152, 0.0722)); }
#endif
`;

/** `same`: the frame is as large as what it goes into, pixel for pixel; else it is made to fit. */
export const TO_LIGHT = (planes: boolean, same: boolean) => /* glsl */ `${HEAD}${planes ? "#define PLANES\n" : ""}${same ? "#define SAME\n" : ""}${FRAME}
uniform vec4 uTo;
out vec4 o;
void main() {
#ifdef SAME
  float y = lightAt(ivec2(gl_FragCoord.xy));
#else
  vec2 uv = gl_FragCoord.xy * uTo.zw;
#ifdef PLANES
  float y = lightOf(texture(uSrc, uv));
#else
  float y = dot(whole(texture(uSrc, uv)), vec3(0.2126, 0.7152, 0.0722));
#endif
#endif
#ifdef PLANES
  y += scatter(gl_FragCoord.xy);
#endif
  o = vec4(y);
}`;

export const TO_COLOUR = (planes: boolean) => /* glsl */ `${HEAD}${planes ? "#define PLANES\n" : ""}${FRAME}
uniform vec4 uTo;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy * uTo.zw;
#ifdef PLANES
  vec2 c = vec2(value(texture(uSrcU, uv)), value(texture(uSrcV, uv)));
  c = (c - uRange.w) * uRange.z + 0.50196 + vec2(scatter(gl_FragCoord.xy), scatter(gl_FragCoord.xy + 31.0));
  o = vec4(c, 0.0, 1.0);
#else
  // (Between four pixels: their mean.)
  vec3 a = whole(texture(uSrc, uv));
  float y = dot(a, vec3(0.2126, 0.7152, 0.0722));
  o = vec4((a.b - y) / 1.8556 + 0.50196, (a.r - y) / 1.5748 + 0.50196, 0.0, 1.0);
#endif
}`;

/** The depth picture put together again from its strips, and softened a little (the encoder's own marks go). */
export const TO_DEPTH = (planes: boolean) => /* glsl */ `${HEAD}${planes ? "#define PLANES\n" : ""}${FRAME}
uniform ivec4 uStrips; // first row, width, height, rows to a strip
uniform vec4 uTo;
out vec4 o;
float at(ivec2 p) {
  p = clamp(p, ivec2(0), uStrips.yz - 1);
  int k = p.y / uStrips.w;
  return lightAt(ivec2(p.x + k * uStrips.y, uStrips.x + p.y - k * uStrips.w));
}
void main() {
  if (uStrips.y != int(uTo.x)) {
    // The lighter film's is smaller: a cubic through its own pixels.
    vec2 q = gl_FragCoord.xy * vec2(uStrips.yz) * uTo.zw - 0.5;
    vec2 f = fract(q), f2 = f * f, f3 = f2 * f;
    vec2 w[4];
    w[0] = 1.0 - 3.0 * f + 3.0 * f2 - f3;
    w[1] = 4.0 - 6.0 * f2 + 3.0 * f3;
    w[2] = 1.0 + 3.0 * f + 3.0 * f2 - 3.0 * f3;
    w[3] = f3;
    float d = 0.0;
    for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) d += w[x].x * w[y].y * at(ivec2(floor(q)) + ivec2(x - 1, y - 1));
    o = vec4(d / 36.0);
    return;
  }
  ivec2 p = ivec2(gl_FragCoord.xy);
  float s = 4.0 * at(p);
  s += 2.0 * (at(p + ivec2(1, 0)) + at(p - ivec2(1, 0)) + at(p + ivec2(0, 1)) + at(p - ivec2(0, 1)));
  s += at(p + ivec2(1, 1)) + at(p + ivec2(-1, 1)) + at(p + ivec2(1, -1)) + at(p + ivec2(-1, -1));
  o = vec4(s / 16.0);
}`;

/** A sharp still, a few rows at a time, into textures like the film's own. */
export const FROM_STILL = (colour: boolean) => /* glsl */ `${HEAD}
uniform sampler2D uSrc;
uniform vec4 uTo;
uniform float uRow; // where these rows begin
out vec4 o;
void main() {
  vec2 p = vec2(gl_FragCoord.x, gl_FragCoord.y - uRow);
  vec3 a = ${colour ? "texture(uSrc, p * uTo.zw).rgb" : "texelFetch(uSrc, ivec2(p), 0).rgb"};
  float y = dot(a, vec3(0.2126, 0.7152, 0.0722));
  ${colour ? "o = vec4((a.b - y) / 1.8556 + 0.50196, (a.r - y) / 1.5748 + 0.50196, 0.0, 1.0);" : "o = vec4(y);"}
}`;

/** One small picture off a sheet, made large softly (cubic B-spline in four taps). */
export const FROM_SHEET = (colour: boolean) => /* glsl */ `${HEAD}
uniform sampler2D uSrc;
uniform vec4 uCell; // its corner and size on the sheet, in pixels
uniform vec4 uTo;   // size of what is drawn, and one over it
out vec4 o;
vec3 tap(vec2 p, vec2 k) { return texture(uSrc, (uCell.xy + clamp(p, vec2(0.5), uCell.zw - 0.5)) * k).rgb; }
void main() {
  vec2 k = 1.0 / vec2(textureSize(uSrc, 0));
  vec2 p = gl_FragCoord.xy * uTo.zw * uCell.zw - 0.5;
  vec2 i = floor(p), f = p - i;
  vec2 f2 = f * f, f3 = f2 * f;
  vec2 w0 = (1.0 - 3.0 * f + 3.0 * f2 - f3) / 6.0;
  vec2 w1 = (4.0 - 6.0 * f2 + 3.0 * f3) / 6.0;
  vec2 w3 = f3 / 6.0;
  vec2 w2 = 1.0 - w0 - w1 - w3;
  vec2 g0 = w0 + w1, g1 = w2 + w3;
  vec2 h0 = i - 0.5 + w1 / g0, h1 = i + 1.5 + w3 / g1;
  vec3 a = (tap(vec2(h0.x, h0.y), k) * g0.x + tap(vec2(h1.x, h0.y), k) * g1.x) * g0.y
         + (tap(vec2(h0.x, h1.y), k) * g0.x + tap(vec2(h1.x, h1.y), k) * g1.x) * g1.y;
  float y = dot(a, vec3(0.2126, 0.7152, 0.0722));
  ${colour ? "o = vec4((a.b - y) / 1.8556 + 0.50196, (a.r - y) / 1.5748 + 0.50196, 0.0, 1.0);" : "o = vec4(y);"}
}`;

/* ---- what is on the screen ------------------------------------------------ */

const PAIR = /* glsl */ `
uniform sampler2D uY0, uC0, uY1, uC1, uWas;
uniform vec2 uMix; // the second picture's share; the share of the picture there was before a cut
`;

/**
 * The lamp of the start screen, between two pictures of it. The hall's light and shadows are soft, and simply fade
 * from the one into the other; the lamp is small and bright, and would be seen twice. So each picture gives its lamp
 * to where the lamp is now: round it (its shade, and the cable it hangs on) both are read from where it was in them.
 * The rows: a point of the picture in metres from the lamp's middle; and such a point back on each picture.
 */
const HANG = /* glsl */ `
uniform vec3 uHang[6];
uniform float uWide; // metres round the lamp that go with it, less and less (none: there is no lamp)
void hang(inout vec2 s0, inout vec2 s1) {
  if (uWide <= 0.0) return;
  vec3 s = vec3(s0, 1.0);
  vec3 q = vec3(dot(uHang[0], s), dot(uHang[1], s), 1.0);
  float shade = (1.0 - smoothstep(0.66, 0.66 + uWide, abs(q.x))) * smoothstep(-0.42 - uWide, -0.42, q.y) * (1.0 - smoothstep(0.62, 0.62 + uWide, q.y));
  float cable = (1.0 - smoothstep(0.03, 0.03 + 0.7 * uWide, abs(q.x))) * smoothstep(0.3, 0.6, q.y);
  float w = max(shade, cable);
  s0 = mix(s0, vec2(dot(uHang[2], q), dot(uHang[3], q)), w);
  s1 = mix(s1, vec2(dot(uHang[4], q), dot(uHang[5], q)), w);
}
`;

/** What is on the screen, kept as one picture (its depth beside it), to fade from when the film cuts. */
export const KEEP = /* glsl */ `${HEAD}${YCC}${PAIR}${HANG}
uniform sampler2D uD0, uD1;
uniform vec4 uTo;
out vec4 o;
void main() {
  vec2 s = gl_FragCoord.xy * uTo.zw, s0 = s, s1 = s;
  hang(s0, s1);
  vec3 c = mix(rgb(texture(uY0, s0).r, texture(uC0, s0).rg), rgb(texture(uY1, s1).r, texture(uC1, s1).rg), uMix.x);
  float d = mix(texture(uD0, s).r, texture(uD1, s).r, uMix.x);
  o = mix(vec4(c, d), texture(uWas, s), uMix.y);
}`;

/** How near everything is (one over its distance, 1 for all that is nearer than ONE), and which way it leans. */
export const NEAR = /* glsl */ `${HEAD}
uniform sampler2D uD0, uD1, uWas;
uniform vec2 uMix;
uniform vec4 uTo;
uniform vec4 uDepth; // the kind of scale; log2(far / near); how near its near end is, and its far end
out vec4 o;
float d(vec2 s) { return mix(mix(texture(uD0, s).r, texture(uD1, s).r, uMix.x), texture(uWas, s).a, uMix.y); }
float near(float e) {
  if (uDepth.x < 0.5) return min(1.0, uDepth.z * exp2((e - 1.0) * uDepth.y));
  if (uDepth.x < 1.5) return min(1.0, mix(uDepth.w, uDepth.z, e));
  return min(1.0, 1.0 / mix(1.0 / uDepth.w, 1.0 / uDepth.z, e));
}
void main() {
  vec2 s = gl_FragCoord.xy * uTo.zw;
  vec2 h = 2.0 * uTo.zw;
  float n = near(d(s));
  // (Slopes of the distance's logarithm, over a few pixels: enough to say which way a surface faces.)
  float l = log2(near(d(s - vec2(h.x, 0.0)))), r = log2(near(d(s + vec2(h.x, 0.0))));
  float t = log2(near(d(s - vec2(0.0, h.y)))), b = log2(near(d(s + vec2(0.0, h.y))));
  o = vec4(n, clamp(vec2(r - l, b - t) / (2.0 * h) * 0.0577 + 0.5, 0.0, 1.0), 1.0);
}`;

/**
 * How near the thing is that is seen at each point of the window, once everything has slid by its own nearness
 * (what is near slides more than what is far): the first surface met, walking in from the front. At half the
 * film's size, which is already finer than the depth picture; the picture itself then takes one look.
 */
export const SLIDE = /* glsl */ `${HEAD}
uniform sampler2D uN;
uniform vec4 uTo;
uniform vec4 uView;
uniform vec2 uGive;
uniform float uStill;
out vec4 o;
void main() {
  vec2 p = uView.xy + (gl_FragCoord.xy * uTo.zw * 2.0 - 1.0) * uView.zw;
  const float STEPS = 9.0;
  float was = 1.0, gap = -1.0, n = 1.0;
  for (float i = 0.0; i <= STEPS; i++) {
    // (Closer together where most things are: far away.)
    n = 1.0 - i / STEPS;
    n *= n;
    float h = textureLod(uN, p - uGive * (n - uStill), 0.0).r - n;
    if (h >= 0.0) {
      n = mix(was, n, i == 0.0 ? 1.0 : gap / (gap - h));
      break;
    }
    was = n;
    gap = h;
  }
  o = vec4(n);
}`;

const CURVE = /* glsl */ `
uniform sampler2D uCurve;
uniform float uLifted;
vec3 finish(vec3 c) {
  if (uLifted < 0.5) return c;
  vec3 p = c * (255.0 / 256.0) + 0.5 / 256.0;
  return vec3(texture(uCurve, vec2(p.r, 0.5)).r, texture(uCurve, vec2(p.g, 0.5)).r, texture(uCurve, vec2(p.b, 0.5)).r);
}
`;

/** The light that hangs in the room: a very small, soft copy of the picture (the dust is lit by it). */
export const GLOW = /* glsl */ `${HEAD}${YCC}${PAIR}${CURVE}
uniform vec4 uTo;
out vec4 o;
void main() {
  vec3 c = vec3(0.0);
  for (int j = 0; j < 4; j++)
    for (int i = 0; i < 4; i++) {
      vec2 s = (gl_FragCoord.xy + (vec2(i, j) - 1.5) * 0.5) * uTo.zw;
      vec3 a = finish(rgb(texture(uY0, s).r, texture(uC0, s).rg));
      c += a * a;
    }
  o = vec4(sqrt(c / 16.0), 1.0);
}`;

export const SOFTEN = /* glsl */ `${HEAD}
uniform sampler2D uSrc;
uniform vec4 uTo;
uniform vec2 uWay;
out vec4 o;
void main() {
  vec2 s = gl_FragCoord.xy * uTo.zw, h = uWay * uTo.zw;
  o = 0.227 * texture(uSrc, s) + 0.316 * (texture(uSrc, s + 1.385 * h) + texture(uSrc, s - 1.385 * h)) + 0.0705 * (texture(uSrc, s + 3.231 * h) + texture(uSrc, s - 3.231 * h));
}`;

/**
 * THE PICTURE. The window onto it (cover, about the focus); how it gives under
 * the pointer; two film frames mixed by the time between them; the lamp in the
 * reader's hand; the paper at the end; grain, and a dither that no gradient
 * bands under.
 */
export const SHOW = /* glsl */ `${HEAD}${YCC}${PAIR}${HANG}${CURVE}
uniform sampler2D uN, uSlide, uBlue, uY2, uC2;
uniform vec4 uFine;   // the sharp still's share, its pixels, how much sharper it is drawn
uniform vec4 uTo;     // the canvas, and one over it
uniform vec4 uView;   // centre and half size of the window, in the picture
uniform vec2 uSize;   // the picture's pixels
uniform float uSharp;
uniform vec2 uGive;   // how far the nearest thing slides, in the picture
uniform float uStill; // the nearness that stays where it is
uniform vec4 uLamp;   // where (in the window, 0..1), how strong, the canvas's shape
uniform vec4 uPaper;  // colour, how much
uniform vec4 uNoise;  // its offset; grain; dither
out vec4 o;

// Catmull-Rom in five taps, kept within what its neighbours say, and drawn a little sharper where there is
// little contrast to begin with.
float light(sampler2D t, vec2 s, vec2 size, float sharp) {
  vec2 p = s * size;
  vec2 c = floor(p - 0.5) + 0.5;
  vec2 f = p - c;
  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f));
  vec2 w1 = 1.0 + f * f * (-2.5 + 1.5 * f);
  vec2 w2 = f * (0.5 + f * (2.0 - 1.5 * f));
  vec2 w3 = f * f * (-0.5 + 0.5 * f);
  vec2 wm = w1 + w2, k = 1.0 / size;
  vec2 a = (c - 1.0) * k, m = (c + w2 / wm) * k, z = (c + 2.0) * k;
  float n = textureLod(t, vec2(m.x, a.y), 0.0).r, w = textureLod(t, vec2(a.x, m.y), 0.0).r;
  float i = textureLod(t, m, 0.0).r;
  float e = textureLod(t, vec2(z.x, m.y), 0.0).r, u = textureLod(t, vec2(m.x, z.y), 0.0).r;
  float kn = wm.x * w0.y, kw = w0.x * wm.y, ki = wm.x * wm.y, ke = w3.x * wm.y, ku = wm.x * w3.y;
  float v = (n * kn + w * kw + i * ki + e * ke + u * ku) / (kn + kw + ki + ke + ku);
  float lo = min(i, min(min(n, w), min(e, u))), hi = max(i, max(max(n, w), max(e, u)));
  float room = sqrt(clamp(min(lo, 1.0 - hi) / max(hi, 0.004), 0.0, 1.0));
  v += (v - 0.25 * (n + w + e + u)) * sharp * room;
  return clamp(v, lo - 0.03 * room, hi + 0.03 * room);
}

void main() {
  vec2 q = vec2(gl_FragCoord.x, uTo.y - gl_FragCoord.y) * uTo.zw;
  vec2 s = uView.xy + (q * 2.0 - 1.0) * uView.zw;
  if (uGive != vec2(0.0)) s -= uGive * (textureLod(uSlide, q, 0.0).r - uStill);
  vec2 s0 = s, s1 = s;
  hang(s0, s1);
  float y = 0.0;
  vec2 c = vec2(0.0);
  if (uFine.x < 1.0) {
    y = light(uY0, s0, uSize, uSharp);
    c = textureLod(uC0, s0, 0.0).rg;
    if (uMix.x > 0.0) {
      y = mix(y, light(uY1, s1, uSize, uSharp), uMix.x);
      c = mix(c, textureLod(uC1, s1, 0.0).rg, uMix.x);
    }
  }
  if (uFine.x > 0.0) {
    y = mix(y, light(uY2, s, uFine.yz, uFine.w), uFine.x);
    c = mix(c, textureLod(uC2, s, 0.0).rg, uFine.x);
  }
  vec3 a = rgb(y, c);
  if (uMix.y > 0.0) a = mix(a, textureLod(uWas, s, 0.0).rgb, uMix.y);
  a = finish(a);

  // The lamp: held at the glass, so what is near is lit most, and what faces it. It only ever multiplies
  // what is there, and lifts what is bright already the least.
  if (uLamp.z > 0.001) {
    vec2 r = (q - uLamp.xy) * vec2(uLamp.w, 1.0) / 0.18;
    float f = exp(-0.75 * dot(r, r)) + 0.16 * exp(-0.11 * dot(r, r));
    vec3 g = textureLod(uN, s, 0.0).rgb;
    float near = mix(0.34, 1.0, smoothstep(0.03, 0.4, g.r));
    vec3 face = normalize(vec3((0.5 - g.gb) * vec2(5.0, 5.0), 1.0));
    vec3 to = normalize(vec3(-r * 0.75, 1.0));
    float lit = mix(1.0, clamp(dot(face, to) * 1.25, 0.0, 1.5), 0.7);
    vec3 l = a * a;
    float bright = dot(l, LUMA);
    float k = uLamp.z * f * near * lit / (1.0 + 5.0 * bright);
    l *= 1.0 + k * vec3(2.5, 1.95, 1.3);
    a = sqrt(l / (1.0 + max(0.0, dot(l, LUMA) - bright) * 0.35));
  }

  a = mix(a, uPaper.rgb, uPaper.a);
  // Grain (it sits in the shadows and the middle), then the dither.
  vec2 z = gl_FragCoord.xy + uNoise.xy;
  float b0 = texelFetch(uBlue, ivec2(z) & 127, 0).r, b1 = texelFetch(uBlue, (ivec2(z) + ivec2(37, 71)) & 127, 0).r;
  float tri = b0 + b1 - 1.0;
  float lum = dot(a, LUMA);
  a += tri * (uNoise.z * (1.0 - uPaper.a) * (0.35 + 0.65 * smoothstep(0.0, 0.25, lum)) * (1.0 - 0.75 * smoothstep(0.45, 1.0, lum)) + uNoise.w);
  o = vec4(a, 1.0);
}`;

/**
 * THE DUST: motes in the air of the room, seen only where light stands in it
 * (the picture's own light, softened, or the lamp's), and only in front of
 * what the depth picture says is there.
 */
export const DUST_V = /* glsl */ `#version 300 es
precision highp float;
precision highp sampler2D;
layout(location = 0) in vec4 aAt;   // where in the picture (0..1), how near, its own chance
layout(location = 1) in vec3 aLook; // size, twinkle, strength
uniform sampler2D uN, uGlow;
uniform vec4 uTo, uView, uLamp;
uniform vec2 uGive;
uniform float uStill, uDust;
out vec3 vTint;
out vec2 vAt;
out float vSoft;
void main() {
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0;
  vec2 s = aAt.xy;
  vec2 q = (s + uGive * (aAt.z - uStill) - uView.xy) / uView.zw;   // -1..1 in the window
  vec3 g = textureLod(uGlow, clamp(s, 0.01, 0.99), 0.0).rgb;
  float there = textureLod(uN, clamp(s, 0.0, 1.0), 0.0).r;
  float front = smoothstep(-0.006, 0.02, aAt.z - there);
  float l = dot(g * g, vec3(0.2126, 0.7152, 0.0722));
  vec2 r = (q * 0.5 + 0.5 - uLamp.xy) * vec2(uLamp.w, 1.0) / 0.18;
  float lamp = uLamp.z * exp(-0.9 * dot(r, r));
  // Lit air shows it; against something bright it is lost.
  float lost = 1.0 - smoothstep(0.1, 0.42, l);
  vec3 tint = (g * smoothstep(0.006, 0.09, l) * 0.62 + vec3(1.0, 0.8, 0.56) * lamp * 0.42) * lost;
  vTint = tint * aLook.y * aLook.z * front * uDust;
  float px = aLook.x * uTo.y / 1080.0;
  // (Smaller than a pixel: a pixel, and fainter.)
  float size = max(px, 1.1);
  vTint *= (px * px) / (size * size);
  vSoft = smoothstep(2.5, 9.0, px);
  vAt = c;
  if (max(vTint.r, max(vTint.g, vTint.b)) < 0.004) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  gl_Position = vec4(q.x + c.x * size * 2.0 * uTo.z, -q.y + c.y * size * 2.0 * uTo.w, 0.0, 1.0);
}`;

export const DUST_F = /* glsl */ `#version 300 es
precision highp float;
in vec3 vTint;
in vec2 vAt;
in float vSoft;
out vec4 o;
void main() {
  float r = dot(vAt, vAt);
  if (r > 1.0) discard;
  // A speck is a point; a near one is out of focus: wide, soft, and hardly there.
  float a = mix(exp(-4.5 * r) * (1.0 - r), 0.24 * (1.0 - r) * (1.0 - r), vSoft);
  o = vec4(vTint * a, 0.0);
}`;
