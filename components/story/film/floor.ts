import * as THREE from "three";
import { hook } from "./mats";
import { rnd } from "./line";
import { settle, smooth } from "./ease";

/**
 * THE FLOOR: slabs a metre and a half square, dark polished stone on one side
 * and pale on the other. It holds a soft reflection of everything that stands
 * on it (the scene drawn once more from below, small, then blurred by its mip
 * chain). At the turn a wave goes out from the owner and every slab lifts,
 * turns over and sits back down: the same floor, the other side.
 *
 * The strip under the line is not here: the machines stand on turntables
 * (stations.ts) that go over with them.
 */

const S = 1.5;
const COLS = 62;
const X0 = -23;
const Z0 = -10.5;
const ROWS = 27;
/** The turntables' strip: |z| under this is theirs. */
export const STRIP = 1.5;
/** The hole in the floor for the wheel's own turntable. */
export const WHEEL_HOLE = { x0: 23.5, x1: 26.5, z0: 1.5, z1: 4.5 };

export class Floor {
  readonly mesh: THREE.InstancedMesh;
  private centres: { x: number; z: number; d: number }[] = [];
  private k = -1;
  readonly u = {
    tMirror: { value: null as THREE.Texture | null },
    uMirrorM: { value: new THREE.Matrix4() },
    uMirror: { value: 1 },
    uTop: { value: new THREE.Color(0.026, 0.027, 0.032) },
    uUnder: { value: new THREE.Color(0.74, 0.735, 0.72) },
  };
  readonly material: THREE.MeshStandardMaterial;

  constructor() {
    const g = new THREE.BoxGeometry(S - 0.012, 0.09, S - 0.012);
    g.translate(0, -0.045, 0);
    g.deleteAttribute("uv");
    this.material = floorMat(this.u);
    for (let r = 0; r < ROWS; r++)
      for (let c = 0; c < COLS; c++) {
        const x = X0 + c * S + S / 2;
        const z = Z0 + r * S + S / 2;
        if (Math.abs(z) < STRIP) continue;
        if (x > WHEEL_HOLE.x0 && x < WHEEL_HOLE.x1 && z > WHEEL_HOLE.z0 && z < WHEEL_HOLE.z1) continue;
        this.centres.push({ x, z, d: Math.hypot(x - 24.4, z - 3) + rnd(r * 91 + c) * 1.8 });
      }
    this.mesh = new THREE.InstancedMesh(g, this.material, this.centres.length);
    this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    // After what stands on it: the floor's shader is the dearest, and most of it is hidden.
    this.mesh.renderOrder = 2;
    this.wave(0);
  }

  /** The turn's wave over the floor, 0 none … 1 every slab over. */
  wave(k: number) {
    if (k === this.k) return;
    this.k = k;
    const m = _m;
    const R = k * 62;
    this.centres.forEach((c, i) => {
      const t = k <= 0 ? 0 : k >= 1 ? 1 : Math.min(1, Math.max(0, (R - c.d) / 11));
      const a = settle(smooth(t), 0.5) * Math.PI;
      const up = Math.sin(Math.min(1, t) * Math.PI) * 0.62;
      _q.setFromAxisAngle(_X, -a);
      // It turns about its own middle (the box hangs from its top face).
      _p.set(0, 0.045, 0).applyQuaternion(_q);
      m.compose(_v.set(c.x - _p.x, up + _p.y - 0.045, c.z - _p.z), _q, _one);
      this.mesh.setMatrixAt(i, m);
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

/** The slabs' and the turntables' material: two faces, and the reflection on whichever is up. */
export function floorMat(u: Floor["u"]) {
  return hook(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.34, metalness: 0, envMapIntensity: 0.8 }), {
    key: "floor",
    uniforms: { ...u },
    vert: { pars: "varying float vTopSide;", begin: "vTopSide = normal.y;" },
    frag: {
      pars: /* glsl */ `
uniform sampler2D tMirror;
uniform mat4 uMirrorM;
uniform float uMirror;
uniform vec3 uTop;
uniform vec3 uUnder;
varying float vTopSide;
float fh(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float fnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(fh(i), fh(i + vec2(1.0, 0.0)), f.x), mix(fh(i + vec2(0.0, 1.0)), fh(i + vec2(1.0, 1.0)), f.x), f.y);
}`,
      color: /* glsl */ `
float pale = step(vTopSide, 0.0);
float mott = fnoise(vWPos.xz * 0.9) * 0.6 + fnoise(vWPos.xz * 3.7 + 7.0) * 0.4;
// Each slab a shade apart, as cut stone is.
float slab = fh(floor((vWPos.xz - vec2(${X0.toFixed(1)}, ${Z0.toFixed(1)})) / ${S.toFixed(1)}));
diffuseColor.rgb = mix(uTop * (0.72 + 0.5 * mott + 0.16 * slab), uUnder * (0.965 + 0.025 * mott + 0.02 * slab), pale);`,
      rough: `roughnessFactor = mix(0.3 + 0.16 * mott, 0.4, pale);`,
      end: /* glsl */ `
{
  vec3 wn = inverseTransformDirection(normal, viewMatrix);
  float flat_ = smoothstep(0.985, 1.0, wn.y);
  if (uMirror > 0.001 && flat_ > 0.0) {
    vec4 muv = uMirrorM * vec4(vWPos, 1.0);
    vec2 uv = muv.xy / muv.w;
    vec3 v = normalize(cameraPosition - vWPos);
    float fres = pow(1.0 - clamp(v.y, 0.0, 1.0), 4.0);
    float lod = mix(1.6 + 1.6 * mott, 2.6, pale);
    vec2 px = exp2(lod) / vec2(textureSize(tMirror, 0));
    vec3 r = textureLod(tMirror, uv, lod).rgb * 0.36;
    r += textureLod(tMirror, uv + px * vec2(0.8, 0.5), lod).rgb * 0.16;
    r += textureLod(tMirror, uv + px * vec2(-0.8, 0.5), lod).rgb * 0.16;
    r += textureLod(tMirror, uv + px * vec2(0.5, -0.9), lod).rgb * 0.16;
    r += textureLod(tMirror, uv + px * vec2(-0.5, -0.9), lod).rgb * 0.16;
    r = clamp(r, 0.0, 24.0);
    float amt = mix(0.14 + 0.62 * fres, 0.05 + 0.4 * fres, pale) * flat_ * uMirror;
    outgoingLight = outgoingLight * (1.0 - amt * 0.7) + r * amt;
  }
}`,
    },
  });
}

const _m = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _p = new THREE.Vector3();
const _v = new THREE.Vector3();
const _one = new THREE.Vector3(1, 1, 1);
const _X = new THREE.Vector3(1, 0, 0);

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
    c.projectionMatrixInverse.copy(cam.projectionMatrixInverse);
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
