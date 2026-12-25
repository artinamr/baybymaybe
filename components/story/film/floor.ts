import * as THREE from "three";
import { hook } from "./mats";
import { Batch, block } from "./model";
import { P } from "./mats";
import { LAY_AT, PAVE } from "./sea";

/**
 * UNDERFOOT. In the old half a concrete quay with a steel edge carries the
 * line over the sea of tiles, and a square of it stands out for the one who
 * turns the wheel. In the new half the same tiles are the floor, laid side by
 * side as far as you can see: this draws them, once the sea has put them down
 * (sea.ts), and holds a soft reflection of everything that stands on them.
 */

/** How far the quay comes toward us, and the square at the wheel. */
export const QUAY = { x0: -62, x1: 44.35, z0: -1.9, z1: 1.55, h: 2.4 };
export const STEP = { x0: 17.9, x1: 27.1, z1: 4.3 };
/** The slot the great wheel turns in. */
const SLOT = { x1: 24.1, z0: 2.36, z1: 3.08 };

export function quay() {
  const g = new THREE.Group();
  const stone = new Batch();
  const C: [number, number, number] = [0.135, 0.134, 0.131];
  const ao = (p: THREE.Vector3) => (p.y > -0.02 ? 1 : 0.35 + 0.65 * Math.max(0, 1 + p.y / 1.3));
  const w = QUAY.z1 - QUAY.z0;
  const zc = (QUAY.z1 + QUAY.z0) / 2;
  // Cast in lengths, a joint between them.
  const L = 3.72;
  for (let x = QUAY.x1; x > QUAY.x0; x -= L) stone.add(block(L - 0.016, QUAY.h, w, 0.018), new THREE.Matrix4().makeTranslation(x - L / 2, -QUAY.h / 2, zc), ao, C);
  const slab = (x0: number, x1: number, z0: number, z1: number) => stone.add(block(x1 - x0, QUAY.h, z1 - z0, 0.018), new THREE.Matrix4().makeTranslation((x0 + x1) / 2, -QUAY.h / 2, (z0 + z1) / 2), ao, C);
  slab(STEP.x0, SLOT.x1, QUAY.z1 + 0.012, SLOT.z0);
  slab(STEP.x0, SLOT.x1, SLOT.z1, STEP.z1);
  slab(SLOT.x1 + 0.012, STEP.x1, QUAY.z1 + 0.012, STEP.z1);
  const m = new THREE.Mesh(stone.build(), concrete());
  m.castShadow = m.receiveShadow = true;
  g.add(m);
  const steel = new Batch();
  const edge = (x0: number, x1: number, z: number) => steel.add(block(x1 - x0, 0.1, 0.035, 0.006), new THREE.Matrix4().makeTranslation((x0 + x1) / 2, -0.055, z + 0.008), 0.9, P.steel);
  edge(QUAY.x0, STEP.x0, QUAY.z1);
  edge(STEP.x1, QUAY.x1, QUAY.z1);
  edge(STEP.x0, STEP.x1, STEP.z1);
  const s = new THREE.Mesh(steel.build(), hook(new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, roughness: 0.42, metalness: 1 }), { ao: true }));
  s.receiveShadow = true;
  g.add(s);
  return g;
}

/** Concrete: board marks along it, a little water-stained, worn smooth where feet go. */
function concrete() {
  return hook(new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, roughness: 0.78, metalness: 0, envMapIntensity: 0.9 }), {
    ao: true,
    key: "concrete",
    vert: { pars: "varying vec3 vNrm;", begin: "vNrm = normal;" },
    frag: {
      pars: /* glsl */ `
varying vec3 vNrm;
float fh(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float fnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(fh(i), fh(i + vec2(1.0, 0.0)), f.x), mix(fh(i + vec2(0.0, 1.0)), fh(i + vec2(1.0, 1.0)), f.x), f.y);
}
float cMott, cWet;`,
      color: /* glsl */ `
{
  vec2 q = vNrm.y > 0.5 ? vWPos.xz : vec2(vWPos.x, vWPos.y);
  cMott = fnoise(q * 1.1) * 0.5 + fnoise(q * 4.3 + 7.0) * 0.3 + fnoise(q * 17.0) * 0.2;
  cWet = smoothstep(0.5, 0.72, fnoise(q * 0.42 + 3.0) * 0.7 + fnoise(q * 1.7) * 0.3);
  float pore = smoothstep(0.83, 0.93, fnoise(q * 34.0)) * smoothstep(0.012, 0.003, fwidth(q.x));
  float slab = fh(vec2(floor((vWPos.x - ${QUAY.x1.toFixed(2)}) / 3.72), 3.0));
  diffuseColor.rgb *= (0.62 + 0.7 * cMott) * (0.9 + 0.2 * slab) * (1.0 - 0.36 * cWet) * (1.0 - 0.45 * pore);
  // Boards, on its sides.
  if (vNrm.y < 0.5) { float b = vWPos.y / 0.3; float w = fwidth(b); diffuseColor.rgb *= 1.0 - 0.4 * (1.0 - smoothstep(0.02, 0.05 + w, abs(fract(b) - 0.5))) * clamp(1.0 - w * 2.0, 0.0, 1.0); }
}`,
      rough: `roughnessFactor = mix(0.82 - 0.22 * cMott, 0.24, cWet * step(0.5, vNrm.y));`,
    },
  });
}

/** The new floor: the tiles, laid. */
export class Floor {
  readonly mesh: THREE.Mesh;
  readonly u = {
    tMirror: { value: null as THREE.Texture | null },
    uMirrorM: { value: new THREE.Matrix4() },
    uMirror: { value: 1 },
    /** How far out it is down (m from the owner). */
    uLaid: { value: 0 },
  };
  constructor() {
    const g = new THREE.PlaneGeometry(260, 150);
    g.rotateX(-Math.PI / 2);
    g.translate(24.4, -0.002, 0);
    g.deleteAttribute("uv");
    this.mesh = new THREE.Mesh(g, this.mat());
    this.mesh.receiveShadow = true;
    this.mesh.renderOrder = 2;
  }
  private mat() {
    return hook(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.42, metalness: 0, envMapIntensity: 0.9 }), {
      key: "pave",
      uniforms: this.u,
      frag: {
        pars: /* glsl */ `
uniform sampler2D tMirror;
uniform mat4 uMirrorM;
uniform float uMirror;
uniform float uLaid;
float fh(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float paveJ;
${LAY_AT}`,
        color: /* glsl */ `
{
  vec2 q = (vWPos.xz - vec2(${PAVE.x0.toFixed(3)}, ${PAVE.z0.toFixed(3)})) / vec2(${PAVE.w}, ${PAVE.h});
  vec2 cell = floor(q);
  vec2 cw = ${PAVE.z0.toFixed(3)} + vec2(0.0);
  vec2 mid = vec2(${PAVE.x0.toFixed(3)}, ${PAVE.z0.toFixed(3)}) + (cell + 0.5) * vec2(${PAVE.w}, ${PAVE.h});
  if (uLaid - layAt(length(mid - vec2(24.4, 3.0))) < 16.2) discard;
  // The joints, as wide as the gap between two tiles; past a few pixels a tile they are only a tone.
  vec2 f = abs(fract(q) - 0.5) * vec2(${PAVE.w}, ${PAVE.h});
  vec2 w = max(fwidth(vWPos.xz), vec2(1e-5));
  vec2 half_ = vec2(0.32, 0.22);
  vec2 e = smoothstep(half_ - w * 0.75, half_ + w * 0.75, f);
  vec2 fade = clamp(1.25 - w * 9.0, 0.0, 1.0);
  paveJ = max(e.x * fade.x, e.y * fade.y);
  paveJ = max(paveJ, 0.05 * (1.0 - fade.y));
  float t = fh(cell);
  diffuseColor.rgb = vec3(0.76, 0.755, 0.745) * (0.965 + 0.05 * t) * (1.0 - 0.62 * paveJ);
}`,
        rough: `roughnessFactor = 0.36 + 0.4 * paveJ;`,
        end: /* glsl */ `
if (uMirror > 0.001) {
  vec4 muv = uMirrorM * vec4(vWPos, 1.0);
  vec2 uv = muv.xy / muv.w;
  vec3 v = normalize(cameraPosition - vWPos);
  float fres = 0.05 + 0.95 * pow(1.0 - clamp(v.y, 0.0, 1.0), 4.0);
  // Each tile lies a hair off level, so the picture in the floor breaks at the joints.
  vec2 cellq = floor((vWPos.xz - vec2(${PAVE.x0.toFixed(3)}, ${PAVE.z0.toFixed(3)})) / vec2(${PAVE.w}, ${PAVE.h}));
  uv += (vec2(fh(cellq + 2.0), fh(cellq + 9.0)) - 0.5) * 0.006;
  float lod = 2.0;
  vec2 px = exp2(lod) / vec2(textureSize(tMirror, 0));
  vec3 r = textureLod(tMirror, uv, lod).rgb * 0.36;
  r += textureLod(tMirror, uv + px * vec2(0.8, 0.5), lod).rgb * 0.16;
  r += textureLod(tMirror, uv + px * vec2(-0.8, 0.5), lod).rgb * 0.16;
  r += textureLod(tMirror, uv + px * vec2(0.5, -0.9), lod).rgb * 0.16;
  r += textureLod(tMirror, uv + px * vec2(-0.5, -0.9), lod).rgb * 0.16;
  r = clamp(r, 0.0, 24.0);
  float amt = min(0.72, 0.07 + 0.62 * fres) * uMirror * (1.0 - 0.8 * paveJ);
  outgoingLight = outgoingLight * (1.0 - amt * 0.82) + r * amt;
}`,
      },
    });
  }
}

const _p = new THREE.Vector3();
const _v = new THREE.Vector3();
/** The reflection: the scene from under the floor, a fraction of the frame's size. */
export class Mirror {
  readonly rt: THREE.WebGLRenderTarget;
  readonly cam = new THREE.PerspectiveCamera();
  constructor(private scale: number) {
    this.rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true });
    this.cam.layers.enableAll();
  }
  setSize(w: number, h: number) {
    this.rt.setSize(Math.max(8, Math.round(w * this.scale)), Math.max(8, Math.round(h * this.scale)));
  }
  /** Draw it for this camera, looking at `at`; writes the floor's matrix. */
  render(r: THREE.WebGLRenderer, scene: THREE.Scene, cam: THREE.PerspectiveCamera, out: THREE.Matrix4) {
    const c = this.cam;
    c.near = cam.near;
    c.far = cam.far;
    _v.setFromMatrixPosition(cam.matrixWorld);
    c.position.set(_v.x, -_v.y, _v.z);
    // Look along the mirrored way, its own up mirrored (three's Reflector does the same).
    _p.set(0, 0, -1).transformDirection(cam.matrixWorld);
    const up = new THREE.Vector3(0, 1, 0).transformDirection(cam.matrixWorld);
    c.up.set(up.x, -up.y, up.z).negate().multiplyScalar(-1);
    c.lookAt(_v.x + _p.x, -_v.y - _p.y, _v.z + _p.z);
    c.updateMatrixWorld(true);
    c.projectionMatrix.copy(cam.projectionMatrix);
    // The mirrored picture is flipped left to right: the principal point's shift with it.
    c.projectionMatrix.elements[8] *= -1;
    c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    out.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
    out.multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    r.setRenderTarget(this.rt);
    r.clear();
    r.render(scene, c);
    r.setRenderTarget(null);
  }
}
