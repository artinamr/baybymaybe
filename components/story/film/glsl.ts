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
// What the way here has taken off a ten-bit picture, given back; and how it has spread each of the film's colours over the pixels round it, undone (spread.ts).
uniform vec4 uMend, uAcross, uDown;
uniform float uWeak;
vec3 whole(vec4 c) {
  vec3 a = c.rgb * uMend.x + uMend.yzw;
  a.b += uWeak * (a.b - dot(a, vec3(0.2126, 0.7152, 0.0722)));
  return a;
}
float lightAt(ivec2 p) { return dot(whole(texelFetch(uSrc, p, 0)), vec3(0.2126, 0.7152, 0.0722)); }
vec2 colourOf(vec3 a) {
  float y = dot(a, vec3(0.2126, 0.7152, 0.0722));
  return vec2((a.b - y) / 1.8556, (a.r - y) / 1.5748);
}
// The colour of four pixels (p: the first of them).
vec2 colourAt(ivec2 p) {
  ivec2 most = textureSize(uSrc, 0) - 1;
  vec3 a = vec3(0.0);
  for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) a += uAcross[i] * uDown[j] * texelFetch(uSrc, clamp(p + ivec2(i, j) - 1, ivec2(0), most), 0).rgb;
  return colourOf(whole(vec4(a, 1.0)));
}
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
  // (Where it is made smaller, a colour is the mean of what it covers.)
  vec2 k = uTo.zw * vec2(textureSize(uSrc, 0)) - 2.0;
  vec2 c = abs(k.x) + abs(k.y) < 0.01 ? colourAt(2 * ivec2(gl_FragCoord.xy)) : colourOf(whole(texture(uSrc, uv)));
  o = vec4(c + 0.50196, 0.0, 1.0);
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

/**
 * ...of a film that says how everything in it moves by itself. How near things are is taken as it came: a moment between
 * two pictures needs its edges where they are (what wants them soft gets them so from WIDEN).
 */
export const TO_NEAR = (planes: boolean) => /* glsl */ `${HEAD}${planes ? "#define PLANES\n" : ""}${FRAME}
uniform ivec4 uStrips;
out vec4 o;
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy);
  int k = p.y / uStrips.w;
  o = vec4(lightAt(ivec2(p.x + k * uStrips.y, uStrips.x + p.y - k * uStrips.w)));
}`;

/**
 * ...and the moves are the colour of that same strip, half as fine: across and down, in points of 1920, for one step of
 * the film's own time (film.json, `moves`), as a root of them, so that small ones are finer than large ones.
 */
export const TO_MOVE = (planes: boolean) => /* glsl */ `${HEAD}${planes ? "#define PLANES\n" : ""}${FRAME}
uniform ivec4 uStrips;
uniform float uTop; // the most it can say
out vec4 o;
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy);
  int k = p.y * 2 / uStrips.w;
  p = ivec2(p.x + k * uStrips.y / 2, (uStrips.x + 2 * p.y - k * uStrips.w) / 2);
#ifdef PLANES
  vec2 c = (vec2(value(texelFetch(uSrcU, p, 0)), value(texelFetch(uSrcV, p, 0))) - uRange.w) * uRange.z;
#else
  vec2 c = colourAt(2 * p);
#endif
  o = vec4(4.0 * c * abs(c) * uTop, 0.0, 1.0);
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
uniform vec2 uMix;       // the second picture's share; the share of the picture there was before a cut
uniform sampler2D uMove; // both moved to one moment (MOVE): how far from here each is looked up
uniform float uMoved;
`;

/**
 * THE MOMENT BETWEEN TWO PICTURES. To fade from the one into the next shows everything twice where the camera is quick.
 * So both are moved to the moment that is asked for, and nothing about that is guessed: how the camera went is known,
 * how near everything is came with the film, and how far each thing goes by itself did too. For every point: which thing
 * of the first picture has got here by now, and which of the second was here? Asked three times over: from where it
 * seems to be, where does it get to? Where both pictures know what is here they are mixed by the time; if one of them
 * couldn't see it, the other alone; if they find two different things, the nearer one hides the other.
 * A small pass, as fine as the depth picture; the picture itself then takes one look at each where this says.
 * (The studio's model of it, which it is held against: docs/STORY.md.)
 */
export const MOVE = /* glsl */ `${HEAD}
uniform sampler2D uD0, uD1, uM0, uM1;
uniform vec4 uTo;
uniform vec4 uGo[6]; // from the first picture's camera to the second's, and back: right, up, away
uniform vec4 uWide;  // half of what they see, a metre away: the first across and down, the second
uniform vec4 uWhen;  // how far on the moment is (0..1); how many steps of the moves lie between the pictures; the farthest; log2(farthest / nearest)
layout(location = 0) out vec4 oTo;
layout(location = 1) out vec2 oPart; // how near what is there is; the second picture's share
const vec2 POINTS = vec2(1920.0, 1080.0);
// Where it is in that picture; by how many points that is off; how near it is.
vec4 find(sampler2D d, sampler2D m, vec2 s, vec2 k, vec2 to, vec4 x, vec4 y, vec4 z, float f, float own) {
  vec2 p = s;
  vec4 at = vec4(0.0);
  for (int i = 0; i < 4; i++) {
    float e = textureLod(d, p, 0.0).r, far = uWhen.z * exp2(-e * uWhen.w);
    vec4 a = vec4(vec2(2.0 * p.x - 1.0, 1.0 - 2.0 * p.y) * k * far, far, 1.0);
    vec2 q = 0.5 + vec2(0.5, -0.5) * vec2(dot(x, a), dot(y, a)) / (max(dot(z, a), 0.05) * to);
    q = s - f * (q - p + textureLod(m, p, 0.0).rg * own / POINTS);
    at = vec4(p, length((q - p) * POINTS), e);
    p = q;
  }
  return at;
}
void main() {
  vec2 s = gl_FragCoord.xy * uTo.zw;
  float f = uWhen.x;
  vec4 a = find(uD0, uM0, s, uWide.xy, uWide.zw, uGo[0], uGo[1], uGo[2], f, uWhen.y);
  vec4 b = find(uD1, uM1, s, uWide.zw, uWide.xy, uGo[3], uGo[4], uGo[5], 1.0 - f, -uWhen.y);
  // Found (within a few points), or not; and how many doublings of the distance the second's lies behind the first's.
  float ga = clamp(1.5 - a.z / 3.0, 0.0, 1.0), gb = clamp(1.5 - b.z / 3.0, 0.0, 1.0);
  float r = (a.w - b.w) * uWhen.w / 0.08;
  float wa = (1.0 - f) * (ga * (1.0 - clamp(-r - 1.0, 0.0, 1.0) * gb) + 1e-4);
  float wb = f * (gb * (1.0 - clamp(r - 1.0, 0.0, 1.0) * ga) + 1e-4);
  float part = wb / (wa + wb);
  oTo = vec4(a.xy - s, b.xy - s);
  oPart = vec2(mix(a.w, b.w, part), part);
}`;

/**
 * How near things are, for what leans, hangs in the air or is lit: each thing a pixel larger, and soft, in two turns (so
 * no edge shows a halo). The other number, if there is one, goes along as it is.
 */
export const WIDEN = /* glsl */ `${HEAD}
uniform sampler2D uD0, uD1;
uniform vec4 uTo;
uniform vec3 uWay; // across, or down; the second's share
out vec4 o;
vec2 at(vec2 s) {
  vec2 a = textureLod(uD0, s, 0.0).rg;
  return uWay.z > 0.0 ? mix(a, textureLod(uD1, s, 0.0).rg, uWay.z) : a;
}
void main() {
  vec2 s = gl_FragCoord.xy * uTo.zw, h = uWay.xy * uTo.zw, m = at(s);
  float a = at(s - 3.0 * h).r, b = at(s - 2.0 * h).r, c = at(s - h).r, d = at(s + h).r, e = at(s + 2.0 * h).r, f = at(s + 3.0 * h).r;
  float bc = max(b, c), de = max(d, e), cm = max(c, m.r);
  o = vec4(0.3434 * max(cm, d) + 0.2427 * (max(bc, m.r) + max(m.r, de)) + 0.0856 * (max(a, bc) + max(de, f)), m.g, 0.0, 1.0);
}`;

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

/** How near things are, softly, and the second picture's share: from WIDEN; or, in a film without moves, from the two pictures' own. */
const DEEP = /* glsl */ `
uniform sampler2D uD0, uD1, uDeep;
uniform float uSoft;
vec2 deep(vec2 s) {
  if (uSoft < 0.5) return vec2(mix(textureLod(uD0, s, 0.0).r, textureLod(uD1, s, 0.0).r, uMix.x), uMix.x);
  vec2 d = textureLod(uDeep, s, 0.0).rg;
  return vec2(d.x, uMoved > 0.5 ? d.y : uMix.x);
}
`;

/** What is on the screen, kept as one picture (its depth beside it), to fade from when the film cuts. */
export const KEEP = /* glsl */ `${HEAD}${YCC}${PAIR}${HANG}${DEEP}
uniform vec4 uTo;
out vec4 o;
void main() {
  vec2 s = gl_FragCoord.xy * uTo.zw, s0 = s, s1 = s;
  vec2 d = deep(s);
  if (uMoved > 0.5) {
    vec4 g = textureLod(uMove, s, 0.0);
    s0 += g.xy;
    s1 += g.zw;
  } else hang(s0, s1);
  vec3 c = mix(rgb(texture(uY0, s0).r, texture(uC0, s0).rg), rgb(texture(uY1, s1).r, texture(uC1, s1).rg), d.y);
  o = mix(vec4(c, d.x), texture(uWas, s), uMix.y);
}`;

/** How near everything is (one over its distance, 1 for all that is nearer than ONE), and which way it leans; the second picture's share goes along. */
export const NEAR = /* glsl */ `${HEAD}${PAIR}${DEEP}
uniform vec4 uTo;
uniform vec4 uDepth; // the kind of scale; log2(far / near); how near its near end is, and its far end
out vec4 o;
float d(vec2 s) { return mix(deep(s).x, textureLod(uWas, s, 0.0).a, uMix.y); }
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
  // (Where one thing ends and another lies behind it there is no slope, only a step: nothing faces anywhere.)
  float c = 2.0 * log2(n), one = 1.0 - smoothstep(0.02, 0.1, max(abs(l + r - c), abs(t + b - c)));
  o = vec4(n, clamp(vec2(r - l, b - t) / (2.0 * h) * 0.0577 * one + 0.5, 0.0, 1.0), deep(s).y);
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
  vec2 to = uMoved > 0.5 ? textureLod(uMove, gl_FragCoord.xy * uTo.zw, 0.0).xy : vec2(0.0);
  for (int j = 0; j < 4; j++)
    for (int i = 0; i < 4; i++) {
      vec2 s = (gl_FragCoord.xy + (vec2(i, j) - 1.5) * 0.5) * uTo.zw + to;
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

/* ---- the lamp in the reader's hand, as true light (lamp.ts) ----------------- */

/**
 * One of the four pictures a rest is made of, a few rows at a time, into the lamp's own textures (`uPart`): its matt
 * colour (the root of it); how strongly it shines (the root), and how far from white to brass that shine is; which way
 * it faces (folded onto a square); how rough it is; how far away (metres).
 */
export const SURFACE = /* glsl */ `${HEAD}
uniform sampler2D uSrc;
uniform int uPart;
uniform float uRow;  // where these rows begin
uniform vec3 uFar;   // the farthest; log2(farthest / nearest); how often the fine part of it goes to and fro
out vec4 o;
void main() {
  vec3 a = texelFetch(uSrc, ivec2(gl_FragCoord.x, gl_FragCoord.y - uRow), 0).rgb;
  if (uPart == 0) o = vec4(a, 0.0);
  else if (uPart == 1) {
    float m = max(a.r, max(a.g, a.b));
    o = vec4(0.0, 0.0, m, clamp((1.0 - a.b * a.b / max(a.r * a.r, 1e-3)) / 0.72, 0.0, 1.0) * smoothstep(0.1, 0.25, m));
  } else if (uPart == 2) {
    vec3 n = a * 2.0 - 1.0;
    n /= abs(n.x) + abs(n.y) + abs(n.z) + 1e-5;
    vec2 e = n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0);
    o = vec4(e * 0.5 + 0.5, 0.0, 0.0);
  } else if (uPart == 3) o = vec4(a.r);
  else {
    // (The coarse part says which fold it is in, the fine one where in it.)
    float c = a.g * uFar.z, v = c, best = 9.0;
    for (float i = -1.0; i <= 1.0; i++) {
      float q = floor(c) + i;
      float t = q + (mod(q, 2.0) < 0.5 ? a.b : 1.0 - a.b);
      if (abs(t - c) < best) {
        best = abs(t - c);
        v = t;
      }
    }
    o = vec4(uFar.x * exp2(-v / uFar.z * uFar.y));
  }
}`;

const FACING = /* glsl */ `
uniform sampler2D uMake, uZ;
vec3 facing(vec2 e) {
  e = e * 2.0 - 1.0;
  vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y));
  float t = max(-n.z, 0.0);
  n.xy += vec2(n.x >= 0.0 ? -t : t, n.y >= 0.0 ? -t : t);
  return normalize(n);
}
`;

/**
 * Once all of that lies there: where two things, or two sides of one, meet. There what a thing is made of, which way it
 * faces and how far it is are two things' at once, and half a pixel beside the picture's own edge: a light worked out
 * from that is a bright thread along everything. So which way it faces is taken over a few pixels, and where those are
 * not of one mind it does not shine; and beside how far it is there now stands, at an edge, where to look instead: a step
 * to that side of it which answers a light less (1, -1: right, left; 2, -2: down, up).
 */
export const MEET = /* glsl */ `${HEAD}${FACING}
uniform sampler2D uMatt;
uniform int uPart;
out vec4 o;
ivec2 inside(ivec2 p) { return clamp(p, ivec2(0), textureSize(uZ, 0) - 1); }
float w(ivec2 p) { return 1.0 / texelFetch(uZ, inside(p), 0).r; }
float answers(ivec2 p) {
  vec3 m = texelFetch(uMatt, inside(p), 0).rgb;
  float k = w(p);
  return dot(m * m, vec3(0.3, 0.59, 0.11)) * k * k;
}
void main() {
  if (uPart == 0) {
    vec3 n = vec3(0.0);
    vec2 k = vec2(0.0);
    for (int i = 0; i < 4; i++) {
      vec4 c = textureLod(uMake, (gl_FragCoord.xy + 1.25 * vec2((i & 1) * 2 - 1, (i & 2) - 1)) / vec2(textureSize(uMake, 0)), 0.0);
      n += 0.25 * facing(c.rg);
      k += 0.25 * c.ba;
    }
    k.x *= sqrt(smoothstep(0.9, 0.985, dot(n, n)));
    n /= abs(n.x) + abs(n.y) + abs(n.z) + 1e-5;
    vec2 e = n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0);
    o = vec4(e * 0.5 + 0.5, k);
  } else {
    // (Across a plane one over the distance runs evenly.)
    ivec2 p = ivec2(gl_FragCoord.xy), x = ivec2(2, 0), y = ivec2(0, 2);
    float c = w(p);
    vec2 off = abs(vec2(w(p - x) + w(p + x), w(p - y) + w(p + y)) / c - 2.0);
    ivec2 to = off.x > off.y ? x : y;
    float side = (off.x > off.y ? 1.0 : 2.0) * (answers(p + to) < answers(p - to) ? 1.0 : -1.0);
    o = vec4(1.0 / c, max(off.x, off.y) < 0.015 ? 0.0 : side, 0.0, 1.0);
  }
}`;

const HELD = /* glsl */ `${FACING}
uniform vec4 uHeld; // the lamp: where (metres: right, up, towards us), and the square of how far it hangs from what it is held to
uniform vec4 uLens; // the view: half its width and height, a metre away; how far away what the lamp is held to is; how soon its light is gone
float away(vec2 s) {
  ivec2 n = textureSize(uZ, 0);
  return texelFetch(uZ, clamp(ivec2(s * vec2(n)), ivec2(0), n - 1), 0).r;
}
vec3 place(vec2 s, float z) { return vec3((s.x * 2.0 - 1.0) * uLens.x, (1.0 - s.y * 2.0) * uLens.y, -1.0) * z; }
`;

/**
 * Its shadows, at half the canvas's size or less: from every point of the picture towards the lamp, step by step (closer
 * together at first): is anything in the way, and no farther before it than a person is thick? A few steps a frame, each
 * time to another point of the lamp, and most of what was found before stays: they come clear while the hand rests. The
 * lamp has a size, so the farther behind a thing what its shadow falls on lies, the less there is of it: a tile darkens
 * the tile under it, and the wall ten metres back not at all. (Only what is that near is looked for.)
 */
export const CAST = /* glsl */ `${HEAD}${HELD}
uniform sampler2D uBlue, uWas;
uniform vec4 uTo, uShade; // the part of the picture they are thrown in: its centre, and half its size
uniform vec2 uKeep;       // how much of what was found before stays; which frame it is
out vec4 o;
void main() {
  vec2 s = uShade.xy + (gl_FragCoord.xy * uTo.zw * 2.0 - 1.0) * uShade.zw;
  float z = away(s), stop = 0.0;
  vec3 p = place(s, z), n = facing(textureLod(uMake, s, 0.0).rg);
  ivec2 i = ivec2(gl_FragCoord.xy);
  vec4 grain = fract(vec4(texelFetch(uBlue, i & 127, 0).r, texelFetch(uBlue, (i + ivec2(37, 71)) & 127, 0).r,
    texelFetch(uBlue, (i + ivec2(89, 17)) & 127, 0).r, texelFetch(uBlue, (i + ivec2(13, 101)) & 127, 0).r)
    + uKeep.y * vec4(0.6180, 0.7549, 0.5698, 0.4384));
  vec3 d = uHeld.xyz + (grain.yzw * 2.0 - 1.0) * 0.12 * sqrt(uHeld.w) - p;
  if (dot(n, d) > 0.0) {
    const float STEPS = 12.0;
    vec3 from = p + n * (0.004 * z + 0.012);
    vec4 gaps = vec4(1.0, 2.5, 0.0, 0.0) * (0.015 + 0.004 * z) + vec4(0.0, 0.0, 0.35, 0.6);
    float far = length(d), most = 1.33 + 0.057 * z, go = min(0.94 * far, most);
    d /= far;
    for (float k = 1.0; k <= STEPS && stop < 0.99; k++) {
      float f = (k - grain.x) / STEPS, by = go * f * sqrt(f);
      vec3 c = from + d * by;
      float gap = -c.z - away(vec2(c.x, -c.y) / (-c.z * uLens.xy) * 0.5 + 0.5);
      float near = 1.0 - by * by / (most * most);
      stop = max(stop, smoothstep(gaps.x, gaps.y, gap) * (1.0 - smoothstep(gaps.z, gaps.w, gap)) * near * near);
    }
  }
  float seen = 1.0 - stop;
  if (uKeep.x > 0.0) seen = mix(seen, texelFetch(uWas, i, 0).r, uKeep.x);
  o = vec4(seen, z, 0.0, 1.0);
}`;

/** ...softened along each surface, never across an edge. */
export const EASE = /* glsl */ `${HEAD}
uniform sampler2D uSrc;
uniform vec2 uWay;
out vec4 o;
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy), most = textureSize(uSrc, 0) - 1, way = ivec2(uWay);
  vec2 c = texelFetch(uSrc, p, 0).rg;
  float s = 0.4 * c.r, w = 0.4;
  for (int i = 1; i <= 2; i++)
    for (int k = -1; k <= 1; k += 2) {
      vec2 a = texelFetch(uSrc, clamp(p + way * (i * k), ivec2(0), most), 0).rg;
      float g = (i == 1 ? 0.24 : 0.06) * step(abs(a.g - c.g), 0.03 * c.g);
      s += g * a.r;
      w += g;
    }
  o = vec4(s / w, c.g, 0.0, 1.0);
}`;

/** (A shader can only hold so many textures: here the film's curve lies in the lamp's table.) */
const LAMP = /* glsl */ `${HELD}
uniform sampler2D uMatt, uCast, uTone;
uniform float uLifted;
vec3 finish(vec3 c) {
  if (uLifted < 0.5) return c;
  vec3 p = c * (255.0 / 1024.0) + 0.5 / 1024.0;
  return vec3(textureLod(uTone, vec2(p.r, 5.0 / 6.0), 0.0).r, textureLod(uTone, vec2(p.g, 5.0 / 6.0), 0.0).r, textureLod(uTone, vec2(p.b, 5.0 / 6.0), 0.0).r);
}
uniform vec4 uTrue; // the lamp's colour, and its share: how much of it is seen in place of the simple one
uniform vec2 uSpan; // the least light the film's curve knows (its log2), and how much more the most is
uniform vec4 uShade;

float shaded(vec2 s, float z) {
  vec2 n = vec2(textureSize(uCast, 0));
  vec2 p = ((s - uShade.xy) / uShade.zw * 0.5 + 0.5) * n - 0.5, f = fract(p);
  ivec2 i = ivec2(floor(p)), most = ivec2(n) - 1;
  float seen = 0.0, all = 0.0;
  for (int y = 0; y < 2; y++)
    for (int x = 0; x < 2; x++) {
      vec2 a = texelFetch(uCast, clamp(i + ivec2(x, y), ivec2(0), most), 0).rg;
      float k = ((x == 0 ? 1.0 - f.x : f.x) * (y == 0 ? 1.0 - f.y : f.y) + 0.02) * (abs(a.g - z) < 0.03 * z ? 1.0 : 0.004);
      seen += k * a.r;
      all += k;
    }
  return seen / all;
}
// (The film's curve on grey: what is seen of a light; and the light, as its log2, of what is seen.)
vec3 film(vec3 l) {
  vec3 u = clamp((log2(l) - uSpan.x) / uSpan.y, 0.0, 1.0) * (1023.0 / 1024.0) + 0.5 / 1024.0;
  return vec3(textureLod(uTone, vec2(u.r, 1.0 / 6.0), 0.0).r, textureLod(uTone, vec2(u.g, 1.0 / 6.0), 0.0).r, textureLod(uTone, vec2(u.b, 1.0 / 6.0), 0.0).r);
}
vec3 before(vec3 a) {
  vec3 u = a * (1023.0 / 1024.0) + 0.5 / 1024.0;
  return exp2(vec3(textureLod(uTone, vec2(u.r, 0.5), 0.0).r, textureLod(uTone, vec2(u.g, 0.5), 0.0).r, textureLod(uTone, vec2(u.b, 0.5), 0.0).r));
}

// What the lamp adds to the light at one place of the picture.
vec3 adds(vec2 s, float power) {
  float z = away(s);
  vec4 m = textureLod(uMatt, s, 0.0);
  vec4 k = textureLod(uMake, s, 0.0);
  vec3 n = facing(k.rg), p = place(s, z), v = -normalize(p), d = uHeld.xyz - p;
  float r2 = dot(d, d);
  vec3 l = d * inversesqrt(r2), h = normalize(l + v);
  float nl = dot(n, l), wrap = clamp(nl * 0.5 + 0.5, 0.0, 1.0);
  nl = max(nl, 0.0);
  float nh = clamp(dot(n, h), 0.0, 1.0), nv = clamp(dot(n, v), 0.08, 1.0), vh = clamp(dot(v, h), 0.0, 1.0);
  // (Its pool is drawn in to half of what the studio's lamp has: one sees where the light is, and that it goes with the hand.)
  float e = power * 1.7 * uHeld.w / (r2 + 0.35 * uHeld.w) * exp(-r2 / (uHeld.w * uLens.w * 0.5));
  float lit = nl * e;
  if (lit > 0.0005) lit *= shaded(s, z);
  // (What is white is held back, so that a name on a tile stays as easy to read under the lamp as without it.)
  vec3 add = m.rgb * m.rgb * (lit + wrap * e * 0.1);
  add /= 1.0 + 1.1 * max(add.r, max(add.g, add.b));
  // (Brass and lacquer answer it softly: a broad sheen, never a spark. The film's own lamps have the sparks.)
  float t = max(m.a, 0.42);
  t *= t;
  float g = 0.5 * t, w = nh * nh * (t * t - 1.0) + 1.0;
  float spec = min(t * t / (w * w) / ((nl * (1.0 - g) + g) * (nv * (1.0 - g) + g) * 4.0 + 1e-4), 9.0) * 0.2;
  vec3 shine = k.b * k.b * mix(vec3(1.0), vec3(1.0, 0.65, 0.28), k.a);
  float graze = 1.0 - vh;
  graze *= graze * graze * graze * graze;
  return add + spec * lit * (shine + (1.0 - shine) * graze * 0.4 * (1.0 - m.a));
}

// The finished picture, lit once more. (r: how far from the hand, in heights of the window.)
vec3 lamplit(vec3 a, vec2 s, float r, float power) {
  // (At an edge, on a lattice, on a spoke: as it is a step beside it. MEET.)
  ivec2 size = textureSize(uZ, 0);
  float to = texelFetch(uZ, clamp(ivec2(s * vec2(size)), ivec2(0), size - 1), 0).g;
  vec3 add = adds(s + 1.6 * (abs(to) > 1.5 ? vec2(0.0, 0.5 * to) : vec2(to, 0.0)) / vec2(size), power);
  // (And the air about the lamp.)
  add += power * 0.012 * exp(-r / 0.055);
  vec3 x = before(a);
  return clamp(a + film(x + add * uTrue.rgb) - film(x), 0.0, 1.0);
}
`;

/**
 * THE PICTURE. The window onto it (cover, about the focus); how it gives under
 * the pointer; two film frames moved to the moment between them; the lamp in the
 * reader's hand; the paper at the end; grain, and a dither that no gradient
 * bands under. (`lit`: with the lamp as true light over the simple one.)
 */
export const SHOW = (lit: boolean) => /* glsl */ `${HEAD}${YCC}${PAIR}${HANG}${lit ? LAMP : CURVE}
uniform sampler2D uN, uSlide, uBlue, uY2, uC2;
uniform vec4 uFine;   // the sharp still's share, its pixels, how much sharper it is drawn
uniform vec4 uTo;     // the canvas, and one over it
uniform vec4 uView;   // centre and half size of the window, in the picture
uniform vec2 uSize;   // the picture's pixels
uniform float uSharp;
uniform vec2 uGive;   // how far the nearest thing slides, in the picture
uniform float uStill; // the nearness that stays where it is
uniform vec4 uLamp;   // where (in the window, 0..1), how strong, the canvas's shape
uniform float uHush;  // how far its light keeps off the words (their ground: story.css, .st-ground)
uniform vec4 uPaper;  // colour, how much
uniform float uEdge;  // over how much of its width the picture comes out of the black at its left (0: the window ends before it)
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
  float part = uMix.x;
  if (uMoved > 0.5) {
    vec4 g = textureLod(uMove, s, 0.0);
    s0 += g.xy;
    s1 += g.zw;
    part = textureLod(uN, s, 0.0).a;
  } else hang(s0, s1);
  float y = 0.0;
  vec2 c = vec2(0.0);
  if (uFine.x < 1.0) {
    if (part < 0.998) {
      y = light(uY0, s0, uSize, uSharp);
      c = textureLod(uC0, s0, 0.0).rg;
    } else part = 1.0;
    if (part > 0.002) {
      y = mix(y, light(uY1, s1, uSize, uSharp), part);
      c = mix(c, textureLod(uC1, s1, 0.0).rg, part);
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
    float power = uLamp.z;
    if (uHush > 0.0) power *= 1.0 - uHush * (1.0 - smoothstep(0.42, 1.0, length((q - vec2(0.05, 0.26)) / vec2(0.48, 0.54))));
    vec2 r = (q - uLamp.xy) * vec2(uLamp.w, 1.0) / 0.18;
${lit ? "    vec3 truly = lamplit(a, s, length(r) * 0.18, power);" : ""}
    float f = exp(-0.75 * dot(r, r)) + 0.16 * exp(-0.11 * dot(r, r));
    vec3 g = textureLod(uN, s, 0.0).rgb;
    float near = mix(0.75, 1.0, smoothstep(0.03, 0.4, g.r));
    // (Which way things face is only guessed at here, out of the small picture of how near they are: so it says little, or
    // the heap would shimmer as the camera goes by.)
    vec3 face = normalize(vec3((0.5 - g.gb) * 2.5, 1.0));
    vec3 to = normalize(vec3(-r * 0.75, 1.0));
    float lit = mix(1.0, clamp(dot(face, to) * 1.25, 0.0, 1.5), 0.3);
    vec3 l = a * a;
    float bright = dot(l, LUMA);
    float k = power * f * near * lit / (1.0 + 5.0 * bright);
    l *= 1.0 + k * vec3(2.4, 2.0, 1.5);
    vec3 more = sqrt(l / (1.0 + max(0.0, dot(l, LUMA) - bright) * 0.35));
${lit ? "    // (Something of the simple light stays under the true one: so it is felt at the pointer wherever that is, over the far wall too.)\n    more = a + (more - a) * (1.0 - 0.15 * uTrue.w) + (truly - a) * uTrue.w;" : ""}
    // (And never more than so much on top of what the film shows there, come to softly: a light that is felt at once, and never glares.)
    more = max(more - a, 0.0);
    float much = max(more.r, max(more.g, more.b)) / 0.3 + 1e-4;
    a += more * (1.0 - exp(-much)) / much;
  }

  if (uEdge > 0.0) a = mix(vec3(5.0, 5.0, 7.0) / 255.0, a, smoothstep(0.0, uEdge, s.x));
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
  // (However much light there is, a mote is never a spark.)
  vTint /= 1.0 + max(vTint.r, max(vTint.g, vTint.b)) / 0.2;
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
