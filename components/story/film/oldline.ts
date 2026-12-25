import * as THREE from "three";
import { capsule, mergeGeometries, Batch } from "./model";
import { DOOR, PHONE, at, belt, block, phoneBack, phoneBody, phoneFace, rod, turned, wheelGeo } from "./build";
import { COL, P, SOFT, glow, hook } from "./mats";
import { Kit, KIT_MATS, type Table, type Tables } from "./tables";
import { Board, PAGE, drawPageOld, drawSign, panel } from "./faces";
import { BED_LEAN, LAMPS, X, Z, bedAt, beltA, beltB, beltC, newPose } from "./line";
import { B, samBed, stampAt } from "./script";
import { CARRY3, type Jobs } from "./jobs";
import { clamp01, lerp, range, settle, smooth } from "./ease";

/**
 * THE OLD LINE: how the business works now, as a machine. Bottle-green enamel,
 * iron, brass, rubber and tungsten. Four belts with gaps between them, and at
 * each gap a thing you know, too big: a phone that will not load, an in-tray,
 * three rubber stamps. One line shaft drives it all, and one person turns the
 * wheel that drives the shaft.
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

/** The belts' rubber: fine ribs that roll with whatever rides on them. */
function rubber(travel: THREE.Vector3) {
  return hook(new THREE.MeshStandardMaterial({ color: new THREE.Color(0.019, 0.0185, 0.018), roughness: 0.72, envMapIntensity: 0.8 }), {
    key: "rubber",
    uniforms: { uTravel: { value: travel } },
    frag: {
      pars: "uniform vec3 uTravel;",
      color: /* glsl */ `
{
  float tr = vWPos.x < 16.0 ? uTravel.x : (vWPos.x < 28.4 ? uTravel.y : uTravel.z);
  float rx = (vWPos.x - tr) / 0.19;
  float w = max(fwidth(rx), 1e-4);
  float f = abs(fract(rx) - 0.5) * 2.0;
  float rib = smoothstep(0.78 - w, 0.86 + w, f) * clamp(1.2 - w * 1.6, 0.0, 1.0);
  diffuseColor.rgb *= 1.0 + rib * 2.4;
}`,
    },
  });
}

/** Light in the air under a lamp. Clamped everywhere: no power of a negative (docs/STORY.md). */
function beamMat() {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    toneMapped: false,
    uniforms: { uK: { value: 0 }, uColor: { value: new THREE.Color(1.0, 0.66, 0.36) } },
    vertexShader: /* glsl */ `
varying float vH;
varying vec3 vN;
varying vec3 vV;
void main() {
  vH = uv.y;
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vN = normalMatrix * normal;
  vV = -mv.xyz;
  gl_Position = projectionMatrix * mv;
}`,
    fragmentShader: /* glsl */ `
uniform float uK;
uniform vec3 uColor;
varying float vH;
varying vec3 vN;
varying vec3 vV;
void main() {
  float f = clamp(abs(dot(normalize(vN), normalize(vV))), 0.0, 1.0);
  float edge = f * f * f;
  float h = clamp(vH, 0.0, 1.0);
  gl_FragColor = vec4(uColor * (edge * h * h * 0.085 * uK), 1.0);
}`,
  });
}

export class OldLine {
  /** What hangs from the roof (lamps, the shaft, the claws): it goes up out of sight at the turn. */
  readonly over = new THREE.Group();
  readonly travel: THREE.Vector3;
  private shutter = new THREE.Group();
  private spinner: THREE.Mesh;
  private stamps: THREE.Group[] = [];
  private claws: { car: THREE.Group; arm: THREE.Group; f: THREE.Object3D[]; x: number }[] = [];
  private shaft: THREE.Group;
  private wheel = new THREE.Group();
  private bulbs: THREE.MeshBasicMaterial[] = [];
  private beams: THREE.ShaderMaterial[] = [];
  private signs: Board[] = [];
  private page = new Board(PAGE.w, PAGE.h, 2);
  readonly screen: THREE.MeshBasicMaterial;
  readonly gate: Table;
  readonly tray: Table;
  readonly wheelTable: Table;
  /** The wheel's angle (the owner's hands are on it). */
  angle = 0;

  constructor(tables: Tables, travel: THREE.Vector3) {
    this.travel = travel;
    const rub = rubber(travel);
    const surface = (g: THREE.Group, geo: THREE.BufferGeometry) => {
      const m = new THREE.Mesh(geo, rub);
      m.receiveShadow = true;
      g.add(m);
    };
    const sign = (g: THREE.Group, w: number, h: number, label: string, ground: string, ink: string, m: THREE.Matrix4) => {
      const b = new Board(w * 400, h * 400, 1.2);
      b.draw("s", (c) => drawSign(c, w * 400, h * 400, label, ground, ink));
      this.signs.push(b);
      const mesh = new THREE.Mesh(panel(w, h), hook(new THREE.MeshStandardMaterial({ map: b.tex, roughness: 0.3, envMapIntensity: 1 }), { key: "sign" }));
      mesh.applyMatrix4(m);
      mesh.receiveShadow = true;
      g.add(mesh);
    };
    const plain = (x0: number, x1: number, y: (x: number) => number, legs: number[]) => tables.add(x0, x1, { old: (k, g) => surface(g, belt(k, x0, x1, y, { legs })) });

    /* the first belt: down from the street, along, and up to the tray */
    plain(-23, -14, beltA, [-21, -18.4, -15.8]);
    plain(-14, -5, beltA, [-13.2, -10.6, -8, -5.8]);
    plain(-5, 1, beltA, [-3.6, -1.4, 0.6]);
    plain(1, 5.5, beltA, [2.4, 4.4]);
    plain(8.5, 11.5, beltA, [9.6, 11.1]);
    plain(11.5, 14.5, beltA, [12.6, 13.9]);
    plain(19, 23.5, beltB, [20.6, 22.6]);
    plain(23.5, 26.5, beltB, [24.4, 25.9]);

    /* the website: a phone for a gate */
    this.screen = new THREE.MeshBasicMaterial({ map: this.page.tex, toneMapped: false });
    this.page.draw("old", drawPageOld);
    const spin = new Batch();
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      const c = 0.86 - 0.72 * Math.pow(i / 11, 1.3);
      spin.add(rod(0.026, 0.006, 14).clone().rotateX(Math.PI / 2), at(Math.cos(a) * 0.17, -Math.sin(a) * 0.17, 0), 1, [c, c * 0.99, c * 0.96]);
    }
    this.spinner = new THREE.Mesh(spin.build(), new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }));
    this.gate = tables.add(5.5, 8.5, {
      old: (k, g) => {
        surface(g, belt(k, 5.5, 8.5, beltA, { legs: [6.1, 7.9] }));
        const face = at(X.gate, PHONE.h / 2 + 0.02, 0, 0, -Math.PI / 2, 0);
        k.paint.add(phoneBody(0.24), face, (p) => 0.55 + 0.45 * Math.min(1, p.y / 0.8), [0.021, 0.022, 0.026]);
        phoneBack(k, face, 0.24, [0.2, 0.205, 0.215], [0.01, 0.011, 0.014]);
        // Its feet: it has been bolted down here for years.
        for (const z of [-0.62, 0.62]) k.matte.add(block(0.62, 0.09, 0.34, 0.02), at(X.gate, 0.045, z), 0.7, P.iron);
        const back = new THREE.Mesh(phoneFace(), this.screen);
        back.applyMatrix4(at(X.gate - 0.1225, PHONE.h / 2 + 0.02, 0, 0, -Math.PI / 2, 0));
        g.add(back);
        this.spinner.position.set(X.gate - 0.127, PHONE.h / 2 + 0.02 + 0.66, 0);
        this.spinner.rotation.y = -Math.PI / 2;
        g.add(this.spinner);
        // The shutter: slats that roll up inside the phone.
        const slats = new Batch();
        const h = DOOR.y1 - DOOR.y0;
        for (let i = 0; i < 7; i++) slats.add(block(DOOR.x1 - DOOR.x0 + 0.02, h / 7 - 0.006, 0.035, 0.012), at(0, DOOR.y0 + (h / 7) * (i + 0.5), 0), 0.9, i % 2 ? [0.5, 0.045, 0.03] : [0.62, 0.56, 0.46]);
        const m = new THREE.Mesh(slats.build(), KIT_MATS.paint);
        m.castShadow = true;
        this.shutter.add(m);
        this.shutter.position.set(X.gate - 0.05, PHONE.h / 2 + 0.02, 0);
        this.shutter.rotation.y = -Math.PI / 2;
        g.add(this.shutter);
      },
    });

    /* the inbox: a tray with a stack in it */
    this.tray = tables.add(14.5, 19, {
      old: (k, g) => {
        surface(g, belt(k, 14.5, X.lip, beltA, { legs: [14.86], ends: [false, true] }));
        surface(g, belt(k, X.out - 0.06, 19, beltB, { legs: [18.75], ends: [true, false] }));
        const x = X.tray;
        const ao = (p: THREE.Vector3) => 0.5 + 0.5 * Math.min(1, p.y / 0.5);
        // The base, and a shallow tray on it.
        k.paint.add(block(1.5, 0.36, 1.16, 0.03), at(x, 0.2, -0.02), ao, P.oxblood);
        k.matte.add(block(1.66, 0.06, 1.32, 0.012), at(x, 0.03, -0.02), 0.6, P.iron);
        k.paint.add(block(1.06, 0.05, 0.9, 0.012), at(x, 0.425, 0), 0.8, P.oxblood);
        for (const s of [-1, 1]) k.paint.add(block(0.045, 0.24, 0.9, 0.012), at(x + s * 0.53, s > 0 ? 0.66 : 0.52, 0), 0.9, P.oxblood);
        k.paint.add(block(1.06, 0.3, 0.045, 0.012), at(x, 0.55, -0.44), 0.9, P.oxblood);
        // Four brass rods keep the pile up (they were taller once than anyone thought it would get).
        for (const sx of [-1, 1])
          for (const sz of [-1, 1]) {
            const h = sz > 0 ? 1.0 : 2.5;
            k.metal.add(rod(0.02, h, 12), at(x + sx * 0.42, 0.44, sz * 0.32), 1, P.brass);
            k.metal.add(turned([[0.0, -0.03], [0.03, -0.012], [0.034, 0.01], [0.022, 0.034], [0.0, 0.042]], 14), at(x + sx * 0.42, 0.44 + h, sz * 0.32), 1, P.brass);
          }
        k.metal.add(rod(0.014, 0.84, 10), at(x - 0.42, 2.72, -0.32, 0, 0, -Math.PI / 2), 1, P.brass);
        sign(g, 1.18, 0.27, "Inbox", "#efe4cb", "#5c130d", at(x, 0.2, 0.568));
      },
    });

    /* the admin: three stamps */
    ["Spreadsheet", "Quote", "Invoice"].forEach((label, i) => {
      const bx = X.beds[i];
      const [x0, x1] = [
        [26.5, 31],
        [31, 35.5],
        [35.5, 38.5],
      ][i];
      tables.add(x0, x1, {
        old: (k, g) => {
          if (i === 0) surface(g, belt(k, 26.5, 28.32, beltB, { legs: [27.2], ends: [false, true] }));
          if (i === 2) surface(g, belt(k, 38.0, 38.5, beltC, { legs: [38.3], ends: [true, false] }));
          this.stampStand(k, bx);
          sign(g, 1.42, 0.3, label, "#efe4cb", "#143830", at(bx, 0.42, 0.632));
          const s = this.stampHead();
          g.add(s);
          this.stamps.push(s);
        },
      });
    });
    tables.add(38.5, 43, { old: (k, g) => surface(g, belt(k, 38.5, 43, beltC, { legs: [39.6, 41.2, 42.6] })) });
    tables.add(43, 47.5, { old: (k, g) => surface(g, belt(k, 43, X.end, beltC, { ends: [false, true] })) });

    /* the wheel, and the person who turns it (world.ts) */
    this.wheelTable = tables.add(
      23.5,
      26.5,
      {
        old: (k, g) => {
          const w = new Kit();
          wheelGeo(w, 0.86, 0.05, 8, new THREE.Matrix4(), P.oxblood);
          wheelGeo(w, 0.34, 0.03, 4, at(0, 0, -0.3), P.enamel);
          w.metal.add(rod(0.035, 0.66, 14), at(0, 0, -0.42, Math.PI / 2, 0, 0), 1, P.steel);
          // The crank's handle.
          w.paint.add(block(0.1, 0.42, 0.045, 0.02), at(0.15, 0, 0.1, 0, 0, Math.PI / 2), 1, P.enamel);
          w.metal.add(rod(0.016, 0.62, 12), at(0.3, 0, 0.06, Math.PI / 2, 0, 0), 1, P.steel);
          w.paint.add(capsule(0.4, 0.034, 0.034, 14), at(0.3, 0, 0.2, Math.PI / 2, 0, 0), 1, P.wood);
          for (const key of ["paint", "metal"] as const) {
            const m = new THREE.Mesh(w[key].build(), KIT_MATS[key]);
            m.castShadow = m.receiveShadow = true;
            this.wheel.add(m);
          }
          this.wheel.position.set(X.wheel, 1.25, Z.wheel);
          g.add(this.wheel);
          // Its stand, behind it.
          const zs = Z.wheel - 0.62;
          for (const s of [-1, 1]) {
            const L = 1.4;
            k.matte.add(block(0.09, L, 0.09, 0.012), at(X.wheel + s * 0.3, 0.64, zs + 0.42, 0, 0, s * 0.42), (p) => 0.5 + 0.5 * Math.min(1, p.y / 0.7), P.iron);
          }
          k.matte.add(block(1.5, 0.05, 0.3, 0.012), at(X.wheel, 0.025, zs + 0.42), 0.6, P.iron);
          k.metal.add(turned([[0.0, -0.08], [0.09, -0.08], [0.1, 0], [0.09, 0.08], [0.0, 0.08]], 20), at(X.wheel, 1.25, zs + 0.42, Math.PI / 2, 0, 0), 1, P.brass);
          // A duckboard to stand on, worn.
          for (let i = 0; i < 5; i++) k.paint.add(block(1.0, 0.035, 0.12, 0.008), at(24.32, 0.03, 2.86 + i * 0.145), 0.8, [P.wood[0] * (0.7 + 0.1 * (i % 3)), P.wood[1] * (0.7 + 0.1 * (i % 3)), P.wood[2] * 0.8]);
        },
      },
      true
    );

    /* overhead */
    this.shaft = this.lineShaft();
    this.lamps();
    this.clawRail();
    this.over.add(this.shaft);
  }
  /** A stamp's stand: a cabinet, the inclined bed, two rods the stamp rides down. */
  private stampStand(k: Kit, x: number) {
    const ao = (p: THREE.Vector3) => 0.5 + 0.5 * Math.min(1, p.y / 0.7);
    k.paint.add(block(1.66, 0.66, 1.2, 0.03), at(x, 0.38, 0.02), ao, P.enamel);
    k.matte.add(block(1.8, 0.06, 1.34, 0.012), at(x, 0.03, 0.02), 0.6, P.iron);
    k.metal.add(block(1.68, 0.018, 1.22, 0.004), at(x, 0.72, 0.02), 1, P.brass);
    const tilt = -(BED_LEAN);
    const c = bedAt(0).setX(x);
    // The bed, square to the tile's back.
    const n = V(0, Math.sin(BED_LEAN), Math.cos(BED_LEAN));
    const b = c.clone().addScaledVector(n, -0.06);
    k.paint.add(block(0.98, 0.72, 0.07, 0.014), at(b.x, b.y, b.z, tilt, 0, 0), 0.85, P.enamelHi);
    // A brass stop the tile's foot sits on.
    const foot = c.clone().add(V(0, -Math.cos(BED_LEAN) * 0.24, Math.sin(BED_LEAN) * 0.24));
    k.metal.add(block(0.74, 0.03, 0.09, 0.006), at(foot.x, foot.y, foot.z, tilt, 0, 0), 1, P.brass);
    k.matte.add(block(0.5, 0.62, 0.42, 0.02), at(x, 0.98, -0.14), 0.7, P.iron);
    for (const s of [-1, 1]) {
      const g = rod(0.026, 1.86, 14);
      const p0 = c.clone().addScaledVector(n, -0.24);
      k.metal.add(g, at(x + s * 0.62, p0.y, p0.z, Math.PI / 2 - BED_LEAN, 0, 0), 1, P.steel);
      const p1 = c.clone().addScaledVector(n, 1.6);
      k.metal.add(turned([[0.0, -0.05], [0.05, -0.04], [0.055, 0.02], [0.03, 0.06], [0.0, 0.065]], 16), at(x + s * 0.62, p1.y, p1.z, Math.PI / 2 - BED_LEAN, 0, 0), 1, P.brass);
      k.paint.add(block(0.1, 0.3, 0.14, 0.02), at(x + s * 0.62, p0.y + 0.02, p0.z + 0.02, Math.PI / 2 - BED_LEAN, 0, 0), 0.8, P.enamel);
    }
  }

  /** The stamp itself: rubber, a wooden block, a turned handle. Its axis is y; it is laid along the bed's normal. */
  private stampHead() {
    const g = new THREE.Group();
    const k = new Kit();
    k.matte.add(block(0.7, 0.05, 0.5, 0.012), at(0, 0.055, 0), 0.9, [0.16, 0.018, 0.014]);
    k.paint.add(block(0.84, 0.17, 0.64, 0.035), at(0, 0.165, 0), 1, P.wood);
    k.metal.add(turned([[0.0, 0.25], [0.16, 0.25], [0.17, 0.275], [0.1, 0.31], [0.0, 0.31]], 28), null, 1, [0.3, 0.19, 0.08]);
    // The handle.
    k.paint.add(
      turned([[0.0, 0.29], [0.085, 0.3], [0.066, 0.38], [0.062, 0.48], [0.09, 0.58], [0.15, 0.68], [0.172, 0.79], [0.15, 0.9], [0.09, 0.965], [0.0, 0.985]], 36),
      null,
      1,
      P.oxblood
    );
    // The yoke, and its sleeves on the rods.
    k.matte.add(block(1.36, 0.06, 0.1, 0.014), at(0, 0.34, 0), 0.9, P.iron);
    for (const s of [-1, 1]) k.metal.add(turned([[0.0, -0.07], [0.052, -0.07], [0.056, 0], [0.052, 0.07], [0.0, 0.07]], 18), at(s * 0.62, 0.34, 0), 1, P.brass);
    for (const key of ["paint", "metal", "matte"] as const) {
      const m = new THREE.Mesh(k[key].build(), KIT_MATS[key]);
      m.castShadow = m.receiveShadow = true;
      g.add(m);
    }
    g.rotation.x = Math.PI / 2 - BED_LEAN;
    return g;
  }

  /** The line shaft: every machine takes its turning from this, and this takes it from the wheel. */
  private shaftPulleys: THREE.Mesh[] = [];
  private lineShaft() {
    const g = new THREE.Group();
    const y = 4.75;
    const z = -1.9;
    const k = new Kit();
    k.metal.add(rod(0.045, 60, 14), at(-15, y, z, 0, 0, -Math.PI / 2), 1, P.steel);
    for (let x = -12; x <= 44; x += 7) {
      k.matte.add(rod(0.02, 9, 8), at(x, y, z), 0.8, P.iron);
      k.paint.add(block(0.12, 0.26, 0.16, 0.02), at(x, y, z), 1, P.enamel);
    }
    const drops: [number, number, number][] = [
      [X.wheel, 1.25, Z.wheel - 0.3],
      [29.95, 0.7, -0.6],
      [33.95, 0.7, -0.6],
      [37.95, 0.7, -0.6],
    ];
    const pulley = new Kit();
    wheelGeo(pulley, 0.3, 0.035, 5, new THREE.Matrix4(), P.oxblood);
    const pg = { paint: pulley.paint.build(), metal: pulley.metal.build() };
    for (const [x, y1, z1] of drops) {
      const p = new THREE.Group();
      p.position.set(x, y, z);
      p.rotation.y = Math.PI / 2;
      for (const key of ["paint", "metal"] as const) {
        const m = new THREE.Mesh(pg[key], KIT_MATS[key]);
        p.add(m);
        this.shaftPulleys.push(m);
      }
      g.add(p);
      // Two runs of leather.
      const a = V(x, y, z);
      const b = V(x, y1, z1);
      const d = b.clone().sub(a);
      const L = d.length();
      d.normalize();
      const side = V(0, -d.z, d.y);
      for (const s of [-1, 1]) {
        const p0 = a.clone().addScaledVector(side, s * 0.3);
        const p1 = b.clone().addScaledVector(side, s * 0.2);
        const mid = p0.clone().add(p1).multiplyScalar(0.5);
        const q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), p1.clone().sub(p0).normalize());
        k.matte.add(block(0.09, L, 0.012, 0.003), new THREE.Matrix4().compose(mid, q, V(1, 1, 1)), 0.9, [0.1, 0.045, 0.02]);
      }
    }
    for (const key of ["paint", "metal", "matte"] as const) {
      const m = new THREE.Mesh(k[key].build(), KIT_MATS[key]);
      g.add(m);
    }
    return g;
  }

  private lamps() {
    const shade = mergeGeometries([
      new Batch().add(turned([[0.0, 0.42], [0.045, 0.42], [0.05, 0.3], [0.11, 0.25], [0.3, 0.12], [0.42, 0.0], [0.425, -0.02]], 48), null, 1, P.enamelHi).build(),
      new Batch().add(turned([[0.415, -0.018], [0.29, 0.11], [0.1, 0.235], [0.0, 0.24]], 48), null, 1, [0.9, 0.82, 0.66]).build(),
      new Batch().add(rod(0.011, 11, 6), at(0, 0.4, 0), 1, P.iron).build(),
    ])!;
    LAMPS.forEach((l) => {
      const g = new THREE.Group();
      g.position.set(l.x, l.y, l.z);
      const m = new THREE.Mesh(shade, KIT_MATS.paint);
      g.add(m);
      const bm = glow(COL.tungsten, 1);
      this.bulbs.push(bm);
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.085, 20, 14), bm);
      bulb.position.y = 0.05;
      bulb.layers.set(SOFT);
      g.add(bulb);
      const mat = beamMat();
      this.beams.push(mat);
      const h = l.y + 0.02;
      const cone = new THREE.CylinderGeometry(0.38, l.r * 0.86, h, 48, 1, true);
      cone.translate(0, -h / 2 - 0.01, 0);
      const beam = new THREE.Mesh(cone, mat);
      beam.layers.set(SOFT);
      beam.renderOrder = 5;
      g.add(beam);
      this.over.add(g);
    });
  }

  private clawRail() {
    const k = new Kit();
    const y = 3.62;
    for (const s of [-1, 1]) k.paint.add(block(11.4, 0.14, 0.05, 0.012), at(33.6, y, -0.06 + s * 0.09), 1, P.enamel);
    for (const x of [28.2, 31.9, 35.6, 39.2]) k.matte.add(rod(0.018, 10, 8), at(x, y, -0.06), 1, P.iron);
    for (const key of ["paint", "matte"] as const) this.over.add(new THREE.Mesh(k[key].build(), KIT_MATS[key]));
    for (let i = 0; i < 3; i++) {
      const car = new THREE.Group();
      const c = new Kit();
      c.paint.add(block(0.42, 0.2, 0.34, 0.03), at(0, y - 0.14, -0.06), 1, P.oxblood);
      for (const s of [-1, 1]) c.metal.add(rod(0.06, 0.03, 18), at(s * 0.13, y + 0.02, 0.09, Math.PI / 2, 0, 0), 1, P.brass);
      for (const key of ["paint", "metal"] as const) car.add(new THREE.Mesh(c[key].build(), KIT_MATS[key]));
      const arm = new THREE.Group();
      const a = new Kit();
      a.metal.add(rod(0.024, 2.6, 14), at(0, 0.18, 0), 1, P.steel);
      a.metal.add(turned([[0.0, 0.02], [0.07, 0.03], [0.1, 0.08], [0.09, 0.16], [0.04, 0.2], [0.0, 0.2]], 22), null, 1, P.brass);
      a.matte.add(block(0.78, 0.045, 0.07, 0.012), at(0, 0.03, 0), 1, P.iron);
      for (const key of ["metal", "matte"] as const) arm.add(new THREE.Mesh(a[key].build(), KIT_MATS[key]));
      const f: THREE.Object3D[] = [];
      for (const s of [-1, 1]) {
        const fk = new Kit();
        fk.matte.add(block(0.035, 0.34, 0.06, 0.01), at(0, -0.17, 0), 1, P.iron);
        fk.matte.add(block(0.05, 0.12, 0.12, 0.012), at(-s * 0.012, -0.3, 0), 1, P.rubber);
        const o = new THREE.Mesh(fk.matte.build(), KIT_MATS.matte);
        o.position.set(s * 0.37, 0.03, 0);
        arm.add(o);
        f.push(o);
      }
      for (const o of [car, arm]) o.traverse((q) => ((q as THREE.Mesh).castShadow = true));
      this.over.add(car, arm);
      this.claws.push({ car, arm, f, x: 0 });
    }
  }

  reprint() {
    for (const s of [...this.signs, this.page]) s.redraw();
  }

  private pose = newPose();
  update(P_: number, time: number, dt: number, jobs: Jobs, snap: boolean) {
    const P = P_;
    this.over.visible = P < B.wave[1];
    if (!this.over.visible) return;
    this.over.position.y = 14 * Math.pow(range(P, B.wave[0], B.wave[0] + 0.42), 2.2);

    /* the gate */
    const o = smooth(range(P, ...B.open));
    this.shutter.position.y = PHONE.h / 2 + 0.02 + settle(o, 0.4) * 0.8;
    this.spinner.visible = P < B.open[0] + 0.1;
    this.spinner.rotation.z = -Math.floor(time * 11) * (Math.PI / 6);
    const flick = P < B.tap ? 0.55 : 1;
    this.screen.color.setScalar(0.92 * flick * (1 - smooth(range(P, ...B.lampsOut))));

    /* the wheel: it turns while hands are on it, then runs down */
    const w = P < B.handsOff[0] ? 1 : 1 - smooth(range(P, B.handsOff[0], B.lampsOut[1] - 0.1));
    if (snap) this.angle = P < B.handsOff[0] ? time * 1.9 : 0.6;
    else this.angle += dt * 1.9 * w;
    // Hands off: it swings to a rest with the handle low.
    this.wheel.rotation.z = -this.angle;
    for (const m of this.shaftPulleys) m.rotation.z = this.angle * 1.6;

    /* the stamps */
    const n = V(0, Math.sin(BED_LEAN), Math.cos(BED_LEAN));
    this.stamps.forEach((s, i) => {
      const down = stampAt(i, P, time);
      bedAt(i, _v);
      s.position.copy(_v).addScaledVector(n, 0.0 + (1 - down) * 1.06);
    });

    /* the claws: each waits over its gap, and carries what is there across */
    const b = samBed(P);
    this.claws.forEach((c, i) => {
      const rest = [31, 35, 38][i];
      let x = rest;
      let y = 2.62;
      let grip = 0;
      const take = (k: number) => {
        jobs.carry(i, k, this.pose);
        x = this.pose.p.x;
        y = this.pose.p.y + 0.36;
        grip = 1;
      };
      const mine = i === 2 ? range(P, ...CARRY3) : i === b.from && b.to > b.from ? b.k : P >= B.move[i][1] ? 1 : 0;
      const t0 = i === 2 ? CARRY3[0] : B.move[i][0];
      const t1 = i === 2 ? CARRY3[1] : B.move[i][1];
      // Down to it, across with it, and back.
      const near = 0.12;
      if (mine > 0 && mine < 1) take(mine);
      else {
        const a0 = CLAW_JOBS[i];
        let done = false;
        for (const [h, slip] of a0) {
          const e = h + 0.17;
          if (P >= h && P < (slip ?? e)) {
            take(range(P, h, e));
            done = true;
          } else if (P >= (slip ?? e) && P < (slip ?? e) + 0.1) {
            jobs.carry(i, range(slip ?? e, h, e), this.pose);
            const q = smooth(range(P, slip ?? e, (slip ?? e) + 0.1));
            x = lerp(this.pose.p.x, rest, q);
            y = lerp(this.pose.p.y + 0.36, 2.62, q);
            done = true;
          } else if (P > h - near && P < h) {
            jobs.carry(i, 0, this.pose);
            const q = smooth(range(P, h - near, h));
            x = lerp(rest, this.pose.p.x, q);
            y = lerp(2.62, this.pose.p.y + 0.36, Math.pow(q, 1.6));
            done = true;
          }
        }
        if (!done && P > t0 - near && P < t0) {
          jobs.carry(i, 0, this.pose);
          const q = smooth(range(P, t0 - near, t0));
          x = lerp(rest, this.pose.p.x, q);
          y = lerp(2.62, this.pose.p.y + 0.36, Math.pow(q, 1.6));
        } else if (!done && P >= t1 && P < t1 + 0.14) {
          jobs.carry(i, 1, this.pose);
          const q = smooth(range(P, t1, t1 + 0.14));
          x = lerp(this.pose.p.x, rest, q);
          y = lerp(this.pose.p.y + 0.36, 2.62, q);
        }
      }
      c.car.position.x = x;
      c.arm.position.set(x, Math.max(y, 1.4), -0.02);
      const open = lerp(0.3, 0.0, grip);
      c.f[0].rotation.z = -open;
      c.f[1].rotation.z = open;
    });

    /* the lamps */
    for (let i = 0; i < LAMPS.length; i++) {
      const k = lampK(i, P, time);
      this.bulbs[i].color.copy(COL.tungsten).multiplyScalar(0.06 + 9 * k);
      this.beams[i].uniforms.uK.value = k;
    }
  }
}
const _v = new THREE.Vector3();
/** What each claw carries besides Sam's: [when, where it slips]. (jobs.ts AHEAD) */
const CLAW_JOBS: [number, number | null][][] = [[[7.98, null]], [[7.92, null], [8.56, 8.62]], [[7.86, 7.93], [9.12, null]]];

/** How bright lamp i burns: the odd dip of an old filament; then, at the turn, out one by one from the ends in, the owner's last. */
const OUT_ORDER = [0, 8, 1, 7, 2, 6, 3, 5, 4];
export function lampK(i: number, P: number, time: number) {
  const n = OUT_ORDER.indexOf(i);
  const [a, b] = B.lampsOut;
  const last = LAMPS.length - 1;
  const t = a + (n / last) * (b - a - 0.04) * (n === last ? 1.06 : 0.86);
  const off = smooth(range(P, t, t + 0.012));
  const flick = 1 - 0.09 * clamp01(Math.sin(time * 1.7 + i * 5) * Math.sin(time * 7.3 + i * 3) * 4 - 2.6);
  return LAMPS[i].k * flick * (1 - off);
}
