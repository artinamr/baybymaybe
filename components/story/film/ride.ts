import { ENDS } from "../timeline";
import { smooth } from "./ease";

/**
 * THE FILM GOING BY ITSELF, from one composed frame to the next, in its own time: seconds of film, not screens of scroll.
 * It gets going gently, runs at one steady pace (a second of film in a second: timeline.ts, `paceFrom`), and comes gently
 * to rest. Both ends lie on drawn pictures, so on a screen of sixty a second every refresh in between shows the next one.
 */
export class Ride {
  /** Milliseconds it takes. */
  readonly ms: number;
  /** The shares of that in which it gets going, and in which it comes to rest. */
  private a: number;
  private b: number;

  /** From one second of film to another. (`sets`, `lands`: milliseconds. One that comes in at full speed has no `sets`.) */
  constructor(
    readonly from: number,
    readonly to: number,
    readonly pace = 1,
    readonly sets = ENDS,
    readonly lands = ENDS
  ) {
    // (Half of each end is lost: there it covers half of the way it would have covered at full speed.)
    this.ms = Math.max(1, ((to - from) / pace) * 1000 + (sets + lands) / 2);
    // (On a very short way it never gets as fast as that.)
    const k = Math.min(1, (0.8 * this.ms) / Math.max(1, sets + lands));
    this.a = (k * sets) / this.ms;
    this.b = (k * lands) / this.ms;
  }

  /** The second of film it has come to after so many milliseconds. */
  at(ms: number): number {
    const { a, b } = this;
    const k = Math.min(1, Math.max(0, ms / this.ms));
    const end = (x: number) => x * x * x * (1 - x / 2);
    const way = k < a ? a * end(k / a) : k > 1 - b ? 1 - (a + b) / 2 - b * end((1 - k) / b) : k - a / 2;
    return this.from + ((this.to - this.from) * way) / (1 - (a + b) / 2);
  }

  /** ...and how fast it goes there (seconds of film in one). */
  speed(ms: number): number {
    const { a, b } = this;
    const k = ms / this.ms;
    if (k < 0 || k >= 1) return 0;
    const share = k < a ? smooth(k / a) : k > 1 - b ? smooth((1 - k) / b) : 1;
    return (((this.to - this.from) * 1000) / this.ms / (1 - (a + b) / 2)) * share;
  }

  /** It goes at its steady pace just then. */
  steady(ms: number): boolean {
    return ms >= this.a * this.ms && ms <= (1 - this.b) * this.ms;
  }
  /** It is coming to rest. */
  landing(ms: number): boolean {
    return ms > (1 - this.b) * this.ms;
  }
}

/** The film runs at most so much faster or slower to stay on the beat (a share). Nobody sees that, or hears it. */
const MOST = 0.01;
/** Seconds it takes to come (nearly) back onto it. */
const CATCH = 1;

/**
 * ON THE BEAT. Sixty pictures a second on a screen that shows sixty: then every refresh can show one of them whole, as it
 * was drawn, and never one worked out between two. But no two clocks go alike (many a screen shows 59.94), and the film
 * would drift through all that lies between two pictures, over and over. So while it goes by itself it runs a hair faster
 * or slower: on a screen of a hundred and twenty every second refresh is a picture of its own, the ones between them lie
 * halfway. Where the two don't go into each other (75, 90, 144) it is left alone.
 */
export class Beat {
  /** The screen's own time from one refresh to the next (seconds), and how many it was taken from. */
  private every = 0;
  private n = 0;
  private odd = 0;

  constructor(private fps: number) {}

  /** A frame: so many seconds after the one before. */
  tick(dt: number) {
    if (!(dt > 0.002)) return;
    // (One that was missed: the next has taken as long as two, or three.)
    const k = this.every ? Math.max(1, Math.round(dt / this.every)) : 1;
    const one = dt / k;
    if (this.every && Math.abs(one / this.every - 1) < 0.1) {
      this.n = Math.min(240, this.n + 1);
      this.every += (one - this.every) / this.n;
      this.odd = 0;
    } else if (!this.every || ++this.odd > 12) {
      // (The window has gone to another screen.)
      this.every = one;
      this.n = 1;
      this.odd = 0;
    }
  }

  /**
   * How much faster the film should run just now (-0.01 to 0.01): it is `x` pictures along, at `pace` seconds of film in
   * one. (Without `x`: it is only just setting off, or landing. Then it goes with the screen's own clock.)
   */
  trim(x: number | null, pace = 1): number {
    if (this.n < 20) return 0;
    // Pictures of the film from one refresh to the next, and what that should be: one, or two; or a half.
    const per = this.fps * pace * this.every;
    const n = Math.max(1, Math.round(1 / per));
    const off = Math.max(1, Math.round(per)) / n / per - 1;
    if (!(Math.abs(off) < MOST)) return 0;
    const e = x === null ? 0 : x * n - Math.round(x * n);
    return Math.min(MOST, Math.max(-MOST, off - e / n / (this.fps * pace * CATCH)));
  }
}
