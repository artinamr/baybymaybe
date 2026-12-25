import * as THREE from "three";
import { Batch, cutRect, sweep } from "./model";
import { P, SOFT, glow, part } from "./mats";
import type { Stage } from "./tables";
import { BUBBLE, Board, PAGE, SHEET, drawBubble, drawCalendar, drawDoc, drawForYou, drawPageNew, panel, type Say } from "./faces";
import { RING_LEN, X, ringAt } from "./line";
import { B } from "./script";
import { range, smooth, smoother } from "./ease";
import { lit, machine } from "./pack";
import { phoneGlass } from "./oldline";

/**
 * THE NEW LINE: the same business as one loop. White glaze, brushed metal and
 * a thread of indigo light, and the same things you know, working: the phone
 * with its page there at once, an answer as big as a wall, a calendar, a
 * quote and an invoice that fill themselves in, and at the bend a question a
 * year later that brings the customer round again. (The pieces are modelled in
 * tools/story3d/new.py; what they say is printed on their glaze.)
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

/** The bubbles: where their middles are. */
const SAY = { x: X.tray, y: 3.3, z: -1.2 };
const SAY2 = { x: 41.05, y: 3.24, z: -1.2, k: 0.9 };
const DESK = V(25.78, 0, 3.02);
/** The lamp's shade, on the table (its bulb is there; a hand goes to it at six). */
export const LAMP = V(DESK.x - 0.09, 1.25, DESK.z - 0.23);
/** The shelf for what needs a person. */
export const SHELF = { x: 20.7, z: 1.0, y: 1.06 };

type Screen = { board: Board; mat: THREE.MeshBasicMaterial };

export class NewLine {
  readonly beam: THREE.Group;
  private beamGeo: THREE.BufferGeometry[] = [];
  private posts: { m: THREE.Matrix4; s: number }[] = [];
  private postMesh: THREE.InstancedMesh;
  private light: THREE.MeshBasicMaterial;
  private page: Screen;
  private say: Screen;
  private say2: Screen;
  private cal: Screen;
  private quote: Screen;
  private invoice: Screen;
  private label: Board;
  private dots: THREE.Mesh[] = [];
  private dots2: THREE.Mesh[] = [];
  private bubbles: { g: THREE.Group; y: number; pop: number }[] = [];
  private dotMat = glow(new THREE.Color(0.105, 0.047, 0.871), 1.6);
  private lampBulb = glow(new THREE.Color(1, 0.78, 0.52), 1);
  /** 0..1 the lamp beside the owner. */
  lamp = 1;

  constructor(scene: THREE.Scene, stage: Stage) {
    const screen = (w: number, h: number, s: number, print = true): Screen => {
      const board = new Board(w, h, s);
      // Printed on the glaze: only the ink is there, the light on it is the glaze's own.
      return { board, mat: new THREE.MeshBasicMaterial({ map: board.tex, toneMapped: false, transparent: print, depthWrite: !print }) };
    };
    this.page = screen(PAGE.w, PAGE.h, 2.8, false);
    this.say = screen(BUBBLE.w, BUBBLE.h, 1.8);
    this.say2 = screen(BUBBLE.w, BUBBLE.h, 1.8);
    this.cal = screen(SHEET.w, SHEET.h, 1.7);
    this.quote = screen(SHEET.w, SHEET.h, 1.7);
    this.invoice = screen(SHEET.w, SHEET.h, 1.7);
    this.light = glow(new THREE.Color(0.105, 0.047, 0.871), 3.2);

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
    put(white, part(0.26));
    const groove = part(0.32, 1);
    for (const s of [-1, 1]) {
      put(sweep(path.map((p, i) => p.clone().addScaledVector(right[i], s * 0.511)), right, up, cutRect(0.012, 0.032, 0.002, -0.075), false), this.light, true);
      // A fine groove in the top, where the tiles' feet run.
      put(new Batch().add(sweep(path.map((p, i) => p.clone().addScaledVector(right[i], s * 0.2)), right, up, cutRect(0.05, 0.006, 0.001, 0.001), false), null, 1, P.alu).build(), groove);
    }
    scene.add(this.beam);

    /* its legs */
    const spots: { m: THREE.Matrix4; s: number }[] = [];
    const dir = V(0, 0, 0);
    for (let s = 1.6; s < RING_LEN; s += 4.6) {
      const p = V(0, 0, 0);
      ringAt(s, p, dir);
      const q = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), Math.atan2(-dir.z, dir.x));
      spots.push({ m: new THREE.Matrix4().compose(V(p.x, 0, p.z), q, V(1.15, p.y - 0.14, 1)), s: s / RING_LEN });
    }
    this.posts = spots;
    const post = machine("post");
    this.postMesh = new THREE.InstancedMesh(post.geometry, post.material, spots.length);
    this.postMesh.castShadow = this.postMesh.receiveShadow = true;
    this.postMesh.frustumCulled = false;
    this.beam.add(this.postMesh);

    /* the website */
    stage.add(X.gate, machine("nphone"), phoneGlass(this.page.mat));

    /* the assistant, and the follow-up inside the bend */
    const print = (scr: Screen, w: number, h: number, z: number) => {
      const m = new THREE.Mesh(panel(w, h), scr.mat);
      m.position.z = z;
      m.layers.set(SOFT);
      return m;
    };
    const bubble = (at: { x: number; y: number; z: number; k?: number }, scr: Screen, dots: THREE.Mesh[]) => {
      const g = new THREE.Group();
      const body = machine("bubble");
      body.material = lit();
      g.add(body, print(scr, 4.5, 2.7, 0.224));
      for (let i = 0; i < 3; i++) {
        const o = new THREE.Mesh(new THREE.SphereGeometry(0.19, 32, 24), this.dotMat);
        o.position.set((i - 1) * 0.62, 0, 0.26);
        g.add(o);
        dots.push(o);
      }
      g.position.set(at.x, at.y, at.z);
      g.scale.setScalar(at.k ?? 1);
      this.bubbles.push({ g, y: at.y, pop: 0 });
      stage.add(at.x, g);
    };
    bubble(SAY, this.say, this.dots);
    bubble(SAY2, this.say2, this.dots2);

    /* the shelf where it leaves what needs a person */
    this.label = new Board(300, 60, 2);
    this.label.draw("l", (c) => drawForYou(c, 300, 60));
    const shelf = machine("shelf");
    shelf.position.set(SHELF.x, 0, SHELF.z);
    const tag = new THREE.Mesh(panel(0.9, 0.18), new THREE.MeshBasicMaterial({ map: this.label.tex, transparent: true, depthWrite: false, toneMapped: false }));
    tag.position.set(SHELF.x, 0.92, SHELF.z + 0.278);
    tag.layers.set(SOFT);
    stage.add(SHELF.x, shelf, tag);

    /* the platform: three sheets */
    [this.cal, this.quote, this.invoice].forEach((scr, i) => {
      const s = machine("sheet");
      s.position.set(X.beds[i], 0, -1.2);
      const lean = new THREE.Group();
      lean.position.set(X.beds[i], 1.21 + 1.62, -1.2);
      lean.rotation.x = -0.05;
      lean.add(print(scr, 3.3, 2.42, 0.0875));
      stage.add(X.beds[i], s, lean);
    });

    /* where the wheel was: a table, a lamp, a chair, nothing to turn */
    const desk = machine("desk");
    desk.position.copy(DESK);
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.036, 18, 14), this.lampBulb);
    bulb.position.copy(LAMP);
    bulb.layers.set(SOFT);
    stage.add(DESK.x, desk, bulb);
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

    this.page.mat.color.setScalar(white);
    // The light in the beam breathes, and runs a little brighter as Sam's tile passes each station.
    const br = 1 + 0.12 * Math.sin(time * 1.1);
    this.light.color.setRGB(0.105, 0.047, 0.871).multiplyScalar(3.0 * br);

    this.page.board.draw(P > B.nTap && P < B.nPass + 0.1 ? "p1" : "p0", (c) => drawPageNew(c, P > B.nTap && P < B.nPass + 0.1 ? 1 : 0));

    /* the assistant */
    // (In twelfths: the bubble is printed again only while something on it moves.)
    const at = (a: number, d = 0.055) => Math.round(smooth(range(P, a, a + d)) * 12) / 12;
    let s: Say = { k: "dots" };
    if (P >= B.nReply && P < B.nNight[0] + 0.04)
      s = { k: "reply", hi: at(B.nReply), ask: at(B.nReply + 0.05), times: at(B.nReply + 0.1), pick: at(B.nPick, 0.04), out: 1 - at(B.nNight[0], 0.04) };
    else if (P >= B.nAsk && P < B.nMorning + 0.1)
      s = { k: "night", ask: at(B.nAsk), answer: at(B.nAsk + 0.1, 0.06), out: 1 - at(B.nMorning + 0.06, 0.04) };
    this.say.board.draw(JSON.stringify(s), (c) => drawBubble(c, s));
    this.typing(this.dots, 1 - Math.max(stands(P, B.nReply, B.nNight[0] + 0.04), stands(P, B.nAsk, B.nMorning + 0.1)), time);

    /* the platform */
    const st = (a: number, b: number) => Math.round(range(P, a, b) * 24) / 24;
    const kc = st(B.nBook, B.nBook + 0.16);
    this.cal.board.draw(`c${kc}`, (c) => drawCalendar(c, kc));
    const kq = st(B.nQuote, B.nQuote + 0.24);
    const ka = at(B.nAccept, 0.05);
    this.quote.board.draw(`q${kq}|${ka}`, (c) => drawDoc(c, "quote", kq, ka));
    const ki = st(B.nInvoice, B.nInvoice + 0.2);
    const kp = at(B.nPaid, 0.05);
    this.invoice.board.draw(`i${ki}|${kp}`, (c) => drawDoc(c, "invoice", ki, kp));

    /* the follow-up */
    const review = [B.nStars[0] - 0.2, B.nYear[0] + 0.12] as const;
    let s2: Say = { k: "dots" };
    if (P >= review[0] && P < review[1])
      s2 = { k: "review", hi: at(review[0]), n: Math.round(range(P, ...B.nStars) * 40) / 40, thanks: at(B.nStars[1]), out: 1 - at(review[1] - 0.04, 0.04) };
    else if (P >= B.nRemind && P < 26.2) s2 = { k: "year", hi: at(B.nRemind), ask: at(B.nRemind + 0.05), tap: at(B.nBooked, 0.04), out: 1 - at(26.16, 0.04) };
    this.say2.board.draw(JSON.stringify(s2), (c) => drawBubble(c, s2));
    this.typing(this.dots2, 1 - Math.max(stands(P, ...review), stands(P, B.nRemind, 26.2)), time);

    this.lamp = 1 - smooth(range(P, B.nLamp, B.nLamp + 0.02));
    this.lampBulb.color.setRGB(1, 0.78, 0.52).multiplyScalar(0.7 + 7 * this.lamp);
  }

  /** The three dots, while it has nothing to say (`k`: how much of them there is). */
  private typing(d: THREE.Mesh[], k0: number, time: number) {
    d.forEach((o, i) => {
      o.visible = k0 > 0.01;
      const k = Math.max(0, Math.sin(time * 4.2 - i * 0.85));
      o.position.y = 0.16 * k;
      o.scale.setScalar(Math.max(0.01, k0 * (0.86 + 0.2 * k)));
    });
  }
}
const _m = new THREE.Matrix4();
/** 0..1: words stand in a bubble from a to b (the dots go just before, and come back just after). */
const stands = (P: number, a: number, b: number) => smooth(range(P, a - 0.045, a)) * (1 - smooth(range(P, b - 0.01, b + 0.035)));
