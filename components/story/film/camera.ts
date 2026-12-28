import { BASE, type FilmDoc } from "./reel";

/**
 * THE FILM'S CAMERA, if the footage came with it: where it was, which way it
 * looked and through what lens, at any moment. The picture itself doesn't need
 * it; the dust does (it hangs in the room, not on the glass), and so does time
 * between two frames (see picture.ts).
 */

/** From one camera to another: a rotation and a move (three rows of four), and the lens's half width at one metre. */
export type Step = { m: Float64Array; tx: number };

export class Camera {
  private k: Float32Array;
  private n: number;
  private up: "y" | "z";

  private constructor(buf: ArrayBuffer, n: number, up: "y" | "z") {
    this.k = new Float32Array(buf);
    this.n = n;
    this.up = up;
  }

  static async load(doc: FilmDoc, signal: AbortSignal): Promise<Camera | null> {
    if (!doc.camera) return null;
    const res = await fetch(BASE + doc.camera.file, { signal, cache: "force-cache", priority: "low" } as RequestInit);
    if (!res.ok) return null;
    const buf = await res.arrayBuffer();
    return buf.byteLength === doc.camera.keys * 36 ? new Camera(buf, doc.camera.keys, doc.camera.up) : null;
  }
  /** The first moment it knows of. */
  get from() {
    return this.k[0];
  }
  /** Which way is up in the room (the dust falls the other way). */
  get zUp() {
    return this.up === "z";
  }

  /** Place, turn (x, y, z, w) and half width at a moment. Between keys: a cubic for the place, a straight way for the turn. */
  private pose(t: number, out: Float64Array) {
    const { k, n } = this;
    let a = 0;
    let b = n - 1;
    if (t <= k[0]) b = 0;
    else if (t >= k[b * 9]) a = b;
    else
      while (b - a > 1) {
        const m = (a + b) >> 1;
        if (k[m * 9] <= t) a = m;
        else b = m;
      }
    const A = a * 9;
    const B = Math.max(a, b) * 9;
    const h = k[B] - k[A];
    const f = h > 0 ? Math.min(1, Math.max(0, (t - k[A]) / h)) : 0;
    const P = Math.max(0, a - 1) * 9;
    const Q = Math.min(n - 1, a + 2) * 9;
    for (let i = 1; i < 4; i++) {
      const m0 = k[B] > k[P] ? ((k[B + i] - k[P + i]) / (k[B] - k[P])) * h : 0;
      const m1 = k[Q] > k[A] ? ((k[Q + i] - k[A + i]) / (k[Q] - k[A])) * h : 0;
      const g = 1 - f;
      out[i - 1] = g * g * (1 + 2 * f) * k[A + i] + f * g * g * m0 + f * f * (3 - 2 * f) * k[B + i] - f * f * g * m1;
    }
    let dot = 0;
    for (let i = 4; i < 8; i++) dot += k[A + i] * k[B + i];
    const s = dot < 0 ? -1 : 1;
    let l = 0;
    for (let i = 4; i < 8; i++) {
      out[i - 1] = k[A + i] * (1 - f) + s * k[B + i] * f;
      l += out[i - 1] * out[i - 1];
    }
    l = 1 / Math.sqrt(l || 1);
    for (let i = 3; i < 7; i++) out[i] *= l;
    const fov = k[A + 8] * (1 - f) + k[B + 8] * f;
    out[7] = Math.tan((fov * Math.PI) / 360) * (16 / 9);
  }

  private a = new Float64Array(8);
  private b = new Float64Array(8);
  private ra = new Float64Array(9);
  private rb = new Float64Array(9);

  /**
   * What a thing that stands still in the room, seen at `from`, is for the camera at `to`: x right, y up, z AWAY
   * from the camera (the camera's own files look down their -z; that is turned round here).
   */
  step(from: number, to: number, out: Step): Step {
    this.pose(from, this.a);
    this.pose(to, this.b);
    turn(this.a, this.ra);
    turn(this.b, this.rb);
    const { ra, rb, a, b } = this;
    const m = out.m;
    for (let i = 0; i < 3; i++) {
      const si = i === 2 ? -1 : 1;
      for (let j = 0; j < 3; j++) {
        const sj = j === 2 ? -1 : 1;
        // rb transposed, times ra.
        m[i * 4 + j] = si * sj * (rb[i] * ra[j] + rb[3 + i] * ra[3 + j] + rb[6 + i] * ra[6 + j]);
      }
      m[i * 4 + 3] = si * (rb[i] * (a[0] - b[0]) + rb[3 + i] * (a[1] - b[1]) + rb[6 + i] * (a[2] - b[2]));
    }
    out.tx = b[7];
    return out;
  }
}

/** A turn (x, y, z, w at 3..6) as three rows of three. */
function turn(p: Float64Array, r: Float64Array) {
  const x = p[3];
  const y = p[4];
  const z = p[5];
  const w = p[6];
  r[0] = 1 - 2 * (y * y + z * z);
  r[1] = 2 * (x * y - z * w);
  r[2] = 2 * (x * z + y * w);
  r[3] = 2 * (x * y + z * w);
  r[4] = 1 - 2 * (x * x + z * z);
  r[5] = 2 * (y * z - x * w);
  r[6] = 2 * (x * z - y * w);
  r[7] = 2 * (y * z + x * w);
  r[8] = 1 - 2 * (x * x + y * y);
}
