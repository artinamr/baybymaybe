import { clamp01 } from "./ease";

/**
 * THE LAMP OF THE START SCREEN hangs on a long cable, and the reader's hand is
 * the wind: a sweep of the cursor pushes it, and it leans a little towards the
 * side the cursor rests on. Let go, and it swings on two or three times. Left
 * alone it never hangs still: it breathes, two or three degrees each way, each
 * swing a little different from the one before.
 *
 * Angles are degrees, positive to the right. (A damped pendulum whose damping
 * turns to a gentle push below the breath it keeps, so its place and its speed
 * never jump, whatever the hand does.)
 */

/** Seconds of one swing, there and back; how soon it dies away (a part of critical). */
const TURN = 3.4;
const DAMP = 0.18;
/** The least and the most it breathes. */
const BREATH: [number, number] = [2, 3];
/** Degrees a second for a sweep across the whole window: as a hand moves; and flicked (so many windows a second). */
const PUSH: [number, number] = [34, 60];
const FLICK: [number, number] = [2.5, 6.5];
/** How far it leans towards the hand. */
const LEAN = 4.4;
/**
 * Beyond this it is held back, ever harder: a hand that sweeps across the window in its own time brings it to ten
 * or eleven degrees, where all of it is still in the picture; only a flick goes further, and never past the last.
 */
const SOFT = 8;
const HARD = 14;
/** Seconds it takes to hang straight, when the film begins. */
export const STRAIGHT = 0.35;

const STEP = 1 / 240;

export class Sway {
  /** Where it is, and how fast it goes. */
  a = 0;
  v = 0;
  /** It has just turned round: for a moment it stands. */
  turned = false;
  private t = 0;
  private rest = 0;
  private lean = 0;
  private end: { a: number; v: number; t: number } | null = null;

  /** `most`: the angle of the last picture. */
  constructor(private most = 16) {}

  /** What it breathes just now, and how long its cable seems (it is never quite regular). */
  private breath() {
    const [lo, hi] = BREATH;
    return (lo + hi) / 2 + ((hi - lo) / 2) * (0.6 * Math.sin(this.t * 0.37 + 1.1) + 0.4 * Math.sin(this.t * 0.83 + 4));
  }
  private pace() {
    return ((2 * Math.PI) / TURN) * (1 + 0.035 * Math.sin(this.t * 0.29 + 0.4) + 0.025 * Math.sin(this.t * 0.71 + 2));
  }

  /**
   * One frame. `push`: how far the hand has swept to the right since the last one, in windows. `side`: which
   * side of the lamp it is on (-1..1), or null if there is no hand.
   */
  step(dt: number, push: number, side: number | null): number {
    if (this.end) return this.straight(dt);
    const was = this.v;
    const quick = clamp01((Math.abs(push) / Math.max(dt, 1e-3) - FLICK[0]) / (FLICK[1] - FLICK[0]));
    this.v += push * (PUSH[0] + (PUSH[1] - PUSH[0]) * quick);
    const lean = side === null ? 0 : LEAN * Math.tanh(1.5 * side);
    const n = Math.max(1, Math.round(dt / STEP));
    const h = dt / n;
    for (let i = 0; i < n; i++) {
      this.t += h;
      this.lean += (lean - this.lean) * (1 - Math.exp(-h / 0.4));
      this.rest = this.lean;
      const w = this.pace();
      const x = this.a - this.rest;
      const far = Math.hypot(x, this.v / w);
      // (Under its breath it is urged on, over it held back: either way it comes to it in the same time.)
      const drag = 2 * DAMP * w * (1 - Math.min(6, this.breath() / Math.max(far, 1e-3)));
      const over = Math.max(0, Math.abs(this.a) - SOFT);
      this.v += (-w * w * x - drag * this.v - Math.sign(this.a) * HARD * over * over) * h;
      if (Math.abs(this.v) < 1e-3 && far < 0.05) this.v = 0.05;
      this.v = Math.max(-46, Math.min(46, this.v));
      this.a += this.v * h;
      if (Math.abs(this.a) > this.most) {
        this.a = Math.sign(this.a) * this.most;
        this.v = 0;
      }
    }
    this.turned = was * this.v <= 0;
    return this.a;
  }

  /** The film is about to begin: from wherever it is, and however fast it goes, to straight down and at rest. */
  settle() {
    this.end ??= { a: this.a, v: this.v, t: 0 };
  }
  get settled() {
    return !!this.end && this.end.t >= STRAIGHT;
  }
  private straight(dt: number): number {
    const e = this.end!;
    e.t += dt;
    const s = clamp01(e.t / STRAIGHT);
    const g = 1 - s;
    const at = e.a * g * g * (1 + 2 * s) + e.v * STRAIGHT * s * g * g;
    this.v = dt > 0 ? (at - this.a) / dt : 0;
    return (this.a = Math.max(-this.most, Math.min(this.most, at)));
  }
}
