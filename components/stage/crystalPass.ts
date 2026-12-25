import * as THREE from "three";
import { CRYSTAL_BASE, CRYSTAL_FINAL, CRYSTAL_VERT } from "@/shaders/crystal";
import { crystal } from "@/lib/crystal";
import { words } from "@/lib/wordPlane";
import { sceneState } from "@/lib/sceneState";
import { perf } from "@/lib/stores";
import { compileFor } from "./compile";

/**
 * THE CLEAR STONE, drawn (shaders/crystal.ts). It is no mesh: every pixel's
 * ray is traced through the stone's eight planes, from the film's own camera
 * and at the real stone's own place, so the two are the same stone in the same
 * outline and one can take over from the other. The Lens calls `draw` in its
 * turn: over the scene while they cross, alone in between.
 */

/** The base picture's size, and the rays an edge pixel gets, by performance tier. */
const SCALE = [0.5, 0.5, 0.42, 0.36];
const RAYS = [4, 3, 3, 2];
const BOUNCES = 6;
/** What the floor gives back of it at its foot, and how fast that goes with height (stone units). */
const MIRROR = [0.22, 1.5];
/** The one stone opens into this many. */
const PETALS = 5;
const TILT = (7 * Math.PI) / 180;

const quad = (mat: THREE.ShaderMaterial) => {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const mesh = new THREE.Mesh(geo, mat);
  mesh.frustumCulled = false;
  const s = new THREE.Scene();
  s.add(mesh);
  return s;
};

const uniforms = () => ({
  uRes: { value: new THREE.Vector2(1, 1) },
  uAspect: { value: 1 },
  uRo: { value: new THREE.Vector3() },
  uCam: { value: new THREE.Matrix3() },
  uW: { value: new THREE.Matrix3() },
  uLens: { value: new THREE.Vector4() },
  uGround: { value: new THREE.Vector4(0, 1, 0, -2) },
  uMirrorK: { value: new THREE.Vector2(0, 1) },
  uInside: { value: 0 },
  uSkin: { value: 1 },
  uClear: { value: new THREE.Vector4(3, 0.45, 5, 0.08) },
  uCore: { value: new THREE.Vector4(0, -0.12, 0, 0) },
  uCoreR: { value: new THREE.Vector4(0.13, 1, 0, 0) },
  uSoft: { value: 0.012 },
  uIn: { value: Array.from({ length: PETALS }, () => new THREE.Vector4(0, 0, 0, 1)) },
  uInR: { value: Array.from({ length: PETALS }, () => new THREE.Matrix3()) },
  uMany: { value: 1 },
  /** One sphere round all of them: centre, radius squared. */
  uInB: { value: new THREE.Vector4(0, 0, 0, 1) },
  uInK: { value: new THREE.Vector4(1, 0, 0, 1) },
  uTR: { value: new THREE.Matrix3() },
  uTT: { value: new THREE.Vector3() },
  uTx: { value: new THREE.Vector4(1, 1, 0, -1) },
  uWordBox: { value: new THREE.Vector4(0, 0, 1, 1) },
  uWord: { value: null as THREE.Texture | null },
  uClaims: { value: null as THREE.Texture | null },
  uDay: { value: 0 },
  uEdge: { value: 0.45 },
  uThread: { value: new THREE.Vector2(0, 0) },
  uCurve: { value: 0.3 },
  uFloor: { value: 1.5 },
  uSheen: { value: 1 },
  uBow: { value: 0.2 },
  uDisp: { value: 0.0115 },
  uAAx: { value: 0.015 },
  uAA: { value: new THREE.Vector4(1, 0.035, 4, 0) },
  uMix: { value: 1 },
  base: { value: null as THREE.Texture | null },
  baseRes: { value: new THREE.Vector2(1, 1) },
});

export class CrystalPass {
  /** Both programs are in and have drawn once. */
  ready = false;
  private built = false;
  private u = uniforms();
  private rt: THREE.WebGLRenderTarget;
  private baseMat: THREE.ShaderMaterial;
  private finalMat: THREE.ShaderMaterial;
  private baseScene: THREE.Scene;
  private finalScene: THREE.Scene;
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private buf = new THREE.Vector2();
  private m = new THREE.Matrix4();
  private m2 = new THREE.Matrix4();
  private ax = new THREE.Vector3();
  /** The middle of each one. */
  private mid = Array.from({ length: PETALS }, () => new THREE.Vector3());
  private rs = new THREE.Matrix3();
  private rw = new THREE.Matrix3();
  private q = new THREE.Quaternion();
  private v = new THREE.Vector3();
  private e = new THREE.Euler(0, 0, 0, "XYZ");

  constructor(private gl: THREE.WebGLRenderer) {
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false });
    this.rt.texture.colorSpace = THREE.NoColorSpace;
    const make = (fragmentShader: string, blend: boolean) =>
      new THREE.ShaderMaterial({
        vertexShader: CRYSTAL_VERT,
        fragmentShader,
        defines: { BOUNCES },
        uniforms: this.u,
        depthTest: false,
        depthWrite: false,
        toneMapped: false,
        ...(blend
          ? {
              transparent: true,
              blending: THREE.CustomBlending,
              blendSrc: THREE.OneFactor,
              blendDst: THREE.OneMinusSrcAlphaFactor,
              blendSrcAlpha: THREE.OneFactor,
              blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
            }
          : { blending: THREE.NoBlending }),
      });
    this.baseMat = make(CRYSTAL_BASE, false);
    this.finalMat = make(CRYSTAL_FINAL, true);
    this.baseScene = quad(this.baseMat);
    this.finalScene = quad(this.finalMat);
  }

  compile(): Promise<void> {
    return Promise.all([
      compileFor(this.gl, this.baseScene, this.cam, this.baseScene, this.rt),
      compileFor(this.gl, this.finalScene, this.cam, this.finalScene),
    ]).then(() => {
      this.built = true;
    });
  }

  dispose() {
    this.rt.dispose();
    this.baseMat.dispose();
    this.finalMat.dispose();
  }

  private size() {
    const { gl, rt, buf } = this;
    gl.getDrawingBufferSize(buf);
    const s = SCALE[Math.min(perf.tier, 3)];
    const w = Math.max(4, Math.round(buf.x * s));
    const h = Math.max(4, Math.round(buf.y * s));
    if (rt.width !== w || rt.height !== h) rt.setSize(w, h);
  }

  /**
   * Each program's FIRST draw can stall whatever it says about being ready
   * (the driver finishes its own copy then), so both draw once, as soon as
   * they are in, one pixel wide and with nothing to show for it.
   */
  warm() {
    if (!this.built || this.ready) return;
    const { gl } = this;
    this.size();
    gl.initRenderTarget(this.rt);
    this.u.uMix.value = 0;
    this.u.base.value = this.rt.texture;
    this.rt.scissorTest = true;
    this.rt.scissor.set(0, 0, 1, 1);
    gl.setRenderTarget(this.rt);
    gl.render(this.baseScene, this.cam);
    this.rt.scissorTest = false;
    this.rt.scissor.set(0, 0, this.rt.width, this.rt.height);
    const auto = gl.autoClear;
    gl.autoClear = false;
    gl.setRenderTarget(null);
    gl.setScissorTest(true);
    gl.setScissor(0, 0, 1, 1);
    gl.render(this.finalScene, this.cam);
    gl.setScissorTest(false);
    gl.autoClear = auto;
    this.ready = true;
  }

  /** `alone`: nothing else is on the canvas this frame. */
  draw(camera: THREE.PerspectiveCamera, alone: boolean) {
    const { gl, u, m, rs, rw, q, v } = this;
    const c = crystal;
    this.size();

    /* ---- the camera, in the stone's own space --------------------------- */
    const stone = sceneState.stone;
    m.copy(stone.matrix).invert();
    u.uRo.value.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(m);
    m.extractRotation(stone.matrix);
    rs.setFromMatrix4(m); // stone → world
    rw.setFromMatrix4(camera.matrixWorld);
    u.uCam.value.copy(rs).transpose().multiply(rw);
    const P = camera.projectionMatrix.elements;
    // (Its principal point slides the picture: a shift in the frame's halves.)
    u.uLens.value.set(1 / P[5], -P[8], -P[9], 0);
    u.uAspect.value = P[5] / P[0];

    /* ---- the studio: hung round the lens, level ------------------------- */
    const e = camera.matrixWorld.elements;
    const az = Math.atan2(e[8], e[10]);
    this.e.set(TILT, 0, 0);
    q.setFromEuler(this.e);
    m.makeRotationFromQuaternion(q);
    u.uW.value.setFromMatrix4(m);
    m.makeRotationY(-az);
    rw.setFromMatrix4(m);
    u.uW.value.multiply(rw).multiply(rs);

    /* ---- the glass and the one stone inside it --------------------------- */
    const out = this.outside(u.uRo.value);
    const s = Math.min(1, Math.max(0, out / 0.6));
    u.uInside.value = out < 0 ? 1 : 0;
    u.uSkin.value = s * s * (3 - 2 * s);
    this.petals();
    u.uInK.value.copy(c.innerK);
    u.uDay.value = c.day;
    u.uEdge.value = 0.45 + 0.55 * c.day;
    u.uCurve.value = 0.3 - 0.12 * c.day;
    u.uFloor.value = 1.5 - 0.8 * c.day;
    u.uSheen.value = c.sheen;
    u.uBow.value = c.bow;
    u.uDisp.value = c.disp;
    u.uAAx.value = 0.015 + 0.025 * c.fast;
    u.uAA.value.set(1, 0.035 + 0.015 * Math.max(c.fast, c.day), Math.max(2, Math.round(RAYS[Math.min(perf.tier, 3)] - c.day - c.fast)), 0);

    /* ---- the floor under it ---------------------------------------------- */
    v.set(0, 1, 0).applyMatrix3(rw.copy(rs).transpose());
    u.uGround.value.set(v.x, v.y, v.z, (sceneState.u.floorY - stone.matrix.elements[13]) / stone.matrix.getMaxScaleOnAxis());
    u.uMirrorK.value.set(c.floor * MIRROR[0], MIRROR[1]);

    /* ---- the word behind it ----------------------------------------------- */
    const w = words[c.word];
    if (w.tex) {
      if (c.word === "yours") {
        // It stays square on the page: its plane goes with the lens.
        w.ref.copy(camera.matrixWorld);
        w.tan = 1 / P[5];
        w.depth = v.setFromMatrixPosition(camera.matrixWorld).distanceTo(stone.home) + 1.6 * stone.matrix.getMaxScaleOnAxis();
      }
      // Stone space → the camera the word was set for.
      m.copy(w.ref).invert().multiply(stone.matrix);
      const k = stone.matrix.getMaxScaleOnAxis();
      v.setFromMatrixPosition(m).divideScalar(k);
      u.uTT.value.copy(v);
      m.extractRotation(m);
      u.uTR.value.setFromMatrix4(m);
      u.uTx.value.set(w.depth / k, w.tan, 1, -1);
      u.uWordBox.value.set(w.box.x, w.box.y + c.wordUp * 2.4, w.box.z, w.box.w);
      u.uWord.value = w.tex;
      u.uClaims.value = w.tex;
    } else u.uTx.value.z = 0;
    u.uThread.value.copy(c.pulse);

    u.uMix.value = 1;
    u.uRes.value.set(this.rt.width, this.rt.height);
    u.base.value = null;
    gl.setRenderTarget(this.rt);
    gl.render(this.baseScene, this.cam);

    u.uMix.value = c.on;
    u.uRes.value.copy(this.buf);
    u.base.value = this.rt.texture;
    u.baseRes.value.set(this.rt.width, this.rt.height);
    gl.setRenderTarget(null);
    const auto = gl.autoClear;
    gl.autoClear = alone;
    gl.render(this.finalScene, this.cam);
    gl.autoClear = auto;
  }

  /**
   * The black stone, or the flower it opens into: five of it, square to the
   * lens, their points together. Shut, all five are the one stone (and only
   * one is traced); they part like a fan, round the point they share.
   */
  private petals() {
    const { u, m, m2, v, ax, mid } = this;
    const c = crystal;
    const cam = u.uCam.value.elements;
    ax.set(cam[6], cam[7], cam[8]).normalize(); // toward the lens
    const f = c.fan;
    const w = c.inner.w * (1 - 0.3 * f * (1 - c.inner.w));
    u.uMany.value = f > 0.0005 ? PETALS : 1;
    for (let i = 0; i < u.uMany.value; i++) {
      const a = f * (((2 * Math.PI) / PETALS) * i + c.fanTurn);
      // Its own long axis, turned round the line of sight…
      m.makeRotationAxis(ax, a);
      // …about its point, which comes up to where the one stone's middle was.
      const L = 1.94 * w;
      v.set(0, L * f, 0).applyMatrix4(m);
      u.uIn.value[i].set(c.inner.x + v.x, c.inner.y + v.y - 0.46 * w * f, c.inner.z + v.z, w);
      m2.makeRotationY(-c.turn).multiply(m.transpose());
      u.uInR.value[i].setFromMatrix4(m2);
      // (The stone's own sphere: 0.464 below its girdle, radius 1.48.)
      mid[i].set(0, -0.464 * w, 0).applyMatrix4(m2.invert()).add(v.set(u.uIn.value[i].x, u.uIn.value[i].y, u.uIn.value[i].z));
    }
    const n = u.uMany.value;
    v.set(0, 0, 0);
    for (let i = 0; i < n; i++) v.addScaledVector(mid[i], 1 / n);
    let far = 0;
    for (let i = 0; i < n; i++) far = Math.max(far, mid[i].distanceTo(v));
    u.uInB.value.set(v.x, v.y, v.z, (far + 1.481 * w) ** 2);
  }

  /** How far a point (the stone's space) is outside the glass; below 0 inside it. */
  private outside(p: THREE.Vector3): number {
    let d = -Infinity;
    for (const [x, y, z, w] of PLANES) d = Math.max(d, x * p.x + y * p.y + z * p.z - w);
    return d;
  }
}

/** The stone's eight facets as planes n·p = d (the same as the shader's). */
const PLANES: [number, number, number, number][] = (() => {
  const g = Math.SQRT1_2;
  const C = [
    [g, 0],
    [0, g],
    [-g, 0],
    [0, -g],
  ];
  const out: [number, number, number, number][] = [];
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  for (const tip of [new THREE.Vector3(0.03, 1.012, -0.02), new THREE.Vector3(0, -1.94, 0)])
    for (let i = 0; i < 4; i++) {
      a.set(C[i][0], 0.006, C[i][1]);
      b.set(C[(i + 1) % 4][0], 0.006, C[(i + 1) % 4][1]);
      c.crossVectors(a.clone().sub(tip), b.clone().sub(tip)).normalize();
      let d = c.dot(tip);
      if (d < 0) {
        c.negate();
        d = -d;
      }
      out.push([c.x, c.y, c.z, d]);
    }
  return out;
})();
