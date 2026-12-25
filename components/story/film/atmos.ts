import * as THREE from "three";
import { LAMPS, LAMP_Y } from "./line";

/**
 * THE AIR AND THE LIGHT IN IT.
 *
 * The hall is never empty: mist lies on the sea of tiles and thins as it
 * rises, so everything far off is drawn in tone, and nothing falls into plain
 * black. Every surface takes the air between it and the lens (airOver), and a
 * last pass (post.ts) walks the view through the same lamps, windows and
 * shadows, so light stands in the air where it really falls.
 */

/** Shared by every material (and written once a frame by the world). */
export const LIGHT = {
  uDay: { value: 0 },
  /** The turn's daylight spreads over the floor from the owner: how far it has got (m), and whether it is on its way (1) or done (0). */
  uDayR: { value: 0 },
  uSpread: { value: 0 },
  uPools: { value: LAMPS.map((l) => new THREE.Vector4(l.x, l.z, l.r, 0)) },
  uFill: { value: 0 },
  /** The shade's own colour by day: neutral, and cool against a low sun. */
  uShade: { value: new THREE.Color(1, 1, 1) },
  /** The way to the sun: its light comes in through the roof (a sawtooth's long windows), so it lies in slanted panes. */
  uSunDir: { value: new THREE.Vector3(-0.46, 0.78, 0.41) },
  /** The air: mist at the floor, how fast it thins (1/m), its floor (y), haze everywhere. */
  uAir: { value: new THREE.Vector4(0.03, 0.2, -1, 0.003) },
  /** Its colour low and high, and the light behind it. */
  uAirLo: { value: new THREE.Color(0.02, 0.024, 0.032) },
  uAirHi: { value: new THREE.Color(0.006, 0.007, 0.01) },
  uAirGlow: { value: new THREE.Color(0.03, 0.036, 0.05) },
};

/** How much of the light reaches a point: a pool under each lamp by night, the roof's windows by day. */
export const POOL_FN = /* glsl */ `
uniform float uDay;
uniform float uDayR;
uniform float uSpread;
uniform float uFill;
uniform vec3 uShade;
uniform vec3 uSunDir;
uniform vec4 uPools[${LAMPS.length}];
float dayAt(vec3 w) {
  float d = length(w.xz - vec2(24.4, 3.0)) + w.y * 0.5;
  return mix(uDay, smoothstep(0.0, 1.0, (uDayR - d) / 8.0), uSpread);
}
/** Is the sun on this point? Follow its light back up to the roof and see if there is glass there. */
float windowAt(vec3 w) {
  float up = 30.0 - w.y;
  vec2 q = w.xz + uSunDir.xz * (up / max(uSunDir.y, 0.2));
  float soft_ = 0.3 + 0.03 * up;
  float sx = abs(fract(q.x / 12.0 + 0.36) - 0.5) * 12.0;
  float m = 1.0 - smoothstep(3.9 - soft_, 3.9 + soft_, sx);
  m *= 0.88 + 0.12 * sin(q.x * 0.31 + sin(q.y * 0.17) * 1.3);
  // (The panes lie deep on the wall and the floor; what you are meant to read stays bright in the shade.)
  float read_ = smoothstep(0.5, 1.5, w.y) * smoothstep(-6.5, -4.0, w.z);
  // (And when the sun is low, light and shade part again: it is evening.)
  float low = smoothstep(0.68, 0.5, uSunDir.y);
  return mix(0.34, mix(0.74, 0.46, low), read_) + mix(0.8, mix(0.36, 0.72, low), read_) * m;
}
float lampsAt(vec3 w) {
  float m = 0.0;
  // A cone from the shade's rim down, its edge soft.
  float up = clamp((w.y + 1.0) / ${(LAMP_Y + 1).toFixed(1)}, 0.0, 1.0);
  float over = 1.0 - smoothstep(${(LAMP_Y - 0.25).toFixed(2)}, ${LAMP_Y.toFixed(2)}, w.y);
  for (int i = 0; i < ${LAMPS.length}; i++) {
    if (uPools[i].w <= 0.0) continue;
    vec2 p = w.xz - uPools[i].xy;
    float r = mix(uPools[i].z, 0.62, up);
    float q = dot(p, p) / (r * r);
    m += uPools[i].w * (exp(-q * q * 0.9) * (0.62 + 0.9 * up * up) + 0.07 * exp(-q * 0.22));
  }
  return m * over;
}
float poolMask(vec3 w) {
  // (By day the lamps are out, by night there is no window: only one of the two is worked out, but in the turn.)
  float d = dayAt(w);
  if (d >= 1.0) return windowAt(w);
  float m = min(uFill + lampsAt(w), 2.2);
  if (d <= 0.0) return m;
  return mix(m, windowAt(w), d);
}
`;

export const AIR_FN = /* glsl */ `
uniform vec4 uAir;
uniform vec3 uAirLo;
uniform vec3 uAirHi;
uniform vec3 uAirGlow;
/** The mist between two points: how much, and its colour looking that way. */
vec4 airTo(vec3 eye, vec3 w) {
  vec3 v = w - eye;
  float d = max(length(v), 1e-3);
  vec3 r = v / d;
  float h = exp(-uAir.y * clamp(eye.y - uAir.z, -3.0, 60.0));
  float k = clamp(uAir.y * v.y, -12.0, 40.0);
  float f = abs(k) > 1e-3 ? (1.0 - exp(-k)) / k : 1.0;
  float od = uAir.x * h * f * d + uAir.w * d;
  vec3 c = mix(uAirLo, uAirHi, smoothstep(-0.08, 0.42, r.y));
  // The far end of the hall is a little lit: things stand out against it.
  float g = max(-r.z, 0.0);
  c += uAirGlow * g * g * g * (1.0 - smoothstep(0.0, 0.5, abs(r.y - 0.03)));
  return vec4(c, 1.0 - exp(-max(od, 0.0)));
}
`;

/** Beyond everything: the air itself, all the way (a dome round the lens). */
export function sky(): THREE.Mesh {
  const m = new THREE.Mesh(
    new THREE.SphereGeometry(140, 32, 20),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      toneMapped: false,
      uniforms: LIGHT,
      vertexShader: `varying vec3 vW; void main() { vW = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }`,
      fragmentShader: `${AIR_FN}\nvarying vec3 vW;\nvoid main() { gl_FragColor = vec4(airTo(cameraPosition, vW).rgb, 1.0); }`,
    })
  );
  m.frustumCulled = false;
  m.renderOrder = 6;
  m.layers.set(1);
  return m;
}
