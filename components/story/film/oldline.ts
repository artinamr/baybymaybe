import * as THREE from "three";
import { rod, face } from "./build";
import { COL, SOFT, glow, hook } from "./mats";
import type { Stage } from "./tables";
import { Board, PAGE, drawPageOld, drawSign, panel } from "./faces";
import { BED_LEAN, LAMPS, LAMP_Y, X, bedAt, beltA, beltB, beltC, newPose } from "./line";
import { Batch, at, cutRect, roundRect, run, sweep } from "./model";
import { B, samBed, stampAt } from "./script";
import { CARRY3, type Jobs } from "./jobs";
import { text } from "./ui";
import { clamp01, lerp, range, settle, smooth } from "./ease";
import { machine } from "./pack";
import { WHEEL } from "./people";

/**
 * THE OLD LINE: how the business works now, as a machine. Black enamel, cast
 * iron, brass and ivory. Belts with gaps between them, and at each gap a thing
 * you know, too big: a phone that will not load, an in-tray, three presses.
 * And one person, turning a wheel half as tall again as they are.
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

/** The phone: how big it stands, and where its middle is (tools/story3d/old.py). */
export const PHONE = { s: 1.72, t: 0.46, y: 2.611 };
const PT = (3.58 / PAGE.h) * PHONE.s;
const doorway = (grow: number): [number, number][] => {
  const d = PAGE.door;
  const cx = (d.x + d.w / 2 - PAGE.w / 2) * PT;
  const cy = (PAGE.h / 2 - d.y - d.h / 2) * PT;
  return roundRect(d.w * PT + grow * 2, d.h * PT + grow * 2, 0.13, 6).map(([x, y]) => [x + cx, y + cy]);
};
/** Its glass: the page, with the doorway cut out of it. */
export function phoneGlass(mat: THREE.Material) {
  const w = PAGE.w * PT;
  const h = PAGE.h * PT;
  const m = new THREE.Mesh(face(roundRect(w, h, 0.34, 14), [doorway(0.052).reverse()], w, h), mat);
  m.position.set(X.gate - PHONE.t / 2 - 0.004, PHONE.y, 0);
  m.rotation.y = -Math.PI / 2;
  return m;
}

/** The belts' rubber: fine ribs that roll with whatever rides on them. */
function rubber(travel: THREE.Vector3) {
  return hook(new THREE.MeshStandardMaterial({ color: new THREE.Color(0.021, 0.021, 0.022), roughness: 0.66, envMapIntensity: 0.9 }), {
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
  diffuseColor.rgb *= 1.0 + rib * 1.8;
}`,
    },
  });
}

export class OldLine {
  /** What hangs from the roof (lamps, the claws): it goes up out of sight at the turn. */
  readonly over = new THREE.Group();
  readonly travel: THREE.Vector3;
  private shutter: THREE.Mesh;
  private shutterY: number;
  private spinner: THREE.Mesh;
  private stamps: THREE.Mesh[] = [];
  private claws: { car: THREE.Object3D; arm: THREE.Object3D; f: THREE.Object3D[]; x: number }[] = [];
  private wheel: THREE.Mesh;
  private bulbs: THREE.MeshBasicMaterial[] = [];
  private signs: Board[] = [];
  private page = new Board(PAGE.w, PAGE.h, 2.6);
  private badge = new Board(256, 256, 1);
  readonly screen: THREE.MeshBasicMaterial;
  /** The wheel's angle (the owner's hands are on it). */
  angle = 0;

  constructor(stage: Stage, travel: THREE.Vector3) {
    this.travel = travel;
    const g = stage.old;
    g.add(machine("belts"));

    const rub = rubber(travel);
    for (const [x0, x1, y] of [
      [-23, 6.6, beltA],
      [7.4, X.lip, beltA],
      [18.2, 28.05, beltB],
      [38.05, X.end, beltC],
    ] as const) {
      const r = run(x0, x1, 0.25, y, 0);
      const m = new THREE.Mesh(sweep(r.path, r.right, r.up, cutRect(0.7, 0.022, 0.004, -0.011)), rub);
      m.receiveShadow = true;
      g.add(m);
    }

    const sign = (w: number, h: number, label: string, x: number, y: number, z: number) => {
      const b = new Board(w * 400, h * 400, 1.6);
      b.draw("s", (c) => drawSign(c, w * 400, h * 400, label, "#e9e3d5", "#17181c"));
      this.signs.push(b);
      const mesh = new THREE.Mesh(panel(w, h), hook(new THREE.MeshStandardMaterial({ map: b.tex, roughness: 0.34 }), { key: "sign" }));
      mesh.position.set(x, y, z);
      mesh.receiveShadow = true;
      g.add(mesh);
    };

    /* the website: a phone for a gate */
    g.add(machine("phone"));
    this.screen = new THREE.MeshBasicMaterial({ map: this.page.tex, toneMapped: false });
    this.page.draw("old", drawPageOld);
    g.add(phoneGlass(this.screen));
    const spin = new Batch();
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      const c = 0.86 - 0.72 * Math.pow(i / 11, 1.3);
      spin.add(rod(0.026 * PHONE.s, 0.006, 14).clone().rotateX(Math.PI / 2), at(Math.cos(a) * 0.17 * PHONE.s, -Math.sin(a) * 0.17 * PHONE.s, 0), 1, [c, c * 0.99, c * 0.96]);
    }
    this.spinner = new THREE.Mesh(spin.build(), new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }));
    this.spinner.position.set(X.gate - PHONE.t / 2 - 0.012, PHONE.y + 0.66 * PHONE.s, 0);
    this.spinner.rotation.y = -Math.PI / 2;
    this.shutter = machine("phone/shutter");
    this.shutter.rotation.y = -Math.PI / 2;
    this.shutterY = this.shutter.position.y;
    g.add(this.spinner, this.shutter);

    /* the inbox: a tray, a cage for its pile, and a number */
    g.add(machine("inbox"));
    sign(1.58, 0.225, "Inbox", X.tray, 0.215, 0.8815);
    const num = new THREE.Mesh(panel(0.86, 0.86), new THREE.MeshBasicMaterial({ map: this.badge.tex, transparent: true, depthWrite: false, toneMapped: false }));
    num.position.set(X.tray + 1.22, 2.62, 0.292);
    num.layers.set(SOFT);
    g.add(num);

    /* the admin: three presses */
    ["Spreadsheet", "Quote", "Invoice"].forEach((label, i) => {
      const p = machine("press");
      p.position.x = X.beds[i];
      const s = machine("press/stamp");
      s.rotation.x = Math.PI / 2 - BED_LEAN;
      g.add(p, s);
      this.stamps.push(s);
      sign(1.78, 0.265, label, X.beds[i], 0.235, 1.0225);
    });
    g.add(machine("end"));

    /* the wheel, and what they stand on (the person: world.ts) */
    this.wheel = machine("wheel/turn");
    g.add(machine("wheel"), this.wheel);

    /* overhead */
    this.over.add(machine("over"));
    for (const l of LAMPS) {
      const m = machine("over/lamp", false);
      m.position.set(l.x, LAMP_Y, l.z);
      const bm = glow(COL.tungsten, 1);
      this.bulbs.push(bm);
      const bulb = new THREE.Mesh(BULB, bm);
      bulb.position.set(l.x, LAMP_Y + 0.1, l.z);
      bulb.layers.set(SOFT);
      this.over.add(m, bulb);
    }
    for (let i = 0; i < 3; i++) {
      const car = machine("over/car");
      car.position.set(0, 3.86, -0.06);
      const arm = machine("over/arm");
      const f = [-1, 1].map((s) => {
        const o = machine("over/finger");
        o.scale.x = s;
        o.position.set(s * 0.4, 0.05, 0);
        arm.add(o);
        return o;
      });
      this.over.add(car, arm);
      this.claws.push({ car, arm, f, x: 0 });
    }
  }

  reprint() {
    for (const s of [...this.signs, this.page, this.badge]) s.redraw();
  }

  private pose = newPose();
  update(P_: number, time: number, dt: number, jobs: Jobs, snap: boolean) {
    const P = P_;
    this.over.visible = P < B.rise[1];
    if (!this.over.visible) return;
    // (Up and away with the rest of it, before the storm is whole.)
    this.over.position.y = 26 * Math.pow(range(P, B.rise[0], B.rise[1] - 0.1), 1.8);

    /* the gate */
    const o = smooth(range(P, ...B.open));
    this.shutter.position.y = this.shutterY + settle(o, 0.4) * 1.36;
    this.spinner.visible = P < B.open[0] + 0.1;
    this.spinner.rotation.z = -Math.floor(time * 11) * (Math.PI / 6);
    const flick = P < B.tap ? 0.62 : 1;
    this.screen.color.setScalar(0.94 * flick * (1 - smooth(range(P, ...B.lampsOut))));

    /* the inbox's count */
    const unread = jobs.unread;
    this.badge.draw(`${unread}`, (c) => text(c, `${unread}`, 128, unread > 99 ? 160 : 164, { size: unread > 99 ? 100 : 118, weight: 600, color: "#fff", align: "center", track: -3 }));

    /* the wheel: it turns while hands are on it, then runs down */
    const w = P < B.handsOff[0] ? 1 : 1 - smooth(range(P, B.handsOff[0], B.lampsOut[1] - 0.1));
    const pull = 0.55 + 0.45 * Math.sin((this.angle / BAR) * Math.PI * 2 - 0.6);
    if (snap) this.angle = P < B.handsOff[0] ? time * 0.36 : 0.3;
    else this.angle += dt * 0.42 * w * (0.72 + 0.56 * pull);
    this.wheel.rotation.z = -this.angle;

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
      let y = 2.7;
      let grip = 0;
      const take = (k: number) => {
        jobs.carry(i, k, this.pose);
        x = this.pose.p.x;
        y = this.pose.p.y + GRIP;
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
            y = lerp(this.pose.p.y + GRIP, 2.7, q);
            done = true;
          } else if (P > h - near && P < h) {
            jobs.carry(i, 0, this.pose);
            const q = smooth(range(P, h - near, h));
            x = lerp(rest, this.pose.p.x, q);
            y = lerp(2.7, this.pose.p.y + GRIP, Math.pow(q, 1.6));
            done = true;
          }
        }
        if (!done && P > t0 - near && P < t0) {
          jobs.carry(i, 0, this.pose);
          const q = smooth(range(P, t0 - near, t0));
          x = lerp(rest, this.pose.p.x, q);
          y = lerp(2.7, this.pose.p.y + GRIP, Math.pow(q, 1.6));
        } else if (!done && P >= t1 && P < t1 + 0.14) {
          jobs.carry(i, 1, this.pose);
          const q = smooth(range(P, t1, t1 + 0.14));
          x = lerp(this.pose.p.x, rest, q);
          y = lerp(this.pose.p.y + GRIP, 2.7, q);
        }
      }
      c.car.position.x = x;
      c.arm.position.set(x, Math.max(y, 1.4), -0.06);
      const open = lerp(0.36, 0.06, grip);
      c.f[0].rotation.z = -open;
      c.f[1].rotation.z = open;
    });

    /* the lamps */
    for (let i = 0; i < LAMPS.length; i++) {
      const k = lampK(i, P, time);
      this.bulbs[i].color.copy(COL.tungsten).multiplyScalar(0.06 + 9 * k);
    }
  }
}
const _v = new THREE.Vector3();
const BAR = (Math.PI * 2) / WHEEL.n;
const BULB = new THREE.SphereGeometry(0.15, 20, 14);
/** How far over a tile's middle the arm's foot is when it has hold of it. */
const GRIP = 0.4;
/** What each claw carries besides Sam's: [when, where it slips]. (jobs.ts AHEAD) */
const CLAW_JOBS: [number, number | null][][] = [[[7.98, null]], [[7.92, null], [8.56, 8.62]], [[7.86, 7.93], [9.12, null]]];

/** How bright lamp i burns: the odd dip of an old filament; then, at the turn, out one by one from the ends in, the owner's last. */
const OUT_ORDER = [0, 8, 1, 7, 2, 6, 3, 5, 4];
export function lampK(i: number, P: number, time: number) {
  const n = OUT_ORDER.indexOf(i);
  const [a, b] = B.lampsOut;
  const last = LAMPS.length - 1;
  const t = a + (n / last) * (b - a - 0.04) * (n === last ? 1.06 : 0.86);
  // (A filament dies away: most of it at once, then the glow.)
  const off = 1 - Math.pow(1 - range(P, t, t + 0.045), 2.4);
  const flick = 1 - 0.09 * clamp01(Math.sin(time * 1.7 + i * 5) * Math.sin(time * 7.3 + i * 3) * 4 - 2.6);
  return LAMPS[i].k * flick * (1 - off);
}
