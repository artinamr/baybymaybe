import type { Line } from "./line";
import type { FilmDoc } from "./reel";

/**
 * THE FILM'S CAMERA, if the footage came with it: where it was, which way it
 * looked and through what lens, at any moment. The dust needs it (it hangs in
 * the room, not on the glass), and so does every moment between two of the
 * film's pictures (glsl.ts, MOVE).
 */

/** From one camera to another: a rotation and a move (three rows of four), and the half width each sees at one metre. */
export type Step = { m: Float32Array; fx: number; tx: number };
export const noStep = (): Step => ({ m: new Float32Array(12), fx: 0.62, tx: 0.62 });

export class Camera {
  private k: Float32Array;
  private n: number;
  private up: "y" | "z";

  private constructor(buf: ArrayBuffer, n: number, up: "y" | "z") {
    this.k = new Float32Array(buf);
    this.n = n;
    this.up = up;
  }

  static async load(doc: FilmDoc, line: Line, signal: AbortSignal): Promise<Camera | null> {
    if (!doc.camera) return null;
    const buf = await (await line.whole(doc.camera.file, signal)).arrayBuffer();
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

  /**
   * Place, turn (x, y, z, w) and half width at a moment: a cubic through the keys, for all of them the same. (With the
   * turn straight from key to key a thing would be four points of 1920 off by the next picture; so it is a hundredth of one.)
   */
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
    const P = Math.max(0, a - 1) * 9;
    const Q = Math.min(n - 1, a + 2) * 9;
    const h = k[B] - k[A];
    const f = h > 0 ? Math.min(1, Math.max(0, (t - k[A]) / h)) : 0;
    const g = 1 - f;
    const [wa, wb] = [g * g * (1 + 2 * f), f * f * (3 - 2 * f)];
    const wp = k[B] > k[P] ? (f * g * g * h) / (k[B] - k[P]) : 0;
    const wq = k[Q] > k[A] ? (-f * f * g * h) / (k[Q] - k[A]) : 0;
    // (A turn and its opposite in all four numbers are the same turn: those of all four keys on one side.)
    const side = (K: number) => (k[A + 4] * k[K + 4] + k[A + 5] * k[K + 5] + k[A + 6] * k[K + 6] + k[A + 7] * k[K + 7] < 0 ? -1 : 1);
    const [sp, sb, sq] = [side(P), side(B), side(Q)];
    for (let i = 1; i < 9; i++) {
      const turn = i > 3 && i < 8;
      const [p, y, q] = turn ? [sp * k[P + i], sb * k[B + i], sq * k[Q + i]] : [k[P + i], k[B + i], k[Q + i]];
      out[i - 1] = wa * k[A + i] + wp * (y - p) + wb * y + wq * (q - k[A + i]);
    }
    const l = 1 / Math.sqrt(out[3] ** 2 + out[4] ** 2 + out[5] ** 2 + out[6] ** 2 || 1);
    for (let i = 3; i < 7; i++) out[i] *= l;
    out[7] = Math.tan((out[7] * Math.PI) / 360) * (16 / 9);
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
    out.fx = a[7];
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
