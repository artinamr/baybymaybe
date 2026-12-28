import type { Step } from "./camera";

/**
 * THE DUST: a few hundred motes hanging in the room in front of the camera,
 * in metres, as it sees them (x to the right, y up, z away). They belong to
 * the room: when the film's camera moves they stay where they are and go past
 * it. The air carries them slowly, a hand (the pointer) pushes them, and one
 * that leaves the view comes in again somewhere else.
 */

/** Where in the picture (x, y), how near, its chance; size, twinkle, strength. */
export const MOTE_FLOATS = 7;

/** Half the view's width and height at one metre (a lens like the film's), when the footage doesn't say. */
const TX = 0.62;
const NEAR = 0.7;
const FAR = 15;

export class Motes {
  readonly data: Float32Array;
  private p: Float32Array; // x, y, z
  private v: Float32Array;
  private age: Float32Array;
  private own: Float32Array; // four numbers of its own
  private seed = 91;

  constructor(
    readonly count: number,
    /** The distance that counts as nearest in the depth picture (metres). */
    private near: number
  ) {
    this.data = new Float32Array(count * MOTE_FLOATS);
    this.p = new Float32Array(count * 3);
    this.v = new Float32Array(count * 3);
    this.age = new Float32Array(count);
    this.own = new Float32Array(count * 4);
    for (let i = 0; i < count; i++) {
      for (let k = 0; k < 4; k++) this.own[i * 4 + k] = this.rnd();
      this.put(i, TX);
      this.age[i] = 4;
    }
  }

  private rnd() {
    this.seed = (Math.imul(this.seed, 1664525) + 1013904223) | 0;
    return (this.seed >>> 8) / 16777216;
  }

  private put(i: number, tx: number) {
    // Evenly over the logarithm of the distance: a few close, many far.
    const z = NEAR * Math.pow(FAR / NEAR, Math.pow(this.rnd(), 0.85));
    this.p[i * 3] = (this.rnd() * 2 - 1) * 1.08 * tx * z;
    this.p[i * 3 + 1] = (this.rnd() * 2 - 1) * 1.08 * tx * 0.5625 * z;
    this.p[i * 3 + 2] = z;
    this.v[i * 3] = this.v[i * 3 + 1] = this.v[i * 3 + 2] = 0;
    this.age[i] = 0;
  }

  /**
   * `cam`: how the film's camera moved since the last frame, if the footage says. `hand`: the pointer in the
   * picture (0..1) and how fast it goes (picture heights a second). `flow`: how fast the film runs (1: as it plays).
   */
  step(dt: number, time: number, cam: Step | null, hand: { x: number; y: number; vx: number; vy: number; on: number }, flow: number) {
    const { p, v, own, data, age } = this;
    const tx = cam?.tx ?? TX;
    const ty = tx * 0.5625;
    const drag = Math.exp(-dt / 1.1);
    const hx = (hand.x * 2 - 1) * tx;
    const hy = -(hand.y * 2 - 1) * ty;
    const m = cam?.m;
    const push = hand.on * Math.min(1, dt * 7);
    for (let i = 0; i < this.count; i++) {
      const a = i * 3;
      const o = i * 4;
      let x = p[a];
      let y = p[a + 1];
      let z = p[a + 2];
      // The camera's own move: the room, and the dust in it, goes the other way.
      if (m) {
        const X = m[0] * x + m[1] * y + m[2] * z + m[3];
        const Y = m[4] * x + m[5] * y + m[6] * z + m[7];
        z = m[8] * x + m[9] * y + m[10] * z + m[11];
        x = X;
        y = Y;
      } else if (flow) z -= flow * dt * 0.35;
      // The air: slow, and everywhere a little different.
      const wx = Math.sin(y * 1.3 + time * 0.21 + own[o] * 2) + Math.sin(z * 0.7 - time * 0.13);
      const wy = Math.sin(x * 1.1 - time * 0.17 + own[o + 1] * 2) - 0.35;
      const wz = Math.sin(x * 0.9 + y * 0.8 + time * 0.11);
      // A hand through it.
      if (push > 0) {
        const dx = x / z - hx;
        const dy = y / z - hy;
        const f = Math.exp(-(dx * dx + dy * dy) / 0.016) * push;
        if (f > 0.002) {
          v[a] += hand.vx * 0.5 * f;
          v[a + 1] -= hand.vy * 0.5 * f;
        }
      }
      v[a] *= drag;
      v[a + 1] *= drag;
      v[a + 2] *= drag;
      x += (wx * 0.022 + v[a]) * dt;
      y += (wy * 0.018 + v[a + 1]) * dt;
      z += (wz * 0.02 + v[a + 2]) * dt;
      p[a] = x;
      p[a + 1] = y;
      p[a + 2] = z;
      const u = x / (z * tx);
      const w = y / (z * ty);
      if (z < NEAR * 0.75 || z > FAR * 1.2 || u > 1.16 || u < -1.16 || w > 1.16 || w < -1.16) {
        this.put(i, tx);
        continue;
      }
      age[i] += dt;
      const k = i * MOTE_FLOATS;
      data[k] = 0.5 + u * 0.5;
      data[k + 1] = 0.5 - w * 0.5;
      data[k + 2] = this.near / z;
      data[k + 3] = own[o + 2];
      const near = 1 / z;
      // Fine when it is in focus; wide and soft when it is close to the glass.
      data[k + 4] = 0.8 + 0.8 * own[o + 2] + 1.3 * near * own[o + 3] + 16 * Math.max(0, near - 0.8);
      // A flake: it turns, and now and then catches the light.
      const s = 0.5 + 0.5 * Math.sin(time * (0.5 + 1.6 * own[o]) + own[o + 1] * 40);
      data[k + 5] = 0.42 + 0.58 * s * s + 1.5 * Math.pow(s, 24);
      const f = Math.min(1, age[i] / 1.6);
      data[k + 6] = f * f * (3 - 2 * f) * (0.55 + 0.45 * own[o + 3]) * Math.min(1, (FAR * 1.2 - z) / 3);
    }
  }
}
