// A small rigid-body world for a pile of stones: convex shapes, gravity, friction, no bounce.
// Contacts are found by separating axes and clipping, then solved with sequential impulses
// that start from the last step's answer, which is what lets a pile come to rest and stay
// there. When everything has been still for a moment the world goes to sleep and costs nothing.

const STEP = 1 / 120, SPINS = 10, SLOP = 0.4, PUSH = 0.18;

/** A stone's outline: a rounded box with a few soft bumps, different for each seed.
 *  Radius in direction a, in a space where the stone is 2 by 2. The shader draws the same one. */
export function pebble(seed) {
  const r = (n) => { const x = Math.sin(seed * 127.1 + n * 311.7) * 43758.5453; return x - Math.floor(x); };
  return { n: 2.5 + r(1) * 0.7, a: [0.035 * (r(2) - 0.5) * 2, 0.045 * (0.5 + r(3) * 0.5), 0.03 * (0.4 + r(4) * 0.6)], p: [r(5) * 6.283, r(6) * 6.283, r(7) * 6.283] };
}
export function radius(s, a) {
  const c = Math.abs(Math.cos(a)), d = Math.abs(Math.sin(a));
  return (c ** s.n + d ** s.n) ** (-1 / s.n) * (0.95 + s.a[0] * Math.cos(a + s.p[0]) + s.a[1] * Math.cos(2 * a + s.p[1]) + s.a[2] * Math.cos(3 * a + s.p[2]));
}
export const outline = (s, hw, hh, n = 14) => hull(Array.from({ length: n }, (_, i) => { const a = (i / n) * Math.PI * 2, r = radius(s, a); return [Math.cos(a) * r * hw, Math.sin(a) * r * hh]; }));

/** Convex hull, clockwise on a screen (y down), which makes the normals point out. */
export function hull(pts) {
  const p = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const side = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list) => { const h = []; for (const q of list) { while (h.length > 1 && side(h.at(-2), h.at(-1), q) <= 0) h.pop(); h.push(q); } h.pop(); return h; };
  return [...half(p), ...half(p.reverse())];
}

export function world({ gravity = 2600, friction = 0.62 } = {}) {
  const bodies = [], walls = [];
  let pairs = new Map(), quiet = 0, asleep = false, left = 0, ids = 0;

  /** pts: outline around the body's centre of mass. */
  function add({ pts, x, y, a = 0, vx = 0, vy = 0, w = 0, density = 1, upright = 0, ...rest }) {
    let area = 0, inertia = 0;
    for (let i = 0; i < pts.length; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[(i + 1) % pts.length], c = x0 * y1 - x1 * y0;
      area += c / 2;
      inertia += (c * (x0 * x0 + x0 * x1 + x1 * x1 + y0 * y0 + y0 * y1 + y1 * y1)) / 12;
    }
    const m = Math.abs(area) * density * 1e-3, I = Math.abs(inertia) * density * 1e-3;
    const normals = pts.map(([x0, y0], i) => { const [x1, y1] = pts[(i + 1) % pts.length], ex = x1 - x0, ey = y1 - y0, l = Math.hypot(ex, ey) || 1; return [ey / l, -ex / l]; });
    const b = { pts, normals, wp: pts.map((p) => [...p]), wn: normals.map((n) => [...n]), r: Math.max(...pts.map((p) => Math.hypot(...p))), x, y, a, vx, vy, w, im: 1 / m, ii: 1 / I, m, upright, id: ids++, hold: null, on: true, ...rest };
    place(b);
    bodies.push(b);
    asleep = false; quiet = 0;
    return b;
  }
  const place = (b) => {
    const c = Math.cos(b.a), s = Math.sin(b.a);
    for (let i = 0; i < b.pts.length; i++) {
      const [px, py] = b.pts[i], [nx, ny] = b.normals[i];
      b.wp[i][0] = b.x + c * px - s * py; b.wp[i][1] = b.y + s * px + c * py;
      b.wn[i][0] = c * nx - s * ny; b.wn[i][1] = s * nx + c * ny;
    }
  };
  /** A flat, endless wall: everything stays on the side its normal points to. */
  const wall = (nx, ny, d) => { const w = { nx, ny, d }; walls.push(w); return w; };

  const deepest = (A, B) => {
    let best = -Infinity, at = 0;
    for (let i = 0; i < A.wp.length; i++) {
      const [nx, ny] = A.wn[i], [ax, ay] = A.wp[i];
      let min = Infinity;
      for (const [bx, by] of B.wp) { const d = (bx - ax) * nx + (by - ay) * ny; if (d < min) min = d; }
      if (min > best) { best = min; at = i; if (best > 0) return [best, at]; }
    }
    return [best, at];
  };
  function touch(A, B, out) {
    const dx = B.x - A.x, dy = B.y - A.y, rr = A.r + B.r;
    if (dx * dx + dy * dy > rr * rr) return;
    const [sa, ia] = deepest(A, B);
    if (sa > 0) return;
    const [sb, ib] = deepest(B, A);
    if (sb > 0) return;
    const flip = sb > sa * 0.95 + 0.05, R = flip ? B : A, I = flip ? A : B, e = flip ? ib : ia;
    const [nx, ny] = R.wn[e], v1 = R.wp[e], v2 = R.wp[(e + 1) % R.wp.length];
    // the other body's face that looks most against it
    let k = 0, dot = Infinity;
    for (let i = 0; i < I.wn.length; i++) { const d = I.wn[i][0] * nx + I.wn[i][1] * ny; if (d < dot) { dot = d; k = i; } }
    let p = [I.wp[k], I.wp[(k + 1) % I.wp.length]].map((q) => [...q]);
    const tx = -ny, ty = nx;
    const clip = (list, cx, cy, sx, sy) => {
      const d = list.map(([x, y]) => (x - cx) * sx + (y - cy) * sy), o = [];
      if (d[0] >= 0) o.push(list[0]);
      if (d[1] >= 0) o.push(list[1]);
      if (d[0] * d[1] < 0) { const t = d[0] / (d[0] - d[1]); o.push([list[0][0] + t * (list[1][0] - list[0][0]), list[0][1] + t * (list[1][1] - list[0][1])]); }
      return o;
    };
    const dir = (v2[0] - v1[0]) * tx + (v2[1] - v1[1]) * ty > 0 ? 1 : -1;
    p = clip(p, v1[0], v1[1], tx * dir, ty * dir);
    if (p.length < 2) return;
    p = clip(p, v2[0], v2[1], -tx * dir, -ty * dir);
    if (p.length < 2) return;
    p.forEach(([x, y], i) => {
      const depth = -((x - v1[0]) * nx + (y - v1[1]) * ny);
      if (depth >= -0.2) out.push({ A, B, x, y, nx: flip ? -nx : nx, ny: flip ? -ny : ny, depth, key: `${A.id}:${B.id}:${flip ? 1 : 0}${e}:${k}:${i}`, jn: 0, jt: 0 });
    });
  }

  function step(dt) {
    const hits = [];
    for (const b of bodies) if (b.on && !b.fixed) {
      b.vy += gravity * dt;
      if (b.upright) { const lean = Math.atan2(Math.sin(b.a), Math.cos(b.a)); b.w += (-lean * b.upright - b.w * 3) * dt; }
      if (b.soft > 0 && b.met) {
        // Fresh off a throw: it lands dead, the way a stone does in sand.
        const k = Math.exp(-26 * dt);
        b.vx *= k; b.w *= k; b.soft -= dt;
      }
      if (b.hold) {
        // Held by the pointer: a stiff, damped pull on the point it was picked up at.
        const c = Math.cos(b.a), s = Math.sin(b.a), rx = c * b.hold.lx - s * b.hold.ly, ry = s * b.hold.lx + c * b.hold.ly;
        const ex = b.hold.x - (b.x + rx), ey = b.hold.y - (b.y + ry);
        const vx = b.vx - b.w * ry, vy = b.vy + b.w * rx, k = 1 / (b.im + (rx * rx + ry * ry) * b.ii);
        const max = b.m * gravity * 14 * dt;
        let jx = (ex * 22 - vx) * k * 0.55, jy = (ey * 22 - vy) * k * 0.55;
        const l = Math.hypot(jx, jy);
        if (l > max) { jx *= max / l; jy *= max / l; }
        b.vx += jx * b.im; b.vy += jy * b.im; b.w += (rx * jy - ry * jx) * b.ii; b.w *= 0.985;
      }
    }
    for (let i = 0; i < bodies.length; i++) {
      const A = bodies[i];
      if (!A.on) continue;
      for (let j = i + 1; j < bodies.length; j++) if (bodies[j].on && !(A.fixed && bodies[j].fixed)) touch(A, bodies[j], hits);
      if (A.fixed) continue;
      walls.forEach((w, n) => {
        if ((A.x * w.nx + A.y * w.ny - w.d) > A.r) return;
        A.wp.forEach(([x, y], i) => { const d = x * w.nx + y * w.ny - w.d; if (d < 0.2) hits.push({ A: null, B: A, x, y, nx: w.nx, ny: w.ny, depth: -d, key: `w${n}:${A.id}:${i}`, jn: 0, jt: 0 }); });
      });
    }
    const now = new Map();
    for (const c of hits) {
      const { A, B, nx, ny } = c, tx = -ny, ty = nx;
      c.rax = A ? c.x - A.x : 0; c.ray = A ? c.y - A.y : 0; c.rbx = c.x - B.x; c.rby = c.y - B.y;
      const ima = A && !A.fixed ? A.im : 0, iia = A && !A.fixed ? A.ii : 0, imb = B.fixed ? 0 : B.im, iib = B.fixed ? 0 : B.ii;
      const an = c.rax * ny - c.ray * nx, bn = c.rbx * ny - c.rby * nx, at = c.rax * ty - c.ray * tx, bt = c.rbx * ty - c.rby * tx;
      c.mn = 1 / (ima + imb + an * an * iia + bn * bn * iib);
      c.mt = 1 / (ima + imb + at * at * iia + bt * bt * iib);
      c.push = (PUSH / dt) * Math.max(0, c.depth - SLOP);
      B.met = true; if (A) A.met = true;
      const old = pairs.get(c.key);
      if (old) { c.jn = old.jn; c.jt = old.jt; apply(c, c.jn * nx + c.jt * tx, c.jn * ny + c.jt * ty); }
      else if (c.depth > 0) { const v = -relative(c, nx, ny); if (v > 260) api.onHit?.(c.x, c.y, v, B, A); }
      now.set(c.key, c);
    }
    for (let k = 0; k < SPINS; k++) for (const c of hits) {
      const { nx, ny } = c, tx = -ny, ty = nx, f = friction;
      let j = -relative(c, tx, ty) * c.mt;
      const t = Math.max(-f * c.jn, Math.min(f * c.jn, c.jt + j));
      j = t - c.jt; c.jt = t; apply(c, j * tx, j * ty);
      j = (-relative(c, nx, ny) + c.push) * c.mn;
      const n = Math.max(0, c.jn + j);
      j = n - c.jn; c.jn = n; apply(c, j * nx, j * ny);
    }
    pairs = now;
    let fast = 0;
    for (const b of bodies) if (b.on && !b.fixed) {
      b.vx *= 0.9992; b.vy *= 0.9992; b.w *= 0.996;
      b.x += b.vx * dt; b.y += b.vy * dt; b.a += b.w * dt;
      fast = Math.max(fast, Math.abs(b.vx) + Math.abs(b.vy) + Math.abs(b.w) * b.r * 0.6, b.hold ? 99 : 0);
      place(b);
    }
    quiet = fast < 14 ? quiet + dt : 0;
    if (quiet > 0.35) { asleep = true; for (const b of bodies) b.vx = b.vy = b.w = 0; }
  }
  const relative = ({ A, B, rax, ray, rbx, rby }, nx, ny) => {
    let x = B.vx - B.w * rby, y = B.vy + B.w * rbx;
    if (A) { x -= A.vx - A.w * ray; y -= A.vy + A.w * rax; }
    return x * nx + y * ny;
  };
  const apply = ({ A, B, rax, ray, rbx, rby }, jx, jy) => {
    if (A && !A.fixed) { A.vx -= jx * A.im; A.vy -= jy * A.im; A.w -= (rax * jy - ray * jx) * A.ii; }
    if (!B.fixed) { B.vx += jx * B.im; B.vy += jy * B.im; B.w += (rbx * jy - rby * jx) * B.ii; }
  };

  const api = {
    bodies, walls, add, wall, place, onHit: null,
    /** Take a body out of the world. */
    take(b) { bodies.splice(bodies.indexOf(b), 1); api.wake(); },
    /** Move time on. Returns true while anything is moving. */
    tick(dt) {
      if (asleep) return false;
      left = Math.min(left + dt, STEP * 6);
      while (left >= STEP) { step(STEP); left -= STEP; if (asleep) break; }
      return !asleep;
    },
    /** Run ahead until it rests (or time is up), without showing it. */
    settle(seconds = 6) { const hit = api.onHit; api.onHit = null; for (let t = 0; t < seconds && !asleep; t += STEP) step(STEP); api.onHit = hit; },
    wake() { asleep = false; quiet = 0; },
    get asleep() { return asleep; },
    /** The body under a point, the last one drawn first. */
    at(x, y, grow = 0) {
      for (let i = bodies.length - 1; i >= 0; i--) {
        const b = bodies[i];
        if (b.on && !b.fixed && b.wp.every(([px, py], k) => (x - px) * b.wn[k][0] + (y - py) * b.wn[k][1] <= grow)) return b;
      }
      return null;
    },
    grab(b, x, y) { const c = Math.cos(-b.a), s = Math.sin(-b.a), dx = x - b.x, dy = y - b.y; b.hold = { lx: c * dx - s * dy, ly: s * dx + c * dy, x, y }; api.wake(); },
    /** How far two bodies overlap at worst. For the tests. */
    overlap() { let worst = 0; const out = []; for (let i = 0; i < bodies.length; i++) for (let j = i + 1; j < bodies.length; j++) touch(bodies[i], bodies[j], out); for (const c of out) worst = Math.max(worst, c.depth); return worst; },
  };
  return api;
}
