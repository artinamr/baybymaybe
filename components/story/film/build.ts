import * as THREE from "three";
import { at, block, cutRect, rod, roundRect, run, sweep, turned } from "./model";
import { P } from "./mats";
import { PAGE } from "./faces";
import type { Kit } from "./tables";

/** Shapes both factories are built from. */

type Pt = [number, number];
const pathOf = (pts: Pt[]) => {
  const p = new THREE.Path();
  pts.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y)));
  p.closePath();
  return p;
};
export const shapeOf = (pts: Pt[], holes: Pt[][] = []) => {
  const s = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y)));
  for (const h of holes) s.holes.push(pathOf(h));
  return s;
};
/** A plate of any outline (holes and all), `t` thick, centred in z, its edge rounded over. */
export function plate(pts: Pt[], holes: Pt[][], t: number, bevel: number, seg = 3): THREE.BufferGeometry {
  const g = new THREE.ExtrudeGeometry(shapeOf(pts, holes), { depth: t - bevel * 2, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: seg, curveSegments: 10 });
  g.translate(0, 0, -t / 2 + bevel);
  g.deleteAttribute("uv");
  return g;
}
/** A flat face of any outline, its texture running over (w, h) centred, down the page. */
export function face(pts: Pt[], holes: Pt[][], w: number, h: number): THREE.BufferGeometry {
  const g = new THREE.ShapeGeometry(shapeOf(pts, holes), 10);
  const p = g.getAttribute("position");
  const uv = g.getAttribute("uv") as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / w + 0.5, 0.5 - p.getY(i) / h);
  return g;
}

/* ---- the phone as tall as a door ------------------------------------------------ */

export const PHONE = { w: 1.95, h: 3.9, sw: 1.79, sh: 3.58 };
const pt = PHONE.sh / PAGE.h;
/** The doorway, in the phone's own frame (its middle at 0, 0). */
export const DOOR = {
  x0: (PAGE.door.x - PAGE.w / 2) * pt,
  x1: (PAGE.door.x + PAGE.door.w - PAGE.w / 2) * pt,
  y1: (PAGE.h / 2 - PAGE.door.y) * pt,
  y0: (PAGE.h / 2 - PAGE.door.y - PAGE.door.h) * pt,
};
const door = (grow: number): Pt[] => roundRect(DOOR.x1 - DOOR.x0 + grow * 2, DOOR.y1 - DOOR.y0 + grow * 2, 0.07, 5).map(([x, y]) => [x + (DOOR.x0 + DOOR.x1) / 2, y + (DOOR.y0 + DOOR.y1) / 2]);
export const phoneBody = (t: number) => plate(roundRect(PHONE.w, PHONE.h, 0.26, 10), [door(0).reverse()], t, 0.03);
/** The back of it: two lenses in a raised square, high on one side (in the phone's own frame, facing -z). */
export function phoneBack(k: Kit, m: THREE.Matrix4, t: number, body: [number, number, number], glass: [number, number, number]) {
  const z = -t / 2 - 0.02;
  k.metal.add(plate(roundRect(0.74, 0.74, 0.2, 8), [], 0.05, 0.015), at(0.5, 1.42, z).premultiply(m), 1, body);
  for (const [x, y] of [
    [0.34, 1.58],
    [0.66, 1.26],
  ]) {
    k.metal.add(turned([[0.0, 0], [0.145, 0], [0.145, 0.035], [0.12, 0.045], [0.0, 0.045]], 36), at(x, y, z - 0.02, -Math.PI / 2, 0, 0).premultiply(m), 1, body);
    k.paint.add(turned([[0.0, 0], [0.112, 0], [0.112, 0.004], [0.0, 0.004]], 36), at(x, y, z - 0.066, -Math.PI / 2, 0, 0).premultiply(m), 1, glass);
  }
}
export const phoneFace = () => face(roundRect(PHONE.sw, PHONE.sh, 0.19, 10), [door(0.004).reverse()], PHONE.sw, PHONE.sh);

/* ---- belts, legs, pulleys ---------------------------------------------------------- */

/** A length of the old belt: enamelled rails with a brass line, iron legs; returns the moving surface. */
export function belt(k: Kit, x0: number, x1: number, y: (x: number) => number, o: { legs?: number[]; ends?: [boolean, boolean] } = {}): THREE.BufferGeometry {
  for (const s of [-1, 1]) {
    const r = run(x0, x1, 0.35, y, s * 0.372);
    k.paint.add(sweep(r.path, r.right, r.up, cutRect(0.05, 0.19, 0.014, -0.075)), null, 0.95, P.enamel);
    const b = run(x0, x1, 0.35, y, s * 0.4);
    k.metal.add(sweep(b.path, b.right, b.up, cutRect(0.012, 0.018, 0.003, -0.012)), null, 1, P.brass);
  }
  // A bolt every so often along the rail.
  for (let x = Math.ceil(x0 / 0.75) * 0.75; x < x1 - 0.05; x += 0.75) k.metal.add(rod(0.016, 0.014, 8), at(x, y(x) - 0.105, 0.397, Math.PI / 2, 0, 0), 1, P.brass);
  for (const x of o.legs ?? []) {
    const h = y(x) - 0.16;
    for (const s of [-1, 1]) {
      k.matte.add(block(0.075, h, 0.075, 0.01), at(x, h / 2, s * 0.345), (p) => 0.45 + 0.55 * Math.min(1, p.y / 0.7), P.iron);
      k.matte.add(block(0.2, 0.03, 0.2, 0.008), at(x, 0.015, s * 0.345), 0.6, P.iron);
    }
    k.matte.add(block(0.05, 0.05, 0.66, 0.008), at(x, Math.min(0.32, h * 0.4), 0), 0.7, P.iron);
    k.matte.add(block(0.06, 0.09, 0.74, 0.008), at(x, h - 0.04, 0), 0.7, P.iron);
  }
  const [a, b] = o.ends ?? [false, false];
  for (const [on, x, s] of [
    [a, x0, -1],
    [b, x1, 1],
  ] as const) {
    if (!on) continue;
    k.metal.add(rod(0.085, 0.7, 20), at(x, y(x) - 0.085, -0.35, Math.PI / 2, 0, 0), 0.9, P.steel);
    for (const z of [-0.41, 0.41]) k.metal.add(rod(0.05, 0.03, 16), at(x, y(x) - 0.085, z - 0.015, Math.PI / 2, 0, 0), 1, P.brass);
    void s;
  }
  const r = run(x0, x1, 0.25, y, 0);
  return sweep(r.path, r.right, r.up, cutRect(0.68, 0.022, 0.004, -0.011));
}

/** A spoked wheel in the x/y plane, its middle at 0. */
export function wheelGeo(k: Kit, r: number, rim: number, spokes: number, m: THREE.Matrix4, colour: [number, number, number] = P.enamel) {
  const add = (b: "paint" | "metal", g: THREE.BufferGeometry, l: THREE.Matrix4 | null, c: [number, number, number], ao = 1) => k[b].add(l ? g.clone().applyMatrix4(l) : g, m, ao, c);
  const t = new THREE.TorusGeometry(r, rim, 12, 64).toNonIndexed();
  t.deleteAttribute("uv");
  add("paint", t, null, colour);
  add("metal", turned([[0.0, -0.09], [0.075, -0.09], [0.095, -0.05], [0.095, 0.05], [0.075, 0.09], [0.0, 0.09]], 24), at(0, 0, 0, Math.PI / 2, 0, 0), P.brass);
  for (let i = 0; i < spokes; i++) {
    const a = (i / spokes) * Math.PI * 2;
    const g = turned([[0.0, 0], [0.034, 0], [0.022, (r - 0.08) * 0.45], [0.027, r - 0.08], [0.0, r - 0.08]], 12);
    add("paint", g, at(Math.cos(a) * 0.08, Math.sin(a) * 0.08, 0, 0, 0, a - Math.PI / 2), colour, 0.92);
  }
}

export { at, block, rod, turned };
