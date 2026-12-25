import * as THREE from "three";
import { plasterMat } from "./mats";

/**
 * THE FIGURE: one white, blank, gender-neutral person in a jumper and plain
 * trousers. No face, no hair. The body, its clothes and how they hang were
 * made in Blender from a CC0 body (tools/story3d/figure.py); here is the
 * skeleton that moves it.
 *
 * Forward kinematics for the trunk and the head, two-bone inverse kinematics
 * for the arms and legs, so a hand stays on what it holds and a foot where it
 * was put. Bones hang along their own -Y. The skin follows on the CPU: one
 * person, once a frame, and every pass (shadow, depth, reflection) can use it.
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

export type FigurePack = {
  joints: Record<string, THREE.Vector3>;
  bones: string[];
  pos: Float32Array;
  nrm: Float32Array;
  ao: Float32Array;
  bi: Uint8Array;
  bw: Float32Array;
  /** The hands closed round something: which vertices move, and where to. */
  grip: { i: Uint16Array; pos: Float32Array; nrm: Float32Array };
  index: Uint16Array;
};
/** Filled by pack.ts once the file is in. */
export const FIGURE: { pack: FigurePack | null } = { pack: null };

/** The body's measure (metres), from the model's own joints. */
export const BODY = {
  hip: 0.938,
  spine: 0.1,
  chest: 0.14,
  neck: 0.29,
  head: 0.122,
  shoulder: V(0.181, 0.214, 0.03),
  upper: 0.255,
  fore: 0.2525,
  hipJ: V(0.107, -0.022, 0.003),
  thigh: 0.418,
  shin: 0.431,
};

export type Side = 0 | 1;

type Limb = { a: THREE.Object3D; b: THREE.Object3D; c: THREE.Object3D; la: number; lb: number };

const _v = new THREE.Vector3();
const _w = new THREE.Vector3();
const _x = new THREE.Vector3();
const _y = new THREE.Vector3();
const _z = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const _q3 = new THREE.Quaternion();
const _q4 = new THREE.Quaternion();
const _m = new THREE.Matrix4();
const _e = new THREE.Euler();
const ONE = V(1, 1, 1);
const ID = new THREE.Quaternion();

/** A world rotation whose local axes are x, y, z (orthonormal). */
function basis(x: THREE.Vector3, y: THREE.Vector3, z: THREE.Vector3, out: THREE.Quaternion) {
  _m.makeBasis(x, y, z);
  return out.setFromRotationMatrix(_m);
}

/** Set an Object3D's local rotation from a wanted world rotation. */
function setWorldQ(o: THREE.Object3D, q: THREE.Quaternion) {
  o.parent!.getWorldQuaternion(_q2);
  o.quaternion.copy(_q2.invert().multiply(q));
}
/** The turn of `q` about its own y (a bone's length). */
function twistY(q: THREE.Quaternion, out: THREE.Quaternion) {
  const l = Math.hypot(q.y, q.w);
  return l < 1e-6 ? out.identity() : out.set(0, (q.y / l) * Math.sign(q.w || 1), 0, Math.abs(q.w) / l);
}

/** One bone's frame, in the figure's own space. */
type Bone = { p: THREE.Vector3; q: THREE.Quaternion };
const bone = (): Bone => ({ p: V(0, 0, 0), q: new THREE.Quaternion() });

export class Figure {
  readonly root = new THREE.Group();
  readonly hips = new THREE.Object3D();
  readonly spine = new THREE.Object3D();
  readonly chest = new THREE.Object3D();
  readonly neck = new THREE.Object3D();
  readonly head = new THREE.Object3D();
  readonly arms: [Limb, Limb];
  readonly legs: [Limb, Limb];
  readonly mesh: THREE.Mesh;
  /** How closed the hands are (0 at ease, 1 holding on). */
  grip = 0;
  private gripWas = -1;
  private pack: FigurePack;
  private rest0: Float32Array;
  private restN: Float32Array;
  /** The bones as the skin was made round them, inverted; and where they are now. */
  private bind: THREE.Matrix4[] = [];
  private bindOf = new Map<string, Bone>();
  private now = new Map<string, Bone>();
  private m: Float32Array;

  constructor(mat: THREE.Material = plasterMat(new THREE.Color(0.84, 0.83, 0.81))) {
    const K = (this.pack = FIGURE.pack!);
    const r = this.root;
    r.add(this.hips);
    this.hips.position.y = BODY.hip;
    this.hips.add(this.spine);
    this.spine.position.y = BODY.spine;
    this.spine.add(this.chest);
    this.chest.position.y = BODY.chest;
    this.chest.add(this.neck);
    this.neck.position.set(0, BODY.neck, 0);
    this.neck.add(this.head);
    this.head.position.set(0, BODY.head, 0.03);
    const limb = (parent: THREE.Object3D, at: THREE.Vector3, s: Side, la: number, lb: number): Limb => {
      const a = new THREE.Object3D();
      a.position.copy(at);
      if (s) a.position.x *= -1;
      parent.add(a);
      const b = new THREE.Object3D();
      b.position.y = -la;
      a.add(b);
      const c = new THREE.Object3D();
      c.position.y = -lb;
      b.add(c);
      return { a, b, c, la, lb };
    };
    this.arms = [limb(this.chest, BODY.shoulder, 0, BODY.upper, BODY.fore), limb(this.chest, BODY.shoulder, 1, BODY.upper, BODY.fore)];
    this.legs = [limb(this.hips, BODY.hipJ, 0, BODY.thigh, BODY.shin), limb(this.hips, BODY.hipJ, 1, BODY.thigh, BODY.shin)];

    /* the frames the skin was made round */
    const B = this.bindOf;
    const set = (k: string, p: THREE.Vector3, q = ID) => B.set(k, { p: p.clone(), q: q.clone() });
    let y = BODY.hip;
    set("hips", V(0, y, 0));
    set("spine", V(0, (y += BODY.spine), 0));
    set("chest", V(0, (y += BODY.chest), 0));
    set("neck", V(0, (y += BODY.neck), 0));
    set("head", V(0, y + BODY.head, 0.03));
    for (const s of ["l", "r"]) {
      const j = (n: string) => K.joints[`${s}-${n}`];
      const seg = (a: THREE.Vector3, b: THREE.Vector3, hinge: THREE.Vector3) => {
        const yy = a.clone().sub(b).normalize();
        const z = hinge.clone().cross(yy).normalize();
        return basis(yy.clone().cross(z).normalize(), yy, z, new THREE.Quaternion());
      };
      const hinge = (a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3) => c.clone().sub(b).normalize().cross(b.clone().sub(a).normalize()).normalize();
      set(`clav_${s}`, j("clavicle"));
      const ha = hinge(j("shoulder"), j("elbow"), j("hand"));
      for (const n of ["1", "2"]) set(`arm${n}_${s}`, j("shoulder"), seg(j("shoulder"), j("elbow"), ha));
      for (const n of ["1", "2"]) set(`fore${n}_${s}`, j("elbow"), seg(j("elbow"), j("hand"), ha));
      set(`hand_${s}`, j("hand"), Figure.handQ(j("finger-3-1").clone().sub(j("hand")), K.joints[`palm-${s}`]));
      const hl = hinge(j("upper-leg"), j("knee"), j("ankle"));
      for (const n of ["1", "2"]) set(`leg${n}_${s}`, j("upper-leg"), seg(j("upper-leg"), j("knee"), hl));
      for (const n of ["1", "2"]) set(`shin${n}_${s}`, j("knee"), seg(j("knee"), j("ankle"), hl));
      set(`foot_${s}`, j("ankle"), Figure.footQ(j("toe-2-1").clone().sub(j("ankle"))));
    }
    for (const k of K.bones) {
      const b = B.get(k)!;
      this.bind.push(new THREE.Matrix4().compose(b.p, b.q, ONE).invert());
      this.now.set(k, bone());
    }
    this.m = new Float32Array(K.bones.length * 12);

    this.rest0 = K.pos.slice();
    this.restN = K.nrm.slice();
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(K.pos.slice(), 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("normal", new THREE.BufferAttribute(K.nrm.slice(), 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("aAO", new THREE.BufferAttribute(K.ao.map((a) => 0.34 + 0.66 * a), 1));
    g.setIndex(new THREE.BufferAttribute(K.index, 1));
    this.mesh = new THREE.Mesh(g, mat);
    // (Lit as a sculpture is: its form from the light and the baked shade in its folds, not from its own shadow.)
    this.mesh.castShadow = true;
    this.mesh.frustumCulled = false;
    r.add(this.mesh);
  }

  /** Once the pose is set: the skin follows its bones. */
  skin() {
    this.root.updateMatrixWorld(true);
    const K = this.pack;
    const inv = _m2.copy(this.root.matrixWorld).invert();
    const rq = this.root.getWorldQuaternion(_q4).invert().clone();
    const read = (o: THREE.Object3D, k: string) => {
      const b = this.now.get(k)!;
      b.p.setFromMatrixPosition(o.matrixWorld).applyMatrix4(inv);
      o.getWorldQuaternion(b.q).premultiply(rq);
      return b;
    };
    read(this.hips, "hips");
    read(this.spine, "spine");
    const chest = read(this.chest, "chest");
    read(this.neck, "neck");
    read(this.head, "head");
    const down = _w;
    (["l", "r"] as const).forEach((s, i) => {
      const limb = (L: Limb, a: string, b: string, c: string, parent: Bone, parentBind: Bone, end: number) => {
        const A = read(L.a, `${a}2_${s}`);
        const B2 = read(L.b, `${b}1_${s}`);
        const C = read(L.c, `${c}_${s}`);
        const A1 = this.now.get(`${a}1_${s}`)!;
        const Bt = this.now.get(`${b}2_${s}`)!;
        // The upper bone swings with the joint, and takes only part of its own twist up there.
        const a0 = this.bindOf.get(`${a}1_${s}`)!;
        _q.copy(parent.q).multiply(_q2.copy(parentBind.q).invert()).multiply(a0.q);
        const d0 = _v.set(0, -1, 0).applyQuaternion(_q);
        const d1 = down.set(0, -1, 0).applyQuaternion(A.q);
        _q3.setFromUnitVectors(d0, d1).multiply(_q);
        twistY(_q2.copy(_q3).invert().multiply(A.q), _q);
        A1.p.copy(A.p);
        A1.q.copy(_q3).multiply(_q3b.copy(ID).slerp(_q, 0.35));
        // The lower one hands its end the turn of the wrist (or the ankle).
        const c0 = this.bindOf.get(`${c}_${s}`)!;
        const b0 = this.bindOf.get(`${b}1_${s}`)!;
        _q2.copy(b0.q).invert().multiply(c0.q);
        _q.copy(B2.q).invert().multiply(C.q).multiply(_q2.invert());
        twistY(_q, _q3);
        Bt.p.copy(B2.p);
        Bt.q.copy(B2.q).multiply(_q3b.copy(ID).slerp(_q3, end));
        B2.q.multiply(_q3b.copy(ID).slerp(_q3, end * 0.2));
      };
      limb(this.arms[i], "arm", "fore", "hand", chest, this.bindOf.get("chest")!, 0.62);
      limb(this.legs[i], "leg", "shin", "foot", this.now.get("hips")!, this.bindOf.get("hips")!, 0.4);
      // The collarbone goes a little way with the arm.
      const cl = this.now.get(`clav_${s}`)!;
      const c0 = this.bindOf.get(`clav_${s}`)!;
      cl.p.copy(c0.p).sub(_v.copy(this.bindOf.get("chest")!.p)).applyQuaternion(chest.q).add(chest.p);
      const a0 = this.bindOf.get(`arm1_${s}`)!;
      const d0 = _v.set(0, -1, 0).applyQuaternion(_q.copy(chest.q).multiply(a0.q));
      const d1 = down.set(0, -1, 0).applyQuaternion(this.now.get(`arm2_${s}`)!.q);
      _q3.setFromUnitVectors(d0, d1);
      cl.q.copy(ID).slerp(_q3, 0.2).multiply(chest.q);
    });

    /* the hands */
    if (Math.abs(this.grip - this.gripWas) > 0.004) {
      const G = K.grip;
      for (let n = 0; n < G.i.length; n++)
        for (let c = 0; c < 3; c++) {
          const o = G.i[n] * 3 + c;
          this.rest0[o] = K.pos[o] + (G.pos[n * 3 + c] - K.pos[o]) * this.grip;
          this.restN[o] = K.nrm[o] + (G.nrm[n * 3 + c] - K.nrm[o]) * this.grip;
        }
      this.gripWas = this.grip;
    }

    /* the skin */
    const M = this.m;
    K.bones.forEach((k, i) => {
      const b = this.now.get(k)!;
      const e = _m.compose(b.p, b.q, ONE).multiply(this.bind[i]).elements;
      const o = i * 12;
      for (let c = 0; c < 3; c++) {
        M[o + c] = e[c];
        M[o + 3 + c] = e[4 + c];
        M[o + 6 + c] = e[8 + c];
        M[o + 9 + c] = e[12 + c];
      }
    });
    const g = this.mesh.geometry;
    const pa = g.getAttribute("position") as THREE.BufferAttribute;
    const na = g.getAttribute("normal") as THREE.BufferAttribute;
    const P = pa.array as Float32Array;
    const N = na.array as Float32Array;
    const R = this.rest0;
    const S = this.restN;
    const { bi, bw } = K;
    const T = _t;
    for (let i = 0, n = P.length / 3; i < n; i++) {
      T.fill(0);
      for (let j = 0; j < 4; j++) {
        const w = bw[i * 4 + j];
        if (w < 0.004) continue;
        const o = bi[i * 4 + j] * 12;
        for (let c = 0; c < 12; c++) T[c] += M[o + c] * w;
      }
      const o = i * 3;
      const x = R[o], y = R[o + 1], z = R[o + 2];
      const u = S[o], v = S[o + 1], w = S[o + 2];
      P[o] = T[0] * x + T[3] * y + T[6] * z + T[9];
      P[o + 1] = T[1] * x + T[4] * y + T[7] * z + T[10];
      P[o + 2] = T[2] * x + T[5] * y + T[8] * z + T[11];
      N[o] = T[0] * u + T[3] * v + T[6] * w;
      N[o + 1] = T[1] * u + T[4] * v + T[7] * w;
      N[o + 2] = T[2] * u + T[5] * v + T[8] * w;
    }
    pa.needsUpdate = na.needsUpdate = true;
  }

  /** Back to standing straight at the origin. */
  rest() {
    for (const o of [this.hips, this.spine, this.chest, this.neck, this.head]) o.quaternion.identity();
    for (const l of [...this.arms, ...this.legs]) {
      l.a.quaternion.identity();
      l.b.quaternion.identity();
      l.c.quaternion.identity();
    }
    this.hips.position.set(0, BODY.hip, 0);
  }

  /** Place the whole figure: feet's ground point and the way it faces (yaw: +Z forward at 0). */
  place(x: number, y: number, z: number, yaw: number) {
    this.root.position.set(x, y, z);
    this.root.rotation.set(0, yaw, 0);
  }

  /** Body angles (radians): pitch forward is +x. */
  body(hipX: number, hipY: number, hipZ: number, spine: [number, number, number], chest: [number, number, number], neck: [number, number, number], head: [number, number, number], hipPos?: THREE.Vector3) {
    if (hipPos) this.hips.position.copy(hipPos);
    this.hips.quaternion.setFromEuler(_e.set(hipX, hipY, hipZ, "YXZ"));
    this.spine.quaternion.setFromEuler(_e.set(spine[0], spine[1], spine[2], "YXZ"));
    this.chest.quaternion.setFromEuler(_e.set(chest[0], chest[1], chest[2], "YXZ"));
    this.neck.quaternion.setFromEuler(_e.set(neck[0], neck[1], neck[2], "YXZ"));
    this.head.quaternion.setFromEuler(_e.set(head[0], head[1], head[2], "YXZ"));
  }

  /** Turn the head (and a share of the neck) to look at a point in the world, by weight k. */
  look(p: THREE.Vector3, k = 1) {
    if (k <= 0) return;
    this.root.updateMatrixWorld(true);
    for (const [o, share] of [
      [this.neck, 0.35],
      [this.head, 1],
    ] as const) {
      o.getWorldPosition(_v);
      _z.subVectors(p, _v);
      _z.y += 0.05;
      _z.normalize();
      // The head's forward is +Z, up +Y.
      _x.crossVectors(V(0, 1, 0), _z).normalize();
      _y.crossVectors(_z, _x).normalize();
      basis(_x, _y, _z, _q);
      o.parent!.getWorldQuaternion(_q2);
      const local = _q2.invert().multiply(_q);
      o.quaternion.slerp(local, k * share);
      o.updateMatrixWorld(true);
    }
  }

  /**
   * Two-bone IK: the limb's end (a wrist, an ankle) to `target` (world), its
   * middle joint (elbow, knee) bending toward `pole` (a world direction).
   * `endQ`, if given, is the hand's or the foot's world rotation.
   */
  reach(limb: Limb, target: THREE.Vector3, pole: THREE.Vector3, endQ?: THREE.Quaternion | null) {
    this.root.updateMatrixWorld(true);
    const A = limb.a.getWorldPosition(new THREE.Vector3());
    const a = limb.la;
    const b = limb.lb;
    _v.subVectors(target, A);
    let c = _v.length();
    c = Math.min(a + b - 1e-4, Math.max(Math.abs(a - b) + 1e-4, c));
    const d = _v.normalize().clone();
    const cosA = (a * a + c * c - b * b) / (2 * a * c);
    const sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));
    // The pole, made square to the reach.
    const p = _w.copy(pole).addScaledVector(d, -pole.dot(d));
    if (p.lengthSq() < 1e-8) p.set(0, 0, 1).addScaledVector(d, -d.z);
    p.normalize();
    const E = A.clone().addScaledVector(d, a * cosA).addScaledVector(p, a * sinA);
    const T = A.clone().addScaledVector(d, c);
    const u = E.clone().sub(A).normalize();
    const l = T.clone().sub(E).normalize();
    // The hinge: square to both bones (from the pole when the limb is straight).
    const hinge = new THREE.Vector3().crossVectors(l, u);
    if (hinge.lengthSq() < 1e-8) hinge.crossVectors(u, p);
    hinge.normalize();
    // Bone frames: local -Y along the bone, local X the hinge.
    _y.copy(u).negate();
    _x.copy(hinge);
    _z.crossVectors(_x, _y).normalize();
    _x.crossVectors(_y, _z).normalize();
    basis(_x, _y, _z, _q);
    setWorldQ(limb.a, _q);
    limb.a.updateMatrixWorld(true);
    _y.copy(l).negate();
    _x.copy(hinge);
    _z.crossVectors(_x, _y).normalize();
    _x.crossVectors(_y, _z).normalize();
    basis(_x, _y, _z, _q);
    setWorldQ(limb.b, _q);
    limb.b.updateMatrixWorld(true);
    if (endQ) setWorldQ(limb.c, endQ);
    else limb.c.quaternion.identity();
    limb.c.updateMatrixWorld(true);
  }

  /** A hand's world rotation from where its fingers point and where its palm faces. */
  static handQ(fingers: THREE.Vector3, palm: THREE.Vector3, out = new THREE.Quaternion()) {
    // The hand's local -Y runs along the fingers; its local -Z… we use +Z as the back of the hand.
    _y.copy(fingers).normalize().negate();
    _z.copy(palm).normalize().negate();
    _z.addScaledVector(_y, -_z.dot(_y)).normalize();
    _x.crossVectors(_y, _z).normalize();
    return basis(_x, _y, _z, out);
  }

  /** A foot's world rotation from where its toes point (and the ground's up). */
  static footQ(toes: THREE.Vector3, out = new THREE.Quaternion()) {
    _z.copy(toes).setY(0).normalize();
    _y.set(0, 1, 0);
    _x.crossVectors(_y, _z).normalize();
    return basis(_x, _y, _z, out);
  }
}

const _m2 = new THREE.Matrix4();
const _q3b = new THREE.Quaternion();
const _t = new Float32Array(12);
