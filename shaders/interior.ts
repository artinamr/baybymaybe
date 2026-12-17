import * as THREE from "three";

/**
 * INSIDE THE STONE (round 31).
 *
 * Once the lens passes through the colossus's glass, the film is drawn by this
 * one full-screen pass: the stone's own hull seen from within, at its real
 * place and size, so the way in and the way out are the same camera move.
 *
 *   · THE WALLS are the stone's sixteen faces. Past the critical angle glass is
 *     a perfect mirror from inside, so every wall carries images of the heart,
 *     and images of those images: a hall of dark mirrors.
 *   · THE HEART is the stone again (the same sixteen planes, small, turning):
 *     dark glass with a light burning in it.
 *   · THE VEINS are the ones the outer faces show, seen from behind.
 *   · DAYLIGHT comes in only where the mark is cut: the girdle, a rhombus of
 *     white light all round, and the seam down the pavilion. The white room is
 *     still out there.
 *
 * Everything is analytic (plane tests, one closed-form integral for the glow):
 * no marching, no texture reads, and no derivatives inside the bounce loop
 * (ANGLE unrolls loops that need them, and compiles for seconds).
 *
 * Output is display (sRGB) colour, premultiplied by uAlpha, like the haze: the
 * lens is shut while this is on, so it lands in the canvas as written.
 */

export type InteriorUniforms = {
  uInvProj: { value: THREE.Matrix4 };
  uCamWorld: { value: THREE.Matrix4 };
  uToStone: { value: THREE.Matrix3 };
  uCamS: { value: THREE.Vector3 };
  uHull: { value: THREE.Vector4[] };
  uHeartC: { value: THREE.Vector3 };
  uHeartS: { value: number };
  uHeartSpin: { value: number };
  uTime: { value: number };
  uEnergy: { value: number };
  uPix: { value: number };
  uPointer: { value: THREE.Vector3 };
  uSeam: { value: number };
  uLook: { value: THREE.Vector4 };
};

const VERT = /* glsl */ `
varying vec2 vNdc;
void main() {
  vNdc = position.xy;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;

const FRAG = /* glsl */ `
precision highp float;
uniform mat4 uInvProj;
uniform mat4 uCamWorld;
uniform mat3 uToStone;
uniform vec3 uCamS;
uniform vec4 uHull[16];
uniform vec3 uHeartC;
uniform float uHeartS;
uniform float uHeartSpin;
uniform float uTime;
uniform float uEnergy;
uniform float uPix;
uniform vec3 uPointer;
uniform float uSeam;
uniform vec4 uLook;
varying vec2 vNdc;

const vec3 INDIGO = vec3(0.104, 0.045, 0.875);
const vec3 DEEP = vec3(0.035, 0.016, 0.34);
const vec3 HOT = vec3(0.147, 0.068, 1.0);
const vec3 DAY = vec3(0.93, 0.94, 1.0);
const float HALF_DIAG = 0.70711;
const float CULET = 1.94;

float iHash(vec3 p) {
  p = fract(p * 0.3183099 + 0.1);
  p *= 17.0;
  return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
vec4 iHash4(vec4 x, vec4 y, vec4 z) {
  x = fract(x * 0.3183099 + 0.1) * 17.0;
  y = fract(y * 0.3183099 + 0.1) * 17.0;
  z = fract(z * 0.3183099 + 0.1) * 17.0;
  return fract(x * y * z * (x + y + z));
}
float iNoise(vec3 x) {
  vec3 i = floor(x);
  vec3 f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  vec4 cx = i.x + vec4(0.0, 1.0, 0.0, 1.0);
  vec4 cy = i.y + vec4(0.0, 0.0, 1.0, 1.0);
  vec4 h = mix(iHash4(cx, cy, vec4(i.z)), iHash4(cx, cy, vec4(i.z + 1.0)), f.z);
  vec2 hy = mix(h.xz, h.yw, f.x);
  return mix(hy.x, hy.y, f.y);
}

/* The outer faces' vein field (shaders/obsidian.ts obsVeinField), with the
   pixel footprint handed in instead of taken from derivatives. x: the line,
   y: the light running along it. */
vec2 iVein(vec3 p, float fw) {
  float warp = iNoise(p * vec3(0.8, 0.55, 0.8) + 4.3) * 1.7 + iNoise(p * 1.9 + 1.1) * 0.3;
  float s = dot(p, vec3(0.42, 0.78, 0.2)) * 1.6 + warp;
  float d = abs(fract(s) - 0.5);
  float core = 1.0 - smoothstep(0.0, fw * 1.5, d);
  float halo = exp(-d / max(fw * 7.0, 0.012));
  float dense = 1.0 - smoothstep(0.08, 0.22, fw);
  float mask = smoothstep(0.50, 0.70, iNoise(p * 0.72 + 11.0));
  float along = dot(p, vec3(-0.3, 0.25, 0.92)) * 1.4 + warp * 0.8;
  float body = 0.45 + 0.55 * iNoise(vec3(along * 2.0, s * 0.5, 3.7));
  float run = smoothstep(0.62, 1.0, 0.5 + 0.5 * sin(along * 2.4 - uTime * 0.85));
  float ph = fract(along * 0.35 - uTime * 0.2 + iHash(vec3(floor(s), 2.2, 5.7)));
  float pulse = exp(-(1.0 - ph) * 10.0) * smoothstep(0.0, 0.012, ph);
  float line = mask * body * dense * (core * 0.9 + halo * 0.34);
  return vec2(line * (0.5 + 0.8 * run), line * pulse);
}

/* Where a ray from inside meets the hull. */
float iWall(vec3 ro, vec3 rd, out vec3 n) {
  float t = 1e4;
  n = vec3(0.0, 1.0, 0.0);
  for (int i = 0; i < 16; i++) {
    vec4 pl = uHull[i];
    float dn = dot(rd, pl.xyz);
    if (dn > 1e-5) {
      float ti = max((pl.w - dot(ro, pl.xyz)) / dn, 0.0);
      if (ti < t) {
        t = ti;
        n = pl.xyz;
      }
    }
  }
  return t;
}

/* How far a point on a wall is from the nearest other face (its nearest ridge). */
float iRidge(vec3 q, vec3 n) {
  float m = 1e4;
  for (int i = 0; i < 16; i++) {
    vec4 pl = uHull[i];
    float same = dot(pl.xyz, n);
    if (same < 0.999) m = min(m, (pl.w - dot(q, pl.xyz)) / sqrt(max(1.0 - same * same, 1e-4)));
  }
  return max(m, 0.0);
}

/* The heart: the hull again, small, turning. Returns (enter, exit); n: the
   face it enters by; edge: 0..1 near one of its ridges (fixed pixel width). */
vec2 iHeart(vec3 ro, vec3 rd, out vec3 n, out float edge, float px) {
  float c = cos(uHeartSpin);
  float s = sin(uHeartSpin);
  vec3 o = ro - uHeartC;
  o = vec3(c * o.x - s * o.z, o.y, s * o.x + c * o.z) / uHeartS + vec3(0.0, -0.464, 0.0);
  vec3 d = vec3(c * rd.x - s * rd.z, rd.y, s * rd.x + c * rd.z) / uHeartS;
  float tN = -1e4;
  float tF = 1e4;
  vec3 nn = vec3(0.0, 1.0, 0.0);
  for (int i = 0; i < 16; i++) {
    vec4 pl = uHull[i];
    float dn = dot(d, pl.xyz);
    float num = pl.w - dot(o, pl.xyz);
    if (dn > 1e-6) tF = min(tF, num / dn);
    else if (dn < -1e-6) {
      float ti = num / dn;
      if (ti > tN) {
        tN = ti;
        nn = pl.xyz;
      }
    } else if (num < 0.0) tF = -1e4;
  }
  n = vec3(c * nn.x + s * nn.z, nn.y, -s * nn.x + c * nn.z);
  edge = 0.0;
  if (px > 0.0 && tN < tF && tF > 0.0) {
    // (px: the size of a pixel there, in the heart's own units.)
    vec3 q = o + d * max(tN, 0.0);
    float m = 1e4;
    for (int i = 0; i < 16; i++) {
      vec4 pl = uHull[i];
      float same = dot(pl.xyz, nn);
      if (same < 0.999) m = min(m, (pl.w - dot(q, pl.xyz)) / sqrt(max(1.0 - same * same, 1e-4)));
    }
    edge = exp(-max(m, 0.0) / (1.6 * px));
  }
  return vec2(tN, tF);
}

/* The heart's own look: dark facets that catch the daylight, and the light inside. */
vec3 iHeartColor(vec3 ro, vec3 rd, vec2 t, vec3 n, float beat, float edge) {
  float thick = (t.y - max(t.x, 0.0)) / uHeartS;
  vec3 oc = uHeartC - ro;
  float a = dot(oc, rd);
  float b2 = max(dot(oc, oc) - a * a, 0.0) / (uHeartS * uHeartS);
  // The light is DEEP in it: a tight, hot heart on the axis and a breath of
  // it through the body, more the more glass you look through.
  float body = 1.0 - exp(-thick * 0.9);
  float hot = exp(-b2 * 30.0) + 0.5 * exp(-b2 * 7.0);
  float glow = body * (0.05 + 1.25 * hot) * (0.84 + 0.28 * beat);
  vec3 col = mix(DEEP, mix(INDIGO, HOT, smoothstep(0.45, 1.0, glow)), smoothstep(0.0, 0.5, glow)) * glow * 2.6;
  // Its faces are black glass: a mirror at grazing angles (the light inside
  // gives way to the room), the upper ones catching the daylight from the
  // girdle, each face a different tone.
  float nv = clamp(dot(n, -rd), 0.0, 1.0);
  float fr = pow(1.0 - nv, 4.0);
  col *= 1.0 - 0.8 * fr;
  vec3 r = reflect(rd, n);
  float sky = pow(clamp(r.y * 0.5 + 0.5, 0.0, 1.0), 3.0);
  col += DAY * (0.012 + 0.16 * fr) * (0.25 + sky);
  col += DEEP * 0.22 * (0.5 + 0.5 * dot(n, vec3(0.45, 0.62, 0.64)));
  // …and its edges, fine and bright: what makes a cut stone read as one.
  col += DAY * 0.42 * edge * (0.45 + 0.55 * sky);
  return col;
}

/* The heart's glow hanging in the glass: the closed-form integral of 1 / (b² + t²) along the ray. */
float iHalo(vec3 ro, vec3 rd, float T) {
  vec3 oc = uHeartC - ro;
  float a = dot(oc, rd);
  float b = sqrt(max(dot(oc, oc) - a * a, 0.0) + 0.0006);
  // …kept close: it dies within a few of the heart's own widths (an even
  // glow through the whole frame is a violet fog, not light).
  return (atan((T - a) / b) + atan(a / b)) / b * exp(-b * 9.0);
}

/* Daylight where the mark is cut: the girdle all round, and the seam down the pavilion. */
float iSeams(vec3 q, float dist) {
  float w = clamp(0.009 * dist, 0.0006, 0.0032);
  float g = exp(-abs(q.y - 0.006) / w) + 0.16 * exp(-abs(q.y - 0.006) / (w * 11.0));
  float v = step(q.y, 0.0) * (exp(-abs(q.x) / w) + 0.16 * exp(-abs(q.x) / (w * 11.0)));
  // It gathers and thins along the cut, slowly: a seam, not a drawn stroke.
  float life = 0.62 + 0.38 * iNoise(q * 5.0 + vec3(0.0, uTime * 0.07, 0.0));
  return (g + v * 0.5 * smoothstep(-1.5, -0.05, q.y)) * life;
}

/* Sheets of daylight standing in the glass behind each cut, dying inward. */
float iSheets(vec3 ro, vec3 rd, float T) {
  float s = 0.0;
  if (abs(rd.y) > 1e-4) {
    float tc = (0.006 - ro.y) / rd.y;
    if (tc > 0.0 && tc < T) {
      vec3 q = ro + rd * tc;
      float edge = (abs(q.x) + abs(q.z)) / HALF_DIAG;
      s += smoothstep(0.45, 1.0, edge) * edge / max(abs(rd.y), 0.12);
    }
  }
  if (abs(rd.x) > 1e-4) {
    float tc = -ro.x / rd.x;
    if (tc > 0.0 && tc < T) {
      vec3 q = ro + rd * tc;
      if (q.y < 0.0) {
        float bound = HALF_DIAG * max(1.0 + q.y / CULET, 0.02);
        float edge = abs(q.z) / bound;
        s += 0.7 * smoothstep(0.5, 1.0, edge) * edge / max(abs(rd.x), 0.12);
      }
    }
  }
  return s;
}

/* THE FRACTURES. The stone is forty shards: inside, their joints are planes
   of glass on glass. Face on they are nothing; at a grazing angle each is a
   mirror, and where it throws the heart's light at the lens it shows as a
   sliver of indigo that slides as the camera moves. Seven planes, in patches. */
vec3 iFract(vec3 ro, vec3 rd, float T, float beat) {
  vec3 acc = vec3(0.0);
  for (int i = 0; i < 7; i++) {
    float fi = float(i);
    // Mostly upright (the stone splinters along its height), each its own way.
    float a = fi * 2.399 + 0.7;
    vec3 pn = normalize(vec3(cos(a), 0.34 * sin(fi * 1.7 + 0.4), sin(a)));
    float pw = dot(pn, uHeartC) + 0.11 * sin(fi * 3.1 + 1.0) + 0.05;
    float dn = dot(pn, rd);
    if (abs(dn) < 1e-4) continue;
    float t = (pw - dot(pn, ro)) / dn;
    if (t <= 0.01 || t >= T) continue;
    vec3 q = ro + rd * t;
    // In patches: a fracture runs a way and stops.
    // A fracture runs a way and stops: an angular facet (three straight
    // edges, each plane its own), never a soft blob.
    vec3 ua = normalize(cross(pn, vec3(0.0, 1.0, 0.0)));
    vec3 va = cross(pn, ua);
    vec3 rel = q - uHeartC;
    vec2 p2 = vec2(dot(rel, ua), dot(rel, va)) - vec2(0.16 * sin(fi * 2.1 + 0.3), 0.20 * cos(fi * 1.3));
    float th = fi * 1.31 + 0.4;
    float e1 = (0.10 + 0.07 * fract(fi * 0.37)) - dot(p2, vec2(cos(th), sin(th)));
    float e2 = (0.13 + 0.09 * fract(fi * 0.61)) - dot(p2, vec2(cos(th + 2.25), sin(th + 2.25)));
    float e3 = (0.09 + 0.10 * fract(fi * 0.83)) - dot(p2, vec2(cos(th + 4.05), sin(th + 4.05)));
    float ee = min(e1, min(e2, e3));
    if (ee < 0.0) continue;
    float pw2 = max(uPix * t, 0.0006);
    // (Brightest along one edge, falling away across the facet.)
    float pat = smoothstep(0.0, pw2 * 3.0, ee) * (0.25 + 0.75 * exp(-e1 * 9.0));
    float fr = pow(1.0 - abs(dn), 3.0);
    vec3 r = reflect(rd, pn);
    vec3 oc = uHeartC - q;
    float ra = dot(oc, r);
    float b2 = max(dot(oc, oc) - ra * ra, 0.0) / (uHeartS * uHeartS);
    float gleam = step(0.0, ra) * (exp(-b2 * 0.7) + 0.10 * exp(-b2 * 0.07)) / (1.0 + dot(oc, oc) * 12.0);
    acc += pat * fr * (HOT * gleam * 1.25 * (0.85 + 0.3 * beat) + DEEP * 0.05);
  }
  return acc;
}

void main() {
  vec4 v4 = uInvProj * vec4(vNdc, -1.0, 1.0);
  vec3 rd = normalize(uToStone * (mat3(uCamWorld) * normalize(v4.xyz / v4.w)));
  vec3 ro = uCamS;

  float beat = 0.5 + 0.5 * sin(uTime * 1.15);
  // The glass answers the hand: veins wake where the pointer is.
  float hand = uPointer.z * exp(-dot(vNdc - uPointer.xy, vNdc - uPointer.xy) * 5.0);

  vec3 col = vec3(0.0);
  float att = 1.0;
  float path = 0.0;
  vec3 n;
  vec3 hn;
  for (int k = 0; k < 3; k++) {
    float tW = iWall(ro, rd, n);
    float he;
    vec2 th = iHeart(ro, rd, hn, he, (path + length(uHeartC - ro)) * uPix / uHeartS);
    // (Seen directly, the heart is the real core, drawn over this pass: here
    // it exists only in the mirrors.)
    bool hitHeart = k > 0 && th.x < th.y && th.y > 0.0 && th.x < tW;
    float T = hitHeart ? max(th.x, 0.0) : tW;
    float fade = exp(-(path + T) * uLook.x);
    // The glow in the glass between, and the daylight standing behind the cuts.
    col += att * INDIGO * iHalo(ro, rd, T) * 0.0060 * (0.85 + 0.3 * beat) * uEnergy;
    if (k == 0) {
      col += DAY * iSheets(ro, rd, T) * 0.0035 * uSeam;
      col += iFract(ro, rd, T, beat) * uEnergy;
    }
    if (hitHeart) {
      col += att * fade * iHeartColor(ro, rd, th, hn, beat, he) * mix(0.75, 1.0, uEnergy);
      break;
    }
    vec3 q = ro + rd * tW;
    vec3 ni = -n;
    float cosI = clamp(dot(-rd, ni), 0.0, 1.0);
    float dist = path + tW;
    // --- what the wall itself gives ---
    vec3 e = vec3(0.0);
    if (k == 0) {
      // (On the walls themselves only: their images in the mirrors cost four
      // noises a pixel for a breath of light.)
      float fw = 2.2 * dist * uPix / max(cosI, 0.16);
      vec2 vn = iVein(q, fw);
      e += (INDIGO * vn.x * 1.15 + HOT * vn.y * 3.0) * (1.0 + 2.2 * hand) * uLook.y;
    }
    if (k < 2) {
      // The heart's light on the wall: the faces turned to it, and nearest it.
      vec3 L = uHeartC - q;
      float l2 = dot(L, L);
      float ndl = max(dot(ni, L) / sqrt(l2), 0.0);
      e += INDIGO * ndl * (0.0012 / (0.010 + l2 * (1.0 + 5.0 * l2))) * (0.85 + 0.3 * beat) * uEnergy;
      // Smoke in the glass: obsidian's flow banding, barely there.
      float band = iNoise(q * vec3(2.2, 9.0, 2.2) + 3.0);
      e += vec3(0.002, 0.002, 0.0036) * (0.3 + band) + DEEP * 0.006 * band * band;
      // Ridges: where two faces meet the glass is thin, and takes a little of
      // the heart's colour (never a drawn white line: that is a wireframe).
      float rg = iRidge(q, n);
      e += DEEP * (k == 0 ? 0.06 : 0.02) * exp(-rg / 0.02) * (0.4 + 0.6 * iNoise(q * 3.0 + 7.0));
    }
    // Daylight at the cuts: itself bright, its images in the mirrors faint.
    e += DAY * iSeams(q, dist) * (k == 0 ? 0.5 : k == 1 ? 0.08 : 0.02) * uSeam;
    col += att * fade * e;
    // --- and what it mirrors: total internal reflection past the critical angle ---
    float R = mix(1.0, 0.10, smoothstep(0.62, 0.86, cosI));
    att *= R * uLook.z;
    if (att < 0.02) break;
    path += tW;
    ro = q + ni * 1e-3;
    rd = reflect(rd, ni);
  }

  // A soft knee that keeps the hue: indigo never rolls off toward lavender.
  float m = max(col.r, max(col.g, col.b));
  if (m > 0.7) col *= (0.7 + 0.25 * (1.0 - exp(-(m - 0.7) / 0.25))) / m;
  // A lens: darker toward the corners…
  vec2 vg = vNdc * vec2(0.9, 0.8);
  col *= 1.0 - 0.34 * smoothstep(0.35, 1.5, dot(vg, vg));
  // …and quiet glass behind the words: the left column on a wide screen, the
  // lower part on a phone (uLook.w). The light keeps off the type.
  vec2 sc = vNdc * 0.5 + 0.5;
  float calm = mix(smoothstep(0.12, 0.5, sc.x), smoothstep(0.34, 0.66, sc.y), uLook.w);
  col *= 0.38 + 0.62 * calm;
  col = pow(max(col, 0.0), vec3(1.0 / 2.2));
  // Never a dead black: the night colour of the site, a breath of it.
  col = max(col, vec3(0.026, 0.024, 0.040));
  gl_FragColor = vec4(col, 1.0);
}
`;

export function createInteriorMaterial(hull: THREE.Vector4[]): THREE.ShaderMaterial & { uniforms: InteriorUniforms } {
  const uniforms: InteriorUniforms = {
    uInvProj: { value: new THREE.Matrix4() },
    uCamWorld: { value: new THREE.Matrix4() },
    uToStone: { value: new THREE.Matrix3() },
    uCamS: { value: new THREE.Vector3() },
    uHull: { value: hull },
    uHeartC: { value: new THREE.Vector3(0, -0.464, 0) },
    uHeartS: { value: 0.05 },
    uHeartSpin: { value: 0 },
    uTime: { value: 0 },
    uEnergy: { value: 1 },
    uPix: { value: 0.001 },
    uPointer: { value: new THREE.Vector3() },
    uSeam: { value: 1 },
    // absorption per stone unit · vein strength · mirror tint per bounce · (spare)
    uLook: { value: new THREE.Vector4(0.5, 1, 0.7, 0) },
  };
  const m = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: VERT,
    fragmentShader: FRAG,
    // (Into its own small target: components/stage/Interior.tsx.)
    transparent: false,
    blending: THREE.NoBlending,
    depthTest: false,
    depthWrite: false,
    toneMapped: false,
  });
  return m as THREE.ShaderMaterial & { uniforms: InteriorUniforms };
}

/**
 * The inside, laid over the frame: the small target scaled up, a grain of
 * dither against banding (at the frame's own size, so it stays fine), and the
 * page's premultiplied blend as the lens passes through the glass (uAlpha).
 */
export function createInteriorBlit(map: THREE.Texture): THREE.ShaderMaterial & { uniforms: { tMap: { value: THREE.Texture }; uAlpha: { value: number } } } {
  const uniforms = { tMap: { value: map }, uAlpha: { value: 0 } };
  const m = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: VERT,
    fragmentShader: /* glsl */ `
uniform sampler2D tMap;
uniform float uAlpha;
varying vec2 vNdc;
void main() {
  vec3 col = texture2D(tMap, vNdc * 0.5 + 0.5).rgb;
  col += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  gl_FragColor = vec4(col * uAlpha, uAlpha);
}
`,
    // Opaque-list (so it is drawn between the shards and the heart, by
    // renderOrder), with the page's premultiplied blend.
    transparent: false,
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    blendSrcAlpha: THREE.OneFactor,
    blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
    depthTest: false,
    depthWrite: false,
    toneMapped: false,
  });
  return m as THREE.ShaderMaterial & { uniforms: typeof uniforms };
}

/** One triangle over the whole frame (clip space). */
export function createInteriorGeometry(): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  return g;
}
