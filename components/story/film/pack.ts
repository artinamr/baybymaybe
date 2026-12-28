import * as THREE from "three";
import { hook, LACQUER } from "./mats";
import { FIGURE, type FigurePack } from "./figure";


/**
 * THE MACHINES, as they come from Blender (tools/story3d): two small files,
 * gzipped, each a JSON head and its arrays. Every vertex knows which material
 * it is made of and how much light reaches it (the occlusion worked out
 * there), so a whole machine is one draw.
 */

type Head = {
  mats: number[][];
  nodes: Record<string, { lo: number[]; size: number[]; o: number[]; v: number; i: number; w: boolean; p: [number, number]; n: [number, number]; a: [number, number]; m: [number, number]; f: [number, number] }>;
};
type Node = { geo: THREE.BufferGeometry; o: THREE.Vector3 };
const nodes = new Map<string, Node>();
let made: THREE.MeshStandardMaterial | null = null;
const pal = { uPalA: { value: [] as THREE.Vector4[] }, uPalB: { value: [] as THREE.Vector2[] } };

async function open(name: string) {
  const res = await fetch(`${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/story/${name}`);
  if (!res.ok || !res.body) throw new Error(`story: ${name} ${res.status}`);
  const buf = await new Response(res.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const n = new DataView(buf).getUint32(0, true);
  return { head: JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), buf, at: 4 + n };
}
/** Undo the steps: each value was stored as its change from the one before. */
function sum<T extends Uint16Array | Int8Array | Int16Array | Int32Array>(a: T, n: number): T {
  for (let i = 1; i < n; i++) a[i] += a[i - 1];
  return a;
}

let loading: Promise<void> | null = null;
/** Fetch and unpack everything (once). */
export function loadModels(): Promise<void> {
  return (loading ??= Promise.all([open("line.bin"), open("figure.bin")]).then(([line, fig]) => {
    const h = line.head as Head;
    pal.uPalA.value = h.mats.map((m) => new THREE.Vector4(m[0], m[1], m[2], m[3]));
    pal.uPalB.value = h.mats.map((m) => new THREE.Vector2(m[4], m[5]));
    for (const [key, d] of Object.entries(h.nodes)) {
      const pos = new Float32Array(d.v * 3);
      const nrm = new Int8Array(d.v * 4);
      for (let c = 0; c < 3; c++) {
        const p = sum(new Uint16Array(line.buf, line.at + d.p[0] + c * d.v * 2, d.v), d.v);
        const n = sum(new Int8Array(line.buf, line.at + d.n[0] + c * d.v, d.v), d.v);
        const k = d.size[c] / 65535;
        for (let i = 0; i < d.v; i++) {
          pos[i * 3 + c] = d.lo[c] + p[i] * k;
          nrm[i * 4 + c] = n[i];
        }
      }
      const ao = new Uint8Array(line.buf, line.at + d.a[0], d.v);
      const mat = new Uint8Array(line.buf, line.at + d.m[0], d.v);
      const am = new Uint8Array(d.v * 4);
      for (let i = 0; i < d.v; i++) {
        am[i * 4] = mat[i];
        am[i * 4 + 1] = ao[i];
      }
      const f = d.w ? sum(new Int32Array(line.buf, line.at + d.f[0], d.i), d.i) : sum(new Int16Array(line.buf, line.at + d.f[0], d.i), d.i);
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
      g.setAttribute("normal", new THREE.BufferAttribute(nrm, 4, true));
      g.setAttribute("aMat", new THREE.BufferAttribute(am, 4, false));
      g.setIndex(new THREE.BufferAttribute(d.w ? new Uint32Array(f) : new Uint16Array(f), 1));
      g.computeBoundingSphere();
      nodes.set(key, { geo: g, o: new THREE.Vector3(...(d.o as [number, number, number])) });
    }
    const F = fig.head;
    const at = (r: [number, number], T: Uint16ArrayConstructor | Int8ArrayConstructor | Uint8ArrayConstructor) => new T(fig.buf, fig.at + r[0], r[1]);
    const scale = (q: Uint16Array, n: number) => {
      const o = new Float32Array(n * 3);
      for (let c = 0; c < 3; c++) for (let i = 0; i < n; i++) o[i * 3 + c] = F.lo[c] + (q[c * n + i] / 65535) * F.size[c];
      return o;
    };
    const dirs = (q: Int8Array, n: number) => {
      const o = new Float32Array(n * 3);
      for (let c = 0; c < 3; c++) for (let i = 0; i < n; i++) o[i * 3 + c] = q[c * n + i] / 127;
      return o;
    };
    const nG = F.gi[1];
    const p: FigurePack = {
      joints: Object.fromEntries(Object.entries(F.joints as Record<string, [number, number, number]>).map(([k, v]) => [k, new THREE.Vector3(...v)])),
      bones: F.bones,
      pos: scale(at(F.p, Uint16Array) as Uint16Array, F.v),
      nrm: dirs(at(F.n, Int8Array) as Int8Array, F.v),
      ao: new Float32Array(at(F.a, Uint8Array)).map((v) => v / 255),
      bi: at(F.bi, Uint8Array) as Uint8Array,
      bw: new Float32Array(at(F.bw, Uint8Array)).map((v) => v / 255),
      grip: { i: at(F.gi, Uint16Array) as Uint16Array, pos: scale(at(F.gp, Uint16Array) as Uint16Array, nG), nrm: dirs(at(F.gn, Int8Array) as Int8Array, nG) },
      index: new Uint16Array(at(F.f, Uint16Array)),
    };
    FIGURE.pack = p;
  }));
}

/** Everything the machines are made of, in one material: enamel, iron, brass, glass, white glaze. */
const build = (key: string, uniforms: Record<string, THREE.IUniform>, extra: { pars?: string; emissive?: string } = {}) =>
  hook(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.4, metalness: 0 }), {
    key,
    ao: "attr",
    uniforms: { ...pal, ...uniforms },
    vert: { pars: "attribute vec4 aMat;\nflat varying int vM;\nvarying vec3 vLoc;", begin: "vM = int(aMat.x + 0.5);\nvAO = aMat.y / 63.0;\nvLoc = position;" },
    frag: {
      pars: /* glsl */ `
uniform vec4 uPalA[15];
uniform vec2 uPalB[15];
flat varying int vM;
varying vec3 vLoc;
float hh(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float hn(vec3 p) {
  vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hh(i), hh(i + vec3(1, 0, 0)), f.x), mix(hh(i + vec3(0, 1, 0)), hh(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(hh(i + vec3(0, 0, 1)), hh(i + vec3(1, 0, 1)), f.x), mix(hh(i + vec3(0, 1, 1)), hh(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float hWorn, hUse;
${extra.pars ?? ""}`,
      color: /* glsl */ `
vec4 hA = uPalA[vM / 2];
vec2 hB = uPalB[vM / 2];
{
  float a = hn(vLoc * 3.1 + 5.0), b = hn(vLoc * 23.0);
  // Handled where hands go, dull where they do not.
  hUse = a * 0.65 + b * 0.35;
  hWorn = (vM & 1) == 1 ? smoothstep(0.42, 0.7, hUse + 0.12 * hn(vLoc * 90.0)) * hB.y : 0.0;
  diffuseColor.rgb = mix(hA.rgb, vec3(0.42, 0.41, 0.4), hWorn);
}`,
      rough: `roughnessFactor = clamp(mix(hA.a * (0.82 + 0.42 * hUse), 0.34, hWorn), 0.05, 1.0);`,
      metal: `metalnessFactor = max(hB.x, hWorn);`,
      emissive: extra.emissive,
      lit: LACQUER,
    },
  });
export const hero = () => (made ??= build("hero", {}));
/** The same, with a light inside it (the bubbles: they still answer when the hall is dark). */
export const LIT = { uLit: { value: 0 } };
let madeLit: THREE.MeshStandardMaterial | null = null;
export const lit = () => (madeLit ??= build("hero-lit", LIT, { pars: "uniform float uLit;", emissive: "totalEmissiveRadiance += vec3(0.93, 0.93, 1.0) * uLit;" }));

/** A machine (or one of its moving parts), placed where it was built. */
export function machine(key: string, shadow = true): THREE.Mesh {
  const n = nodes.get(key.includes("/") ? key : `${key}/main`);
  if (!n) throw new Error(`story: no model ${key}`);
  const m = new THREE.Mesh(n.geo, hero());
  m.position.copy(n.o);
  m.castShadow = shadow;
  m.receiveShadow = true;
  return m;
}
