import * as THREE from "three";
import { LAMPS } from "./line";

/**
 * THE FACTORY'S MATERIALS AND ITS LIGHT.
 *
 * One shadow-casting light does the work of all the lamps: in the old factory
 * it is masked, in the shader, to a warm pool under each lamp (so eight lamps
 * cost one light and one shadow map, and each can go out on its own); in the
 * new one the mask opens and it is the daylight (uDay). Built things carry
 * baked occlusion (model.ts `aAO`).
 */

export const COL = {
  paper: new THREE.Color(0xf6f5f2),
  ink: new THREE.Color(0x0a0b10),
  indigo: new THREE.Color(0x5b3df0),
  amber: new THREE.Color(0xff9a3d),
  tungsten: new THREE.Color(1.0, 0.7, 0.42),
};

/** Colours for parts (linear, as vertex colours). */
export const P: Record<string, [number, number, number]> = {
  enamel: [0.03, 0.075, 0.066],
  enamelHi: [0.05, 0.118, 0.102],
  oxblood: [0.21, 0.03, 0.024],
  cream: [0.72, 0.64, 0.5],
  iron: [0.028, 0.029, 0.033],
  rubber: [0.018, 0.018, 0.02],
  brass: [0.78, 0.52, 0.22],
  steel: [0.5, 0.51, 0.53],
  wood: [0.3, 0.13, 0.05],
  porcelain: [0.84, 0.835, 0.82],
  alu: [0.72, 0.725, 0.74],
  shade: [0.6, 0.598, 0.59],
  indigo: [0.105, 0.047, 0.871],
  inkpart: [0.02, 0.021, 0.026],
};

/** Shared by every material (and written once a frame by the world). */
export const LIGHT = {
  uDay: { value: 0 },
  /** The turn's daylight spreads over the floor from the owner: how far it has got (m), and whether it is on its way (1) or done (0). */
  uDayR: { value: 0 },
  uSpread: { value: 0 },
  uPools: { value: LAMPS.map((l) => new THREE.Vector4(l.x, l.z, l.r, 0)) },
  uFill: { value: 0 },
  /** The way to the sun: its light comes in through the roof (a sawtooth's long windows), so it lies in slanted panes. */
  uSunDir: { value: new THREE.Vector3(-0.46, 0.78, 0.41) },
};

const POOL_GLSL = /* glsl */ `
uniform float uDay;
uniform float uDayR;
uniform float uSpread;
uniform float uFill;
uniform vec3 uSunDir;
uniform vec4 uPools[${LAMPS.length}];
varying vec3 vWPos;
float dayAt(vec3 w) {
  float d = length(w.xz - vec2(24.4, 3.0)) + w.y * 0.5;
  return mix(uDay, smoothstep(0.0, 1.0, (uDayR - d) / 8.0), uSpread);
}
/** Is the sun on this point? Follow its light back up to the roof and see if there is glass there. */
float windowAt(vec3 w) {
  float up = 21.0 - w.y;
  vec2 q = w.xz + uSunDir.xz * (up / max(uSunDir.y, 0.2));
  float soft_ = 0.16 + 0.022 * up;
  float sx = abs(fract(q.x / 8.0 + 0.56) - 0.5) * 8.0;
  float m = 1.0 - smoothstep(2.35 - soft_, 2.35 + soft_, sx);
  // The glazing bars: one down the middle, one every couple of metres.
  float bar = min(abs(sx), (0.5 - abs(fract(q.y / 2.4) - 0.5)) * 2.4);
  m *= 0.5 + 0.5 * smoothstep(0.0, 0.1 + soft_, bar);
  // Thin cloud: no two panes quite as bright.
  m *= 0.86 + 0.14 * sin(q.x * 0.31 + sin(q.y * 0.17) * 1.3);
  return 0.2 + 1.0 * m;
}
float poolMask(vec3 w) {
  // (By day the lamps are out, by night there is no window: only one of the two is worked out, but in the turn.)
  float d = dayAt(w);
  if (d >= 1.0) return windowAt(w);
  float m = uFill;
  // A lamp's cone is narrower near the lamp: the pool widens to the floor.
  float up = clamp(w.y / 5.0, 0.0, 1.0);
  for (int i = 0; i < ${LAMPS.length}; i++) {
    if (uPools[i].w <= 0.0) continue;
    vec2 p = w.xz - uPools[i].xy;
    float r = uPools[i].z * (1.12 - 0.62 * up);
    float q = dot(p, p) / (r * r);
    m += uPools[i].w * (exp(-q * 1.5) * 0.92 + 0.08 * exp(-q * 0.28));
  }
  if (d <= 0.0) return min(m, 1.6);
  return mix(min(m, 1.6), windowAt(w), d);
}
`;

// A light found dark at a pixel is skipped there (three shades every light everywhere).
if (!THREE.ShaderChunk.lights_fragment_begin.includes("if ( directLight.visible ) RE_Direct")) {
  THREE.ShaderChunk.lights_fragment_begin = THREE.ShaderChunk.lights_fragment_begin.replace(/(\t+)RE_Direct\( directLight/g, "$1if ( directLight.visible ) RE_Direct( directLight");
}
// (And a face turned away from the light needs neither the lamps nor the shadow map.)
const LIGHTS = THREE.ShaderChunk.lights_fragment_begin.replace("getDirectionalLightInfo( directionalLight, directLight );", "getDirectionalLightInfo( directionalLight, directLight );\n\t\tdirectLight.visible = dot( geometryNormal, directLight.direction ) > 0.0;\n\t\tif ( directLight.visible ) directLight.color *= poolMask( vWPos );");
if (!LIGHTS.includes("poolMask")) throw new Error("story: three's light loop has changed (mats.ts)");

/** While the day spreads, the room's own light arrives with it. */
const SPREAD = /* glsl */ `
{
  float sp = mix(1.0, 0.05 + 0.95 * dayAt(vWPos), uSpread);
  reflectedLight.indirectDiffuse *= sp;
  reflectedLight.indirectSpecular *= sp;
}`;

type Hook = {
  /** Baked occlusion in `aAO`. */
  ao?: boolean;
  uniforms?: Record<string, THREE.IUniform>;
  vert?: { pars?: string; begin?: string; normal?: string };
  frag?: { pars?: string; color?: string; rough?: string; emissive?: string; lit?: string; end?: string };
  key?: string;
};

/** Give a standard material the factory's light (and what else a part needs). */
export function hook<M extends THREE.MeshStandardMaterial>(m: M, h: Hook = {}): M {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, LIGHT, h.uniforms ?? {});
    s.vertexShader = s.vertexShader
      .replace("#include <common>", `#include <common>\nvarying vec3 vWPos;\n${h.ao ? "attribute float aAO;\nvarying float vAO;" : ""}\n${h.vert?.pars ?? ""}`)
      .replace("#include <beginnormal_vertex>", `#include <beginnormal_vertex>\n${h.vert?.normal ?? ""}`)
      .replace("#include <begin_vertex>", `#include <begin_vertex>\n${h.ao ? "vAO = aAO;" : ""}\n${h.vert?.begin ?? ""}`)
      .replace(
        "#include <project_vertex>",
        `#include <project_vertex>
{
  vec4 wp4 = vec4(transformed, 1.0);
  #ifdef USE_INSTANCING
    wp4 = instanceMatrix * wp4;
  #endif
  vWPos = (modelMatrix * wp4).xyz;
}`
      );
    s.fragmentShader = s.fragmentShader
      .replace("#include <common>", `#include <common>\n${POOL_GLSL}\n${h.ao ? "varying float vAO;" : ""}\n${h.frag?.pars ?? ""}`)
      .replace("#include <color_fragment>", `#include <color_fragment>\n${h.frag?.color ?? ""}`)
      .replace("#include <roughnessmap_fragment>", `#include <roughnessmap_fragment>\n${h.frag?.rough ?? ""}`)
      .replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>\n${h.frag?.emissive ?? ""}`)
      .replace("#include <lights_fragment_begin>", LIGHTS)
      .replace(
        "#include <aomap_fragment>",
        h.ao
          ? `#include <aomap_fragment>
${SPREAD}
reflectedLight.indirectDiffuse *= vAO;
reflectedLight.indirectSpecular *= mix(1.0, vAO, 0.7);
reflectedLight.directDiffuse *= mix(1.0, vAO, 0.35);`
          : `#include <aomap_fragment>\n${SPREAD}\n${h.frag?.lit ?? ""}`
      )
      .replace("#include <opaque_fragment>", `${h.frag?.end ?? ""}\n#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => `factory-${h.ao ? 1 : 0}-${h.key ?? ""}`;
  return m;
}

/** Painted, moulded or turned parts: the colour is in the vertices. */
export function part(rough = 0.42, metal = 0, env = 1) {
  return hook(new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, roughness: rough, metalness: metal, envMapIntensity: env }), { ao: true });
}

/** Light itself (a bulb, a seam): unlit, brighter than the page's white so it blooms. */
export function glow(color: THREE.ColorRepresentation, k = 1) {
  const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k), toneMapped: false });
  m.fog = false;
  return m;
}

/** The figure's skin (figure.ts): a soft satin. */
export function satinMat(color: THREE.ColorRepresentation, rough = 0.5, metal = 0) {
  return hook(new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal }), { ao: true });
}

/** Clear glass: hardly there face on, bright at the edges (its reflections carry it). */
export function glassMat(tint: THREE.ColorRepresentation = 0xffffff, opacity = 0.1) {
  const m = hook(new THREE.MeshStandardMaterial({ color: tint, roughness: 0.05, metalness: 0, transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide, envMapIntensity: 1.4 }), {
    key: "glass",
    frag: {
      end: /* glsl */ `
{
  float f = pow(clamp(1.0 - abs(dot(normalize(vViewPosition), normal)), 0.0, 1.0), 3.0);
  diffuseColor.a = clamp(diffuseColor.a + f * 0.42, 0.0, 0.85);
}`,
    },
  });
  return m;
}

/** What the lens, the occlusion and the reflection skip: glass, light, beams. */
export const SOFT = 1;
export function soft<T extends THREE.Object3D>(o: T): T {
  o.traverse((c) => c.layers.set(SOFT));
  return o;
}
