import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";

/**
 * THE FACTORY'S PARTS: crisp blocks with a hair of chamfer on every edge (it
 * is what catches a line of light), turned forms, and profiles swept along a
 * path (belts, rails, the new line's beam). Every part carries an occlusion
 * value per vertex (`aAO`), darkest where it meets the floor, and its colour,
 * so a whole station is a draw call or two.
 */

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const _q = new THREE.Quaternion();
const _e = new THREE.Euler();
const _p = new THREE.Vector3();
const _n = new THREE.Vector3();

/** A matrix from a position, Euler angles (XYZ) and a scale. */
export function at(x: number, y: number, z: number, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1, out = new THREE.Matrix4()) {
  _q.setFromEuler(_e.set(rx, ry, rz));
  return out.compose(_p.set(x, y, z), _q, V(sx, sy, sz));
}

/**
 * A box w x h x d, its edges chamfered by r (flat 45-degree facets). Built at
 * its real size so the chamfer is the same everywhere; cached by size.
 */
const boxes = new Map<string, THREE.BufferGeometry>();
export function block(w: number, h: number, d: number, r = 0.012): THREE.BufferGeometry {
  r = Math.min(r, w * 0.3, h * 0.3, d * 0.3);
  const key = `${w.toFixed(4)}|${h.toFixed(4)}|${d.toFixed(4)}|${r.toFixed(4)}`;
  const hit = boxes.get(key);
  if (hit) return hit;
  if (r <= 0) {
    const g = new THREE.BoxGeometry(w, h, d).toNonIndexed();
    g.deleteAttribute("uv");
    boxes.set(key, g);
    return g;
  }
  const H = [w / 2, h / 2, d / 2];
  const I = H.map((v) => Math.max(0, v - r));
  const pos: number[] = [];
  const nrm: number[] = [];
  const tri = (a: number[], b: number[], c: number[], n: number[]) => {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    const cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
    const flip = cx * n[0] + cy * n[1] + cz * n[2] < 0;
    for (const p of flip ? [a, c, b] : [a, b, c]) {
      pos.push(p[0], p[1], p[2]);
      nrm.push(n[0], n[1], n[2]);
    }
  };
  const quad = (a: number[], b: number[], c: number[], e: number[], n: number[]) => {
    tri(a, b, c, n);
    tri(a, c, e, n);
  };
  const pt = (axis: number[], vals: number[]) => {
    const o = [0, 0, 0];
    axis.forEach((ax, i) => (o[ax] = vals[i]));
    return o;
  };
  for (let a = 0; a < 3; a++)
    for (const s of [-1, 1]) {
      const b = (a + 1) % 3;
      const c = (a + 2) % 3;
      const n = [0, 0, 0];
      n[a] = s;
      const P = (sb: number, sc: number) => pt([a, b, c], [s * H[a], sb * I[b], sc * I[c]]);
      quad(P(-1, -1), P(1, -1), P(1, 1), P(-1, 1), n);
    }
  const k = Math.SQRT1_2;
  for (let a = 0; a < 3; a++)
    for (let b = a + 1; b < 3; b++) {
      const t = 3 - a - b;
      for (const sa of [-1, 1])
        for (const sb of [-1, 1]) {
          const n = [0, 0, 0];
          n[a] = sa * k;
          n[b] = sb * k;
          const P = (fa: number, fb: number, st: number) => {
            const o = [0, 0, 0];
            o[a] = sa * fa;
            o[b] = sb * fb;
            o[t] = st * I[t];
            return o;
          };
          quad(P(H[a], I[b], -1), P(I[a], H[b], -1), P(I[a], H[b], 1), P(H[a], I[b], 1), n);
        }
    }
  for (const sx of [-1, 1])
    for (const sy of [-1, 1])
      for (const sz of [-1, 1]) {
        const n = [sx, sy, sz].map((s) => s / Math.sqrt(3));
        tri([sx * H[0], sy * I[1], sz * I[2]], [sx * I[0], sy * H[1], sz * I[2]], [sx * I[0], sy * I[1], sz * H[2]], n);
      }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(nrm, 3));
  boxes.set(key, g);
  return g;
}

/** A turned form: a profile of [radius, height] points about +Y, smooth normals. */
export function turned(profile: [number, number][], seg = 32): THREE.BufferGeometry {
  const g = new THREE.LatheGeometry(
    profile.map(([r, y]) => new THREE.Vector2(Math.max(1e-4, r), y)),
    seg
  );
  g.deleteAttribute("uv");
  return g.toNonIndexed();
}

/** A capsule from (0,0,0) up +Y to (0,len,0): radius r0 at the start, r1 at the end. */
export function capsule(len: number, r0: number, r1: number, seg = 20): THREE.BufferGeometry {
  const pts: [number, number][] = [];
  const N = 6;
  for (let k = 0; k <= N; k++) {
    const a = -Math.PI / 2 + (k / N) * (Math.PI / 2);
    pts.push([r0 * Math.cos(a), r0 * Math.sin(a)]);
  }
  for (let k = 0; k <= N; k++) {
    const a = (k / N) * (Math.PI / 2);
    pts.push([r1 * Math.cos(a), len + r1 * Math.sin(a)]);
  }
  return turned(pts, seg);
}

/** A cylinder along +Y from 0 to h, radius r (closed). */
export function rod(r: number, h: number, seg = 16): THREE.BufferGeometry {
  const g = new THREE.CylinderGeometry(r, r, h, seg, 1, false);
  g.translate(0, h / 2, 0);
  g.deleteAttribute("uv");
  return g.toNonIndexed();
}

/** A sphere (or an ellipsoid with sx/sy/sz). */
export function ball(r: number, ws = 24, hs = 16): THREE.BufferGeometry {
  const g = new THREE.SphereGeometry(r, ws, hs);
  g.deleteAttribute("uv");
  return g.toNonIndexed();
}

/** An extruded outline (x right, y up), `depth` deep along +Z from 0, flat faces. */
export function slab(outline: [number, number][], depth: number, bevel = 0): THREE.BufferGeometry {
  const s = new THREE.Shape(outline.map(([x, y]) => new THREE.Vector2(x, y)));
  const g = new THREE.ExtrudeGeometry(s, {
    depth: depth - bevel * 2,
    bevelEnabled: bevel > 0,
    bevelThickness: bevel,
    bevelSize: bevel,
    bevelSegments: 1,
    curveSegments: 12,
  });
  if (bevel > 0) g.translate(0, 0, bevel);
  g.deleteAttribute("uv");
  return g.index ? g.toNonIndexed() : g;
}

/** A rounded rectangle outline (x right, y up), centred, `n` points per corner. */
export function roundRect(w: number, h: number, r: number, n = 8): [number, number][] {
  r = Math.min(r, w / 2, h / 2);
  const out: [number, number][] = [];
  const corners: [number, number, number][] = [
    [w / 2 - r, h / 2 - r, 0],
    [-w / 2 + r, h / 2 - r, Math.PI / 2],
    [-w / 2 + r, -h / 2 + r, Math.PI],
    [w / 2 - r, -h / 2 + r, (3 * Math.PI) / 2],
  ];
  for (const [cx, cy, a0] of corners)
    for (let k = 0; k <= n; k++) {
      const a = a0 + (k / n) * (Math.PI / 2);
      out.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
    }
  return out;
}

/** A rounded slab w x h, `t` thick, centred, its face toward +Z (a phone, a card). */
export function tablet(w: number, h: number, t: number, r: number, bevel = 0.004, corner = 10): THREE.BufferGeometry {
  const g = slab(roundRect(w, h, r, corner), t, Math.min(bevel, t * 0.3));
  g.translate(0, 0, -t / 2);
  return g;
}

/** The same shape with its corners shared: a vertex used by several triangles is worked out once. */
export function shared(g: THREE.BufferGeometry): THREE.BufferGeometry {
  if (g.index) return g;
  const names = Object.keys(g.attributes);
  const src = names.map((n) => g.getAttribute(n) as THREE.BufferAttribute);
  const seen = new Map<string, number>();
  const keep: number[] = [];
  const index: number[] = [];
  for (let i = 0; i < src[0].count; i++) {
    let k = "";
    for (const a of src) for (let e = 0; e < a.itemSize; e++) k += Math.round(a.array[i * a.itemSize + e] * 1e5) + ",";
    let at = seen.get(k);
    if (at === undefined) {
      seen.set(k, (at = keep.length));
      keep.push(i);
    }
    index.push(at);
  }
  const o = new THREE.BufferGeometry();
  names.forEach((n, j) => {
    const a = src[j];
    const Kind = a.array.constructor as new (n: number) => Float32Array;
    const v = new Kind(keep.length * a.itemSize);
    keep.forEach((i, t) => {
      for (let e = 0; e < a.itemSize; e++) v[t * a.itemSize + e] = a.array[i * a.itemSize + e];
    });
    o.setAttribute(n, new THREE.BufferAttribute(v, a.itemSize, a.normalized));
  });
  o.setIndex(index);
  return o;
}

/**
 * Bake an occlusion value into every vertex: the given function of the
 * vertex's position and normal (in the geometry's own frame), 0 dark … 1 open.
 */
export function bakeAO(g: THREE.BufferGeometry, fn: (p: THREE.Vector3, n: THREE.Vector3) => number) {
  const pos = g.getAttribute("position");
  const nor = g.getAttribute("normal");
  const ao = new Float32Array(pos.count);
  for (let i = 0; i < pos.count; i++) {
    _p.fromBufferAttribute(pos, i);
    if (nor) _n.fromBufferAttribute(nor, i);
    else _n.set(0, 1, 0);
    ao[i] = fn(_p, _n);
  }
  g.setAttribute("aAO", new THREE.BufferAttribute(ao, 1));
  return g;
}

/**
 * A batch: parts added with their place and occlusion, merged into one
 * geometry per material (one draw call for a whole house, a whole room).
 */
export class Batch {
  private parts: THREE.BufferGeometry[] = [];
  /** Add a part. `ao` is a number, a function of its (placed) vertex, or undefined (open). */
  add(geo: THREE.BufferGeometry, m?: THREE.Matrix4 | null, ao?: number | ((p: THREE.Vector3, n: THREE.Vector3) => number), color?: [number, number, number]) {
    let g = geo.index ? geo.toNonIndexed() : geo.clone();
    for (const name of Object.keys(g.attributes)) if (name !== "position" && name !== "normal") g.deleteAttribute(name);
    if (!g.getAttribute("normal")) g.computeVertexNormals();
    if (m) g.applyMatrix4(m);
    if (typeof ao === "function") bakeAO(g, ao);
    else {
      const a = new Float32Array(g.getAttribute("position").count).fill(ao ?? 1);
      g.setAttribute("aAO", new THREE.BufferAttribute(a, 1));
    }
    const n = g.getAttribute("position").count;
    const c = new Float32Array(n * 3);
    const [r, gg, b] = color ?? [1, 1, 1];
    for (let i = 0; i < n; i++) {
      c[i * 3] = r;
      c[i * 3 + 1] = gg;
      c[i * 3 + 2] = b;
    }
    g.setAttribute("color", new THREE.BufferAttribute(c, 3));
    this.parts.push(g);
    g = null as unknown as THREE.BufferGeometry;
    return this;
  }
  get empty() {
    return this.parts.length === 0;
  }
  build(): THREE.BufferGeometry {
    const g = this.parts.length ? mergeGeometries(this.parts)! : new THREE.BufferGeometry();
    this.parts = [];
    g.computeBoundingSphere();
    g.computeBoundingBox();
    return g;
  }
}


export { mergeGeometries };

/**
 * A profile swept along a path: `right` and `up` give the frame at each point,
 * the profile is a closed outline in that frame (counter-clockwise, looking
 * along the path's back). Flat across the profile's edges, smooth along the way.
 */
export function sweep(path: THREE.Vector3[], right: THREE.Vector3[], up: THREE.Vector3[], profile: [number, number][], caps = true): THREE.BufferGeometry {
  const pos: number[] = [];
  const nor: number[] = [];
  const p = (i: number, k: number, o: THREE.Vector3) => o.copy(path[i]).addScaledVector(right[i], profile[k][0]).addScaledVector(up[i], profile[k][1]);
  const A = V(0, 0, 0), B = V(0, 0, 0), C = V(0, 0, 0), D = V(0, 0, 0), n0 = V(0, 0, 0), n1 = V(0, 0, 0);
  const push = (a: THREE.Vector3, n: THREE.Vector3) => {
    pos.push(a.x, a.y, a.z);
    nor.push(n.x, n.y, n.z);
  };
  const m = profile.length;
  for (let i = 0; i < path.length - 1; i++)
    for (let k = 0; k < m; k++) {
      const k2 = (k + 1) % m;
      const dx = profile[k2][0] - profile[k][0];
      const dy = profile[k2][1] - profile[k][1];
      const l = Math.hypot(dx, dy) || 1;
      n0.set(0, 0, 0).addScaledVector(right[i], dy / l).addScaledVector(up[i], -dx / l).normalize();
      n1.set(0, 0, 0).addScaledVector(right[i + 1], dy / l).addScaledVector(up[i + 1], -dx / l).normalize();
      p(i, k, A);
      p(i, k2, B);
      p(i + 1, k2, C);
      p(i + 1, k, D);
      // Whichever way the path runs, wind each face to look the way its normal points.
      const wind = _n.subVectors(B, A).cross(_p.subVectors(C, A)).dot(n0) >= 0;
      const tri = (a: THREE.Vector3, na: THREE.Vector3, b: THREE.Vector3, nb: THREE.Vector3, c: THREE.Vector3, nc: THREE.Vector3) => {
        push(a, na);
        push(wind ? b : c, wind ? nb : nc);
        push(wind ? c : b, wind ? nc : nb);
      };
      tri(A, n0, B, n0, C, n1);
      tri(A, n0, C, n1, D, n1);
    }
  if (caps)
    for (const i of [0, path.length - 1]) {
      const j = i === 0 ? 1 : i - 1;
      const n = V(0, 0, 0).subVectors(path[i], path[j]).normalize();
      for (let k = 1; k < m - 1; k++) {
        p(i, 0, A);
        p(i, k, B);
        p(i, k + 1, C);
        const wind = _n.subVectors(B, A).cross(_p.subVectors(C, A)).dot(n) >= 0;
        push(A, n);
        push(wind ? B : C, n);
        push(wind ? C : B, n);
      }
    }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  return g;
}

/** A rectangle's outline with its corners cut by `c`, centred on (0, y). */
export function cutRect(w: number, h: number, c: number, y = 0): [number, number][] {
  const a = w / 2;
  const b = h / 2;
  return [
    [a - c, y - b],
    [a, y - b + c],
    [a, y + b - c],
    [a - c, y + b],
    [-a + c, y + b],
    [-a, y + b - c],
    [-a, y - b + c],
    [-a + c, y - b],
  ];
}

/** A run in the x/y plane at a depth z (a belt's rail), as a path and its frame. */
export function run(x0: number, x1: number, step: number, y: (x: number) => number, z: number) {
  const n = Math.max(1, Math.ceil((x1 - x0) / step));
  const path: THREE.Vector3[] = [];
  const right: THREE.Vector3[] = [];
  const up: THREE.Vector3[] = [];
  for (let i = 0; i <= n; i++) {
    const x = x0 + ((x1 - x0) * i) / n;
    const d = (y(x + 0.02) - y(x - 0.02)) / 0.04;
    path.push(V(x, y(x), z));
    right.push(V(0, 0, 1));
    up.push(V(-d, 1, 0).normalize());
  }
  return { path, right, up };
}
