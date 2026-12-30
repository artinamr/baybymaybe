import { clamp01, smooth, spring } from "./ease";

/**
 * THE LIVING REST. When the reader stops, the film does not freeze: it drifts
 * on by itself, a little forward, back, a little behind, as slowly as breath,
 * within about a second of film around the frame it came to rest on. It eases
 * in once the picture has stood still a moment, and gives way as soon as the
 * reader moves (what is left of the drift fades under their own scroll). The
 * drift is a spring that follows a slow wave, so its value and its speed are
 * continuous whatever happens.
 */

/** Seconds of stillness before it begins. */
export const CREEP_WAIT = 0.6;
/** How far it goes, each way (seconds of film). */
export const CREEP_REACH = 0.5;
/** Seconds for one breath: there, back, and there again. */
export const CREEP_TURN = 15;
/** How quickly it comes to a drift; and to the one picture it is to stand on, once that is hardly a picture away. */
const EASY = 2;
const HOME = 7;
const HARD_BY = 0.034;
/** It has drifted ahead, and now the film goes on the same way: the film takes that up, never backwards, using so much of its speed. */
const TAKEN = 0.6;

/**
 * ...and the camera breathes with it: the picture leans a little, near against
 * far, as it does under the reader's hand (parts of what the hand does), each
 * way in its own time. Where the film stands, this is what lives.
 */
export const LEAN: [number, number] = [0.4, 0.28];
const LEAN_TURN: [number, number] = [11.3, 17.1];

export class Lean {
  private x = { x: 0, v: 0 };
  private y = { x: 0, v: 0 };
  private t = 0;
  private still = 0;

  get at(): [number, number] {
    return [this.x.x, this.y.x];
  }

  /** One frame: how far it leans, across and down. */
  step(dt: number, moving: boolean): [number, number] {
    this.t += dt;
    this.still = moving ? 0 : this.still + dt;
    const on = smooth((this.still - CREEP_WAIT) / 3);
    const w = moving ? 2.4 : 1.8;
    const wave = (i: 0 | 1) => on * LEAN[i] * Math.sin((2 * Math.PI * this.t) / LEAN_TURN[i] + i);
    spring(this.x, wave(0), w, dt);
    spring(this.y, wave(1), w, dt);
    return this.at;
  }
}

/** Seconds one picture takes to give way to the next, when the film goes too slowly to show each of them once. */
export const CHANGE = 0.04;

/**
 * Between two pictures: how much of the second is seen `f` (0..1) of the way
 * to it, at `pace` pictures a second. As the film plays the one fades into the
 * other all the way, so it never steps. The slower it goes, the shorter the
 * change is against the time each picture is held; and when it stands there
 * is ONE picture, the nearest, never two mixed. (That is for a film, or a
 * browser, that can't move its pictures to the moment itself: glsl.ts, MOVE.)
 */
export function share(f: number, pace: number, change = CHANGE): number {
  const w = Math.min(0.5, (Math.abs(pace) * change) / 2);
  if (w < 0.004) return f < 0.5 ? 0 : 1;
  return clamp01((f - 0.5) / (2 * w) + 0.5);
}

export class Creep {
  private s = { x: 0, v: 0 };
  private still = 0;

  /** The drift, in seconds of film. */
  get x() {
    return this.s.x;
  }
  get v() {
    return this.s.v;
  }

  /** A cut: the picture is somewhere else now. */
  cut() {
    this.s.x = this.s.v = 0;
    this.still = 0;
  }

  /**
   * One frame. `moving`: the film itself is on its way somewhere. `reach`: how
   * much of the drift this moment of the film allows (0..1). `before`, `after`:
   * seconds of film there are on each side. `stand`: it stays just there (as
   * far from where the film is: a hair), for there is a still of that picture.
   * `pace`: how fast the film goes, in seconds of it a second.
   */
  step(dt: number, moving: boolean, reach = 1, before = Infinity, after = Infinity, stand: number | null = null, pace = 0): number {
    this.still = moving ? 0 : this.still + dt;
    const on = this.still - CREEP_WAIT;
    let to = moving ? 0 : (stand ?? 0);
    if (stand === null && on > 0 && reach > 0) {
      const lo = -Math.min(CREEP_REACH * reach, before);
      const hi = Math.min(CREEP_REACH * reach, after);
      to = smooth(on / 3) * ((lo + hi) / 2 + ((hi - lo) / 2) * Math.sin((2 * Math.PI * on) / CREEP_TURN));
    }
    const x = this.s.x;
    spring(this.s, to, moving ? 3.2 : stand !== null && Math.abs(to - x) < HARD_BY ? HOME : EASY, dt);
    if (moving && x * pace > 0 && (this.s.x - x) * pace < 0 && Math.abs(this.s.x - x) > TAKEN * Math.abs(pace) * dt) {
      this.s.v = -TAKEN * pace;
      this.s.x = x + this.s.v * dt;
    }
    return this.s.x;
  }
}
