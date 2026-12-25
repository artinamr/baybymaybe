import * as THREE from "three";
import { rod } from "./model";

/** Flat shapes with holes in them, and the texture running down the page. */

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
/** A flat face of any outline, its texture running over (w, h) centred, down the page. */
export function face(pts: Pt[], holes: Pt[][], w: number, h: number): THREE.BufferGeometry {
  const g = new THREE.ShapeGeometry(shapeOf(pts, holes), 10);
  const p = g.getAttribute("position");
  const uv = g.getAttribute("uv") as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / w + 0.5, 0.5 - p.getY(i) / h);
  return g;
}

export { rod };
