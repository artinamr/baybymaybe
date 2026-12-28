/**
 * A SMOOTH CURVE THROUGH POINTS that never goes past one: where the points
 * rise, the curve rises, where they stand still it stands still (Fritsch and
 * Butland's slopes on cubic pieces; value and speed are continuous). The
 * film's time map runs on one, both ways; so do the tracks that go with the
 * picture (what to keep in view, the lamp, the parts you can point at).
 */
export class Curve {
  private m: ArrayLike<number>;
  /** The piece used last: a film's time moves a little at a time. */
  private k = 0;

  constructor(
    readonly x: ArrayLike<number>,
    readonly y: ArrayLike<number>,
    slopes?: ArrayLike<number>
  ) {
    const n = x.length;
    const m = new Float64Array(n);
    this.m = slopes ?? m;
    if (n < 2 || slopes) return;
    const d = (i: number) => (y[i + 1] - y[i]) / (x[i + 1] - x[i]);
    for (let i = 1; i < n - 1; i++) {
      const a = d(i - 1);
      const b = d(i);
      if (a * b <= 0) continue;
      const h0 = x[i] - x[i - 1];
      const h1 = x[i + 1] - x[i];
      const w0 = 2 * h1 + h0;
      const w1 = h1 + 2 * h0;
      m[i] = (w0 + w1) / (w0 / a + w1 / b);
    }
    // The ends: as steep as the first piece asks for, within what keeps it rising.
    const end = (d0: number, m1: number) => {
      const e = 1.5 * d0 - 0.5 * m1;
      return e * d0 <= 0 ? 0 : Math.abs(e) > 3 * Math.abs(d0) ? 3 * d0 : e;
    };
    m[0] = end(d(0), m[1]);
    m[n - 1] = end(d(n - 2), m[n - 2]);
    if (n === 2) m[0] = m[1] = d(0);
  }

  private piece(v: number, of: ArrayLike<number>) {
    const last = of.length - 2;
    let k = this.k;
    if (v >= of[k] && v <= of[k + 1]) return k;
    let a = 0;
    let b = last + 1;
    while (b - a > 1) {
      k = (a + b) >> 1;
      if (of[k] <= v) a = k;
      else b = k;
    }
    return (this.k = Math.min(a, last));
  }

  at(v: number): number {
    const { x, y, m } = this;
    const n = x.length;
    if (v <= x[0] || n < 2) return y[0];
    if (v >= x[n - 1]) return y[n - 1];
    const k = this.piece(v, x);
    const h = x[k + 1] - x[k];
    const t = (v - x[k]) / h;
    const u = 1 - t;
    return u * u * (1 + 2 * t) * y[k] + t * u * u * h * m[k] + t * t * (3 - 2 * t) * y[k + 1] - t * t * u * h * m[k + 1];
  }

  /** How fast it climbs there. */
  slope(v: number): number {
    const { x, y, m } = this;
    const n = x.length;
    if (n < 2 || v < x[0] || v > x[n - 1]) return 0;
    const k = this.piece(v, x);
    const h = x[k + 1] - x[k];
    const t = (v - x[k]) / h;
    return ((6 * t * t - 6 * t) * (y[k] - y[k + 1])) / h + (3 * t * t - 4 * t + 1) * m[k] + (3 * t * t - 2 * t) * m[k + 1];
  }

  /** Where it reaches `w` (for a curve that rises). */
  back(w: number): number {
    const { x, y } = this;
    const n = x.length;
    if (w <= y[0] || n < 2) return x[0];
    if (w >= y[n - 1]) return x[n - 1];
    const k = this.piece(w, y);
    let a = x[k];
    let b = x[k + 1];
    for (let i = 0; i < 40; i++) {
      const c = (a + b) / 2;
      if (this.at(c) < w) a = c;
      else b = c;
    }
    return (a + b) / 2;
  }
}

/**
 * Straight from key to key, with each corner taken in a curve (over a quarter
 * of the shorter road beside it, at most `reach`): it goes through what lies
 * between two keys as if they were joined with a ruler, and its speed never
 * jumps.
 */
export function road(keys: readonly (readonly [number, number])[], reach = 0.15): Curve {
  const x: number[] = [];
  const y: number[] = [];
  const m: number[] = [];
  const put = (a: number, b: number, s: number) => (x.push(a), y.push(b), m.push(s));
  const n = keys.length;
  const run = (i: number) => keys[i + 1][0] - keys[i][0];
  const slope = (i: number) => (keys[i + 1][1] - keys[i][1]) / run(i);
  put(keys[0][0], keys[0][1], n > 1 ? slope(0) : 0);
  for (let i = 1; i < n - 1; i++) {
    const r = Math.min(reach, run(i - 1) / 4, run(i) / 4);
    const a = slope(i - 1);
    const b = slope(i);
    put(keys[i][0] - r, keys[i][1] - r * a, a);
    put(keys[i][0] + r, keys[i][1] + r * b, b);
  }
  if (n > 1) put(keys[n - 1][0], keys[n - 1][1], slope(n - 2));
  return new Curve(x, y, m);
}

/** Several values over time, from keys `[t, a, b, ...]`. */
export class Track {
  private curves: Curve[];
  readonly from: number;
  readonly to: number;

  constructor(keys: readonly (readonly number[])[]) {
    const t = keys.map((k) => k[0]);
    this.curves = keys[0].slice(1).map((_, i) => new Curve(t, keys.map((k) => k[i + 1])));
    this.from = t[0];
    this.to = t[t.length - 1];
  }
  /** Value `i` at t. */
  at(t: number, i = 0): number {
    return this.curves[i].at(t);
  }
}
