import * as THREE from "three";
import { AIR_FN, LIGHT, POOL_FN } from "./atmos";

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

export { LIGHT };

// A light found dark at a pixel is skipped there (three shades every light everywhere).
if (!THREE.ShaderChunk.lights_fragment_begin.includes("if ( directLight.visible ) RE_Direct")) {
  THREE.ShaderChunk.lights_fragment_begin = THREE.ShaderChunk.lights_fragment_begin.replace(/(\t+)RE_Direct\( directLight/g, "$1if ( directLight.visible ) RE_Direct( directLight");
}
// (And a face turned away from the light needs neither the lamps nor the shadow map.)
const LIGHTS = THREE.ShaderChunk.lights_fragment_begin.replace("getShadow( directionalShadowMap", "soften( directionalShadowMap").replace("getDirectionalLightInfo( directionalLight, directLight );", "getDirectionalLightInfo( directionalLight, directLight );\n\t\tdirectLight.visible = dot( geometryNormal, directLight.direction ) > 0.0;\n\t\tif ( directLight.visible ) directLight.color *= poolMask( vWPos );");
if (!LIGHTS.includes("poolMask") || !LIGHTS.includes("soften(")) throw new Error("story: three's light loop has changed (mats.ts)");

/**
 * A shadow's edge, five texels wide and perfectly even (nine taps the card
 * blends itself, weighted so that the steps between texels vanish: Castaño's
 * filter, "Shadow Mapping Summary", 2013). Three's own five are scattered by a
 * noise, and up close its edges looked torn.
 */
const SHADOW = /* glsl */ `
float soften(sampler2DShadow map, vec2 size, float strength, float bias, float radius, vec4 at) {
  vec3 c = at.xyz / at.w;
  c.z += bias;
  if (c.x < 0.0 || c.x > 1.0 || c.y < 0.0 || c.y > 1.0 || c.z > 1.0) return 1.0;
  vec2 uv = c.xy * size;
  vec2 b = floor(uv + 0.5);
  vec2 s = uv + 0.5 - b;
  vec2 inv = 1.0 / size;
  b = (b - 0.5) * inv;
  vec2 w0 = 4.0 - 3.0 * s, w2 = 1.0 + 3.0 * s;
  vec2 o0 = b + ((3.0 - 2.0 * s) / w0 - 2.0) * inv, o1 = b + ((3.0 + s) / 7.0) * inv, o2 = b + (s / w2 + 2.0) * inv;
  float sum = w0.y * (w0.x * texture(map, vec3(o0.x, o0.y, c.z)) + 7.0 * texture(map, vec3(o1.x, o0.y, c.z)) + w2.x * texture(map, vec3(o2.x, o0.y, c.z)));
  sum += 7.0 * (w0.x * texture(map, vec3(o0.x, o1.y, c.z)) + 7.0 * texture(map, vec3(o1.x, o1.y, c.z)) + w2.x * texture(map, vec3(o2.x, o1.y, c.z)));
  sum += w2.y * (w0.x * texture(map, vec3(o0.x, o2.y, c.z)) + 7.0 * texture(map, vec3(o1.x, o2.y, c.z)) + w2.x * texture(map, vec3(o2.x, o2.y, c.z)));
  return sum / 144.0;
}`;

/** Black enamel and iron are read by what they reflect: a coat of lacquer over the dark ones (night's lamps and windows, a good deal stronger than bare paint would give them). */
export const LACQUER = /* glsl */ `
{
  float deep = 1.0 - smoothstep(0.03, 0.22, max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b)));
  reflectedLight.indirectSpecular *= 1.0 + 3.4 * deep * (1.0 - 0.6 * metalnessFactor) * (1.0 - dayAt(vWPos));
}`;

/** While the day spreads, the room's own light arrives with it. */
const SPREAD = /* glsl */ `
{
  float sp = mix(1.0, 0.05 + 0.95 * dayAt(vWPos), uSpread);
  reflectedLight.indirectDiffuse *= sp * uShade;
  reflectedLight.indirectSpecular *= sp * uShade;
}`;

type Hook = {
  /** Baked occlusion in `aAO` (or, "attr", written to vAO by `vert.begin`). */
  ao?: boolean | "attr";
  uniforms?: Record<string, THREE.IUniform>;
  vert?: { pars?: string; begin?: string; normal?: string; /** Where its shadow is asked for stands this much further off its sides (m). */ off?: string };
  frag?: { pars?: string; color?: string; rough?: string; metal?: string; emissive?: string; lit?: string; end?: string };
  key?: string;
};

/** Give a standard material the factory's light (and what else a part needs). */
export function hook<M extends THREE.MeshStandardMaterial>(m: M, h: Hook = {}): M {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, LIGHT, h.uniforms ?? {});
    s.vertexShader = s.vertexShader
      .replace("#include <common>", `#include <common>\nvarying vec3 vWPos;\n${h.ao === true ? "attribute float aAO;" : ""}\n${h.ao ? "varying float vAO;" : ""}\n${h.vert?.pars ?? ""}`)
      .replace("#include <beginnormal_vertex>", `#include <beginnormal_vertex>\n${h.vert?.normal ?? ""}`)
      .replace("#include <begin_vertex>", `#include <begin_vertex>\n${h.ao === true ? "vAO = aAO;" : ""}\n${h.vert?.begin ?? ""}`)
      .replace("#include <shadowmap_vertex>", h.vert?.off ? THREE.ShaderChunk.shadowmap_vertex.replace("directionalLightShadows[ i ].shadowNormalBias", `(directionalLightShadows[ i ].shadowNormalBias + ${h.vert.off})`) : "#include <shadowmap_vertex>")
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
      .replace("#include <common>", `#include <common>\nvarying vec3 vWPos;\n${POOL_FN}\n${AIR_FN}\n${SHADOW}\n${h.ao ? "varying float vAO;" : ""}\n${h.frag?.pars ?? ""}`)
      .replace("#include <color_fragment>", `#include <color_fragment>\n${h.frag?.color ?? ""}`)
      .replace("#include <roughnessmap_fragment>", `#include <roughnessmap_fragment>\n${h.frag?.rough ?? ""}`)
      .replace("#include <metalnessmap_fragment>", `#include <metalnessmap_fragment>\n${h.frag?.metal ?? ""}`)
      .replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>\n${h.frag?.emissive ?? ""}`)
      .replace("#include <lights_fragment_begin>", LIGHTS)
      .replace(
        "#include <aomap_fragment>",
        h.ao
          ? `#include <aomap_fragment>
${SPREAD}
reflectedLight.indirectDiffuse *= vAO;
reflectedLight.indirectSpecular *= mix(1.0, vAO, 0.7);
reflectedLight.directDiffuse *= mix(1.0, vAO, 0.35);
${h.frag?.lit ?? ""}`
          : `#include <aomap_fragment>\n${SPREAD}\n${h.frag?.lit ?? ""}`
      )
      .replace("#include <opaque_fragment>", `${h.frag?.end ?? ""}
{
  vec4 air = airTo(cameraPosition, vWPos);
  outgoingLight = mix(outgoingLight, air.rgb, air.a);
}
#include <opaque_fragment>`)
      .replace("#include <fog_fragment>", "");
  };
  m.customProgramCacheKey = () => `factory-${h.ao ? 1 : 0}-${h.key ?? ""}`;
  return m;
}

/** Painted, moulded or turned parts: the colour is in the vertices. */
export function part(rough = 0.42, metal = 0, env = 1) {
  return hook(new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, roughness: rough, metalness: metal, envMapIntensity: env }), { ao: true, key: "part", frag: { lit: LACQUER } });
}

/** Light itself (a bulb, a seam): unlit, brighter than the page's white so it blooms. */
export function glow(color: THREE.ColorRepresentation, k = 1) {
  const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k), toneMapped: false });
  m.fog = false;
  return m;
}

/** Alone in the light (the turn): the figure's own key. */
export const KEY = { value: 0 };
/** The figure's skin (figure.ts): plaster. Its lights hold short of white, and its shade stays open (some sky from above, some warmth off the floor), so it is all form. */
export function plasterMat(color: THREE.ColorRepresentation, rough = 0.6) {
  return hook(new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0 }), {
    ao: true,
    key: "plaster",
    uniforms: { uKey: KEY },
    frag: {
      pars: "uniform float uKey;",
      lit: /* glsl */ `{
  reflectedLight.directDiffuse *= 1.0 + 1.6 * uKey;
  float e = max(reflectedLight.directDiffuse.r, 1e-4) / max(diffuseColor.r, 0.02);
  vec3 wn = inverseTransformDirection(normal, viewMatrix);
  float dk = 1.0 - dayAt(vWPos);
  // (By day everything round it is white: it may go nearly as bright.)
  float knee = mix(0.86, 0.4, dk);
  reflectedLight.directDiffuse *= min(1.0, (knee + (e - knee) * 0.26) / max(e, 1e-4));
  vec3 open_ = mix(vec3(0.085, 0.068, 0.052), vec3(0.085, 0.092, 0.11), 0.5 + 0.5 * wn.y) + uKey * 0.16 * (0.6 + 0.4 * wn.z);
  reflectedLight.indirectDiffuse += diffuseColor.rgb * open_ * dk * vAO;
  reflectedLight.directSpecular *= 0.35;
}`,
    },
  });
}

/** What the lens, the occlusion and the reflection skip: glass, light, beams. */
export const SOFT = 1;
export function soft<T extends THREE.Object3D>(o: T): T {
  o.traverse((c) => c.layers.set(SOFT));
  return o;
}
