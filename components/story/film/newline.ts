import * as THREE from "three";
import { Batch, capsule, cutRect, sweep } from "./model";
import { PHONE, at, block, face, phoneBack, phoneBody, phoneFace, plate, rod, turned } from "./build";
import { P, SOFT, glow, hook } from "./mats";
import { Kit, KIT_MATS, type Tables, type Table } from "./tables";
import { BUBBLE, Board, PAGE, SHEET, drawBubble, drawCalendar, drawDoc, drawForYou, drawPageNew, panel, type Say } from "./faces";
import { RING_LEN, X, ringAt } from "./line";
import { roundRect } from "./model";
import { B } from "./script";
import { range, smooth, smoother } from "./ease";

/**
 * THE NEW LINE: the same business as one loop. White glaze, brushed metal and
 * a thread of indigo light, and the same things you know, working: the phone
 * with its page there at once, an answer as big as a wall, a calendar, a
 * quote and an invoice that fill themselves in, and at the bend a question a
 * year later that brings the customer round again.
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

const BW = 3.9;
const BH = 2.34;
const SW = 3.0;
const SH = 2.2;

/** A speech bubble's outline: a rounded sheet with a tail at the foot. */
function bubbleOutline(w: number, h: number, r: number, tail: number): [number, number][] {
  const pts = roundRect(w, h, r, 10);
  // roundRect runs counter-clockwise from the top right; its foot runs from the lower left corner to the lower right.
  const i = pts.findIndex(([x, y], k) => k > 20 && y <= -h / 2 + 1e-4 && x > -w / 2 + r - 1e-4);
  const out = pts.slice();
  out.splice(i + 1, 0, [tail - 0.3, -h / 2], [tail - 0.12, -h / 2 - 0.3], [tail - 0.02, -h / 2 - 0.36], [tail + 0.06, -h / 2 - 0.3], [tail + 0.24, -h / 2]);
  return out;
}

type Screen = { board: Board; mat: THREE.MeshBasicMaterial };

export class NewLine {
  readonly beam: THREE.Group;
  readonly you = new THREE.Group();
  private beamGeo: THREE.BufferGeometry[] = [];
  private posts: { m: THREE.Matrix4; s: number }[] = [];
  private postMesh: THREE.InstancedMesh;
  private light: THREE.MeshBasicMaterial;
  private halo: THREE.MeshBasicMaterial;
  private page: Screen;
  private say: Screen;
  private say2: Screen;
  private cal: Screen;
  private quote: Screen;
  private invoice: Screen;
  private label: Board;
  private dots: THREE.Mesh[] = [];
  private dots2: THREE.Mesh[] = [];
  private dotMat = glow(new THREE.Color(0.105, 0.047, 0.871), 1.6);
  private lampBulb = glow(new THREE.Color(1, 0.78, 0.52), 1);
  /** 0..1 the lamp beside the owner. */
  lamp = 1;
  readonly tray: Table[] = [];

  constructor(scene: THREE.Scene, tables: Tables) {
    const screen = (w: number, h: number, s: number): Screen => {
      const board = new Board(w, h, s);
      return { board, mat: new THREE.MeshBasicMaterial({ map: board.tex, toneMapped: false }) };
    };
    this.page = screen(PAGE.w, PAGE.h, 2.4);
    this.say = screen(BUBBLE.w, BUBBLE.h, 1.6);
    this.say2 = screen(BUBBLE.w, BUBBLE.h, 1.6);
    this.cal = screen(SHEET.w, SHEET.h, 1.5);
    this.quote = screen(SHEET.w, SHEET.h, 1.5);
    this.invoice = screen(SHEET.w, SHEET.h, 1.5);
    this.light = glow(new THREE.Color(0.105, 0.047, 0.871), 3.2);
    this.halo = glow(new THREE.Color(0.105, 0.047, 0.871), 1.5);

    /* the loop itself: a white beam with a thread of light along each edge */
    this.beam = new THREE.Group();
    const n = 300;
    const path: THREE.Vector3[] = [];
    const right: THREE.Vector3[] = [];
    const up: THREE.Vector3[] = [];
    const d = V(0, 0, 0);
    for (let i = 0; i <= n; i++) {
      const p = V(0, 0, 0);
      ringAt((i / n) * RING_LEN - 1e-5 * (i === n ? 1 : 0), p, d);
      path.push(p);
      up.push(V(0, 1, 0));
      right.push(V(-d.z, 0, d.x));
    }
    const put = (g: THREE.BufferGeometry, mat: THREE.Material, soft = false) => {
      const m = new THREE.Mesh(g, mat);
      m.castShadow = !soft;
      m.receiveShadow = !soft;
      m.frustumCulled = false;
      if (soft) m.layers.set(SOFT);
      this.beam.add(m);
      this.beamGeo.push(g);
    };
    const white = new Batch().add(sweep(path, right, up, cutRect(1.02, 0.15, 0.03, -0.075), false), null, 1, P.porcelain).build();
    put(white, KIT_MATS.paint);
    for (const s of [-1, 1]) {
      put(sweep(path.map((p, i) => p.clone().addScaledVector(right[i], s * 0.511)), right, up, cutRect(0.012, 0.032, 0.002, -0.075), false), this.light, true);
      // A fine groove in the top, where the tiles' feet run.
      put(new Batch().add(sweep(path.map((p, i) => p.clone().addScaledVector(right[i], s * 0.2)), right, up, cutRect(0.05, 0.006, 0.001, 0.001), false), null, 1, P.alu).build(), KIT_MATS.metal);
    }
    scene.add(this.beam);

    /* its posts */
    const pk = new Batch();
    pk.add(rod(0.036, 1, 18), null, 1, P.alu);
    const post = pk.build();
    const spots: { m: THREE.Matrix4; s: number }[] = [];
    for (let s = 1.6; s < RING_LEN; s += 3.38) {
      const p = V(0, 0, 0);
      ringAt(s, p);
      spots.push({ m: new THREE.Matrix4().compose(V(p.x, 0, p.z), new THREE.Quaternion(), V(1, p.y - 0.14, 1)), s: s / RING_LEN });
    }
    this.posts = spots;
    this.postMesh = new THREE.InstancedMesh(post, KIT_MATS.metal, spots.length);
    this.postMesh.castShadow = true;
    this.postMesh.frustumCulled = false;
    this.beam.add(this.postMesh);

    /* the website */
    const gate = tables.list.find((t) => t.x0 === 5.5)!;
    this.fill(gate, (k, g) => {
      const m = at(X.gate, PHONE.h / 2 + 0.02, 0, 0, -Math.PI / 2, 0);
      k.metal.add(phoneBody(0.16), m, (p) => 0.7 + 0.3 * Math.min(1, p.y / 0.8), [0.8, 0.805, 0.82]);
      phoneBack(k, m, 0.16, [0.8, 0.805, 0.82], [0.03, 0.03, 0.036]);
      k.paint.add(block(0.7, 0.03, 2.3, 0.012), at(X.gate, 0.016, 0), 0.9, P.porcelain);
      const s = new THREE.Mesh(phoneFace(), this.page.mat);
      s.applyMatrix4(at(X.gate - 0.083, PHONE.h / 2 + 0.02, 0, 0, -Math.PI / 2, 0));
      g.add(s);
    });

    /* the assistant */
    const bubble = (g: THREE.Group, k: Kit, x: number, y: number, z: number, w: number, tail: number, scr: Screen, dots: THREE.Mesh[]) => {
      const sc = w / BW;
      const h = BH * sc;
      const m = at(x, y, z);
      k.paint.add(plate(bubbleOutline(w, h, 0.42 * sc, tail), [], 0.24, 0.06, 5), m, 1, P.porcelain);
      const edge = new THREE.Mesh(plate(bubbleOutline(w + 0.05, h + 0.05, 0.445 * sc, tail), [], 0.03, 0.006, 1), this.halo);
      edge.applyMatrix4(at(x, y, z - 0.1));
      edge.layers.set(SOFT);
      g.add(edge);
      const pad = 0.1 * sc;
      const f = new THREE.Mesh(face(roundRect(w - pad * 2, h - pad * 2, 0.33 * sc, 10), [], w - pad * 2, h - pad * 2), scr.mat);
      f.applyMatrix4(at(x, y, z + 0.1215));
      g.add(f);
      for (let i = 0; i < 3; i++) {
        const o = new THREE.Mesh(new THREE.SphereGeometry(0.15 * sc, 28, 20), this.dotMat);
        o.position.set(x + (i - 1) * 0.52 * sc, y, z + 0.17);
        g.add(o);
        dots.push(o);
      }
      // It stands on one slim post.
      k.metal.add(rod(0.03, y - h / 2 + 0.2, 16), at(x + (tail > 0 ? -1 : 1) * w * 0.3, 0, z), 1, P.alu);
      k.metal.add(turned([[0.0, 0], [0.24, 0], [0.24, 0.012], [0.03, 0.03], [0.0, 0.03]], 40), at(x + (tail > 0 ? -1 : 1) * w * 0.3, 0, z), 0.9, P.alu);
    };
    const tray = tables.list.find((t) => t.x0 === 14.5)!;
    this.fill(tray, (k, g) => bubble(g, k, X.tray, 3.02, -1.12, BW, 0.35, this.say, this.dots));

    /* the shelf where it leaves what needs a person */
    this.label = new Board(300, 84, 1.6);
    this.label.draw("l", (c) => drawForYou(c, 300, 84));
    this.fill(tables.list.find((t) => t.x0 === 19)!, (k, g) => {
      k.metal.add(rod(0.03, 0.98, 16), at(SHELF.x, 0, SHELF.z), 1, P.alu);
      k.metal.add(turned([[0.0, 0], [0.22, 0], [0.22, 0.012], [0.03, 0.03], [0.0, 0.03]], 40), at(SHELF.x, 0, SHELF.z), 0.9, P.alu);
      k.paint.add(block(0.94, 0.05, 0.34, 0.016), at(SHELF.x, 1.0, SHELF.z), 1, P.porcelain);
      k.paint.add(block(0.94, 0.2, 0.03, 0.01), at(SHELF.x, 0.91, SHELF.z + 0.165), 1, P.porcelain);
      const m = new THREE.Mesh(panel(0.56, 0.157), hook(new THREE.MeshStandardMaterial({ map: this.label.tex, roughness: 0.4 }), { key: "sign" }));
      m.position.set(SHELF.x, 0.905, SHELF.z + 0.182);
      g.add(m);
    });

    /* the platform: three sheets */
    [
      [this.cal, 26.5],
      [this.quote, 31],
      [this.invoice, 35.5],
    ].forEach(([scr, x0], i) => {
      const x = X.beds[i];
      this.fill(tables.list.find((t) => t.x0 === x0)!, (k, g) => {
        const m = at(x, 2.92, -1.14, -0.045, 0, 0);
        k.paint.add(plate(roundRect(SW, SH, 0.16, 8), [], 0.14, 0.04, 4), m, 1, P.porcelain);
        const f = new THREE.Mesh(face(roundRect(SW - 0.1, SH - 0.1, 0.12, 8), [], SW - 0.1, SH - 0.1), (scr as Screen).mat);
        f.applyMatrix4(at(0, 0, 0.0715).premultiply(m));
        g.add(f);
        for (const s of [-1, 1]) {
          k.metal.add(rod(0.026, 1.95, 16), at(x + s * 1.12, 0, -1.2), 1, P.alu);
          k.metal.add(turned([[0.0, 0], [0.17, 0], [0.17, 0.012], [0.03, 0.026], [0.0, 0.026]], 36), at(x + s * 1.12, 0, -1.2), 0.9, P.alu);
        }
      });
    });

    /* the follow-up, inside the bend */
    this.fill(tables.list.find((t) => t.x0 === 38.5)!, (k, g) => bubble(g, k, 41.05, 3.0, -1.12, 3.5, 0.55, this.say2, this.dots2));

    /* where the wheel was: a table, a lamp, a stool, nothing to turn */
    this.fill(tables.list.find((t) => t.x0 === 23.5 && t.x1 === 26.5 && t.group.position.z > 1)!, (k, g) => {
      const x = 25.55;
      const z = 3.05;
      k.metal.add(turned([[0.0, 0], [0.27, 0], [0.27, 0.012], [0.035, 0.035], [0.03, 0.7], [0.08, 0.72], [0.0, 0.72]], 44), at(x, 0, z), 1, P.alu);
      k.paint.add(turned([[0.0, 0.715], [0.44, 0.715], [0.452, 0.728], [0.452, 0.742], [0.44, 0.752], [0.0, 0.752]], 64), at(x, 0, z), 1, P.porcelain);
      // A laptop, closed. A cup.
      k.metal.add(block(0.36, 0.018, 0.25, 0.007), at(x - 0.08, 0.763, z + 0.1, 0, 0.3, 0), 1, [0.62, 0.625, 0.64]);
      k.paint.add(turned([[0.0, 0], [0.032, 0], [0.04, 0.03], [0.043, 0.085], [0.039, 0.085], [0.034, 0.02], [0.0, 0.016]], 28), at(x + 0.26, 0.752, z + 0.16), 1, [0.09, 0.045, 0.6]);
      // The lamp: a slim arm, a small shade.
      k.metal.add(turned([[0.0, 0], [0.085, 0], [0.085, 0.012], [0.012, 0.02], [0.0, 0.02]], 32), at(x + 0.12, 0.752, z - 0.2), 1, P.alu);
      k.metal.add(rod(0.009, 0.46, 12), at(x + 0.12, 0.76, z - 0.2), 1, P.alu);
      k.metal.add(rod(0.009, 0.24, 12), at(x + 0.12, 1.21, z - 0.2, 0, 0, Math.PI / 2), 1, P.alu);
      k.paint.add(turned([[0.02, 0.1], [0.045, 0.095], [0.1, 0.0], [0.094, 0.0], [0.042, 0.084], [0.0, 0.088]], 36), at(x - 0.12, 1.12, z - 0.2), 1, P.porcelain);
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.032, 16, 12), this.lampBulb);
      bulb.position.set(x - 0.12, 1.14, z - 0.2);
      bulb.layers.set(SOFT);
      g.add(bulb);
      // A stool, pushed in.
      k.paint.add(turned([[0.0, 0.0], [0.19, 0.0], [0.2, 0.02], [0.2, 0.045], [0.18, 0.06], [0.0, 0.06]], 40), at(x + 0.62, 0.46, z + 0.3), 1, P.porcelain);
      for (let i = 0; i < 3; i++) {
        const a = (i / 3) * Math.PI * 2 + 0.5;
        k.metal.add(capsule(0.47, 0.012, 0.012, 10), at(x + 0.62 + Math.cos(a) * 0.17, 0.012, z + 0.3 + Math.sin(a) * 0.17, Math.sin(a) * -0.14, 0, Math.cos(a) * 0.14), 1, P.alu);
      }
    });
  }

  private fill(t: Table, fn: (k: Kit, g: THREE.Group) => void) {
    const g = (t.neu.children[0] as THREE.Group).children[0] as THREE.Group;
    const k = new Kit();
    fn(k, g);
    for (const key of ["paint", "metal", "matte"] as const) {
      if (k[key].empty) continue;
      const m = new THREE.Mesh(k[key].build(), KIT_MATS[key]);
      m.castShadow = m.receiveShadow = true;
      g.add(m);
    }
  }

  reprint() {
    for (const s of [this.page, this.say, this.say2, this.cal, this.quote, this.invoice]) s.board.redraw();
    this.label.redraw();
  }

  update(P: number, time: number, white: number) {
    // The loop draws itself, from the street end round, as the floor settles.
    const g = smoother(range(P, B.wave[0] + 0.24, B.settle[1] - 0.06));
    this.beam.visible = g > 0;
    if (g > 0) {
      for (const geo of this.beamGeo) {
        const n = geo.getAttribute("position").count;
        geo.setDrawRange(0, Math.floor((n * g) / 6) * 6);
      }
      const m = _m;
      this.posts.forEach((p, i) => {
        const k = smooth(range(g, p.s, p.s + 0.06));
        m.copy(p.m);
        const e = m.elements;
        e[5] *= Math.max(1e-3, k);
        this.postMesh.setMatrixAt(i, m);
      });
      this.postMesh.instanceMatrix.needsUpdate = true;
    }
    if (P < B.wave[0]) return;

    for (const s of [this.page, this.say, this.say2, this.cal, this.quote, this.invoice]) s.mat.color.setScalar(white);
    // The light in the beam breathes, and runs a little brighter as Sam's tile passes each station.
    const br = 1 + 0.12 * Math.sin(time * 1.1);
    this.light.color.setRGB(0.105, 0.047, 0.871).multiplyScalar(3.0 * br);
    this.halo.color.setRGB(0.105, 0.047, 0.871).multiplyScalar(1.5 + 0.5 * Math.sin(time * 1.6));

    this.page.board.draw(P > B.nTap && P < B.nPass + 0.1 ? "p1" : "p0", (c) => drawPageNew(c, P > B.nTap && P < B.nPass + 0.1 ? 1 : 0));

    /* the assistant */
    const show = (a: number) => Math.round(smooth(range(P, a, a + 0.2)) * 20) / 20;
    let s: Say = { k: "dots", a: 0 };
    if (P >= B.nReply && P < B.nNight[0] + 0.02) s = { k: "reply", show: show(B.nReply), pick: P >= B.nPick ? 1 : 0 };
    else if (P >= B.nAsk && P < B.nMorning + 0.1) s = { k: "night", show: show(B.nAsk + 0.04) };
    this.say.board.draw(JSON.stringify(s), (c) => drawBubble(c, s));
    this.typing(this.dots, s.k === "dots", time);

    /* the platform */
    const st = (a: number, b: number) => Math.round(range(P, a, b) * 24) / 24;
    const kc = st(B.nBook, B.nBook + 0.16);
    this.cal.board.draw(`c${kc}`, (c) => drawCalendar(c, kc));
    const kq = st(B.nQuote, B.nQuote + 0.24);
    this.quote.board.draw(`q${kq}|${P >= B.nAccept}`, (c) => drawDoc(c, "quote", kq, P >= B.nAccept ? 1 : 0));
    const ki = st(B.nInvoice, B.nInvoice + 0.2);
    this.invoice.board.draw(`i${ki}|${P >= B.nPaid}`, (c) => drawDoc(c, "invoice", ki, P >= B.nPaid ? 1 : 0));

    /* the follow-up */
    let s2: Say = { k: "dots", a: 0 };
    if (P >= B.nStars[0] - 0.2 && P < B.nYear[0] + 0.12) s2 = { k: "review", n: Math.floor(range(P, ...B.nStars) * 5.99) };
    else if (P >= B.nRemind && P < 26.2) s2 = { k: "year", tap: P >= B.nBooked ? 1 : 0 };
    this.say2.board.draw(JSON.stringify(s2), (c) => drawBubble(c, s2));
    this.typing(this.dots2, s2.k === "dots", time);

    this.lamp = 1 - smooth(range(P, B.nLamp, B.nLamp + 0.02));
    this.lampBulb.color.setRGB(1, 0.78, 0.52).multiplyScalar(0.7 + 7 * this.lamp);
  }

  private typing(d: THREE.Mesh[], on: boolean, time: number) {
    d.forEach((o, i) => {
      o.visible = on;
      const k = Math.max(0, Math.sin(time * 4.2 - i * 0.85));
      o.position.y = 3.02 + 0.13 * k;
      o.scale.setScalar(0.86 + 0.2 * k);
    });
  }
}
const _m = new THREE.Matrix4();

/** The shelf for what needs a person. */
export const SHELF = { x: 20.7, z: 0.98, y: 1.03 };
export type { Table };
