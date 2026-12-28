import { smooth, spring } from "./ease";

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
   * seconds of film there are on each side.
   */
  step(dt: number, moving: boolean, reach = 1, before = Infinity, after = Infinity): number {
    this.still = moving ? 0 : this.still + dt;
    const on = this.still - CREEP_WAIT;
    let to = 0;
    if (on > 0 && reach > 0) {
      const lo = -Math.min(CREEP_REACH * reach, before);
      const hi = Math.min(CREEP_REACH * reach, after);
      to = smooth(on / 3) * ((lo + hi) / 2 + ((hi - lo) / 2) * Math.sin((2 * Math.PI * on) / CREEP_TURN));
    }
    spring(this.s, to, moving ? 3.2 : 2, dt);
    return this.s.x;
  }
}
