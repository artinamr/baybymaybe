// Stones laid like a cobbled wall, with a hole in it for the phone. A relaxed Voronoi diagram
// in a stretched space (footage is wider than it is tall); each cell is pulled in by half a
// joint and rounded off. The same numbers in give the same wall out.

/** The part of a polygon where nx*x + ny*y <= d. */
const clip = (poly, nx, ny, d) => {
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length], da = nx * a[0] + ny * a[1] - d, db = nx * b[0] + ny * b[1] - d;
    if (da <= 0) out.push(a);
    if ((da < 0 && db > 0) || (da > 0 && db < 0)) { const t = da / (da - db); out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); }
  }
  return out;
};
const middle = (p) => {
  let a = 0, x = 0, y = 0;
  for (let i = 0; i < p.length; i++) {
    const [x0, y0] = p[i], [x1, y1] = p[(i + 1) % p.length], c = x0 * y1 - x1 * y0;
    a += c; x += (x0 + x1) * c; y += (y0 + y1) * c;
  }
  return [x / (3 * a), y / (3 * a), a / 2];
};

function cells({ box: [x0, y0, x1, y1], hole, n, seed, stretch, steps }) {
  let s = seed;
  const rnd = () => ((s = (s * 48271) % 2147483647) - 1) / 2147483646;
  const B = [[x0, y0 * stretch], [x1, y0 * stretch], [x1, y1 * stretch], [x0, y1 * stretch]];
  const H = hole && [hole[0], hole[1] * stretch, hole[2], hole[3] * stretch];
  const sides = (x, y) => [H[0] - x, x - H[2], H[1] - y, y - H[3]];
  const pts = [];
  for (let tries = 0; pts.length < n; tries++) {
    const p = [x0 + rnd() * (x1 - x0), (y0 + rnd() * (y1 - y0)) * stretch];
    if ((!H || Math.max(...sides(...p)) > 6) && (tries > 4000 || pts.every((q) => Math.hypot(q[0] - p[0], q[1] - p[1]) > 20))) pts.push(p);
  }
  let out = [];
  for (let k = 0; k < steps; k++) {
    out = pts.map((p, i) => {
      let c = B;
      if (H) {                                        // keep to the side of the hole it is most on
        const d = sides(...p), m = d.indexOf(Math.max(...d));
        c = m === 0 ? clip(c, 1, 0, H[0]) : m === 1 ? clip(c, -1, 0, -H[2]) : m === 2 ? clip(c, 0, 1, H[1]) : clip(c, 0, -1, -H[3]);
      }
      for (let j = 0; j < n && c.length; j++) {
        if (j === i) continue;
        const q = pts[j], nx = q[0] - p[0], ny = q[1] - p[1];
        c = clip(c, nx, ny, (nx * (p[0] + q[0]) + ny * (p[1] + q[1])) / 2);
      }
      return c;
    });
    if (k < steps - 1) out.forEach((c, i) => { if (c.length > 2) pts[i] = middle(c); });
  }
  return out.map((c) => c.map(([x, y]) => [x, y / stretch]));
}

/** How many angles an outline is measured at: enough that a round corner is round. */
export const RAYS = 512;

/** The stone in a cell: its middle, and how far its edge is from there at every angle. */
function stone(cell, joint, round) {
  const turn = Math.sign(middle(cell)[2]) || 1;
  const pull = (by) => {
    let out = cell;
    for (let i = 0; i < cell.length; i++) {
      const [ax, ay] = cell[i], [bx, by_] = cell[(i + 1) % cell.length], l = Math.hypot(bx - ax, by_ - ay);
      if (l < 0.01) continue;
      const nx = (turn * (by_ - ay)) / l, ny = (-turn * (bx - ax)) / l;
      out = clip(out, nx, ny, nx * ax + ny * ay - by);
      if (out.length < 3) return null;
    }
    return out;
  };
  let r = round, core = null;
  while (r > 2 && !(core = pull(joint / 2 + r))) r *= 0.8;
  core ??= cell;
  const [mx, my] = middle(core), n = core.length, radii = new Float32Array(RAYS);
  let left = 0, right = 0, up = 0, down = 0;
  for (let k = 0; k < RAYS; k++) {
    const a = (k / RAYS) * Math.PI * 2, ux = Math.cos(a), uy = Math.sin(a);
    // The ray leaves through one side, moved out by the rounding, or round one corner. All of
    // those are parts of the stone, so where it leaves last is the edge.
    let best = 0;
    for (let i = 0; i < n; i++) {
      const [ax, ay] = core[i], [bx, by] = core[(i + 1) % n], l = Math.hypot(bx - ax, by - ay) || 1;
      const ox = mx - ax, oy = my - ay, b = ox * ux + oy * uy, q = b * b - (ox * ox + oy * oy - r * r);
      if (q >= 0) best = Math.max(best, Math.sqrt(q) - b);
      const nx = (turn * (by - ay)) / l, ny = (-turn * (bx - ax)) / l, along = nx * ux + ny * uy;
      if (along <= 1e-6) continue;
      const t = (r - nx * ox - ny * oy) / along, w = ((mx + ux * t - ax) * (bx - ax) + (my + uy * t - ay) * (by - ay)) / (l * l);
      if (w >= 0 && w <= 1) best = Math.max(best, t);
    }
    radii[k] = best;
    left = Math.min(left, ux * best); right = Math.max(right, ux * best);
    up = Math.min(up, uy * best); down = Math.max(down, uy * best);
  }
  // Measured from the middle of its box, so a picture that fills the box fills the stone.
  return { x: mx, y: my, radii, left, right, up, down, w: right - left, h: down - up };
}

/** How far a wall is from a good one: no slivers, nothing too square, nothing much bigger or
 *  smaller than the rest, and no scraps at the edge of what can be seen. */
function faults(list, [x0, y0, x1, y1]) {
  const area = list.map((c) => Math.abs(middle(c)[2])), mean = area.reduce((n, a) => n + a, 0) / list.length;
  return list.reduce((n, c, i) => {
    if (c.length < 3) return n + 100;
    const xs = c.map((p) => p[0]), ys = c.map((p) => p[1]), w = Math.max(...xs) - Math.min(...xs), h = Math.max(...ys) - Math.min(...ys);
    const seen = clip(clip(clip(clip(c, -1, 0, -x0), 1, 0, x1), 0, -1, -y0), 0, 1, y1), part = seen.length > 2 ? Math.abs(middle(seen)[2]) / area[i] : 0;
    const full = area[i] / (w * h), size = area[i] / mean, more = (v) => Math.max(0, v);
    return n + part * (more(w / h - 1.7) * 3 + more(h / w - 1) * 4 + more(full - 0.92) * 7 + more(0.75 - full) * 9 + more(0.62 - size) * 5 + more(size - 1.6) * 2) + (part > 0.02 && part < 0.3 ? 0.35 : 0);
  }, 0);
}

/** The best wall out of a few. `see` is the part of the box that is on the screen.
 *  @returns {{x:number, y:number, radii:Float32Array, left:number, right:number, up:number, down:number, w:number, h:number}[]} */
export function wall({ box, hole, n = 20, see = box, tries = 24, stretch = 1.35, steps = 6, joint = 10, round = 28 }) {
  let best = null, least = Infinity;
  for (let seed = 1; seed <= tries; seed++) {
    const list = cells({ box, hole, n, seed: seed * 7 + 2, stretch, steps }), bad = faults(list, see);
    if (bad < least) { least = bad; best = list; }
  }
  return best.map((c) => stone(c, joint, round));
}
