import type { PartId } from "@/content/story";
import { B, CLOCK, COUNTS, HOURS, at, minuteAt } from "./script";
import { range, smooth } from "./ease";

/**
 * WHAT THE FILM HAS COUNTED BY NOW. The picture is a film; the numbers beside
 * it, the sounds under it and what you point at are worked out here, from the
 * film's time P alone, so they are right wherever you land and whichever way
 * you go. When each thing happens stands in one place (script.ts, COUNTS).
 */
type When = Record<keyof typeof COUNTS, number[]>;
/** (`clock`: what the wall's clock says, as HOURS has it.) */
export type Counts = Partial<When> & { clock?: [number, number][] };

const placed = (c: When) => Object.fromEntries(Object.entries(c).map(([k, list]) => [k, [...list].sort((a, b) => a - b).map(at)])) as When;
let when = placed(COUNTS);
let hours = HOURS;
/** The film brings its own list of when things happen in it. */
export const follow = (own: Counts = {}) => {
  const { clock, ...list } = own;
  when = placed({ ...COUNTS, ...list });
  hours = clock ?? HOURS;
};

/** The bells of the new way: one for every so much film. */
const BELL = 0.21;
/** How long the board's flaps stay when the clock flies (seconds): more minutes than that go by unseen, in the rustle. */
const STAY = 0.15;

const past = (list: number[], P: number) => {
  let n = 0;
  while (n < list.length && P >= list[n]) n++;
  return n;
};

export type Lost = { website: number; inbox: number; admin: number; followup: number };

/** How many customers the old way has lost by P, and where. */
export const lostAt = (P: number): Lost => ({ website: past(when.website, P), inbox: past(when.inbox, P), admin: past(when.admin, P), followup: past(when.followup, P) });

/** How many the new way has kept by P. */
export const keptAt = (P: number) => Math.floor(94 * smooth(range(P, 18.5, 26.2)));

/** How far the year has come: 0, it begins; 1 autumn; 2 winter; 3 spring; 4, it is round. (Counted on at the same pace before and after it.) */
export const yearAt = (P: number) => {
  const y = when.year;
  let i = 0;
  while (i < y.length - 2 && P >= y[i + 1]) i++;
  return i + (P - y[i]) / (y[i + 1] - y[i]);
};

/** How many lie in the tray: Sam's, and all that came after it. */
export const unreadAt = (P: number) => (P < B.land ? 0 : 1 + past(when.mail, P));

/**
 * Something happened in the film: one lost, one kept, a second counted on the slow page, a minute gone by on the
 * wall, a mark coming off Sam's tile, a tile come round with another name. `pan`: where it is heard, left to right;
 * `n`: which second, mark or tile it is.
 */
export type Beat = { type: "lost" | "kept" | "second" | "minute" | "undo" | "name"; pan: number; n?: number };

const rnd = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

export class Tally {
  lost = lostAt(0);
  kept = 0;
  unread = 0;
  year = yearAt(0);
  /** The second of film on the screen (its drift at rest and all). */
  t = 0;
  /** How much of the page's paper lies over the picture (0..1). */
  paper = 0;
  /** This frame's beats (the score plays them; going back, there are none). */
  beats: Beat[] = [];
  /** How much of the board is turning over right now (0..1). */
  rustle = 0;
  /** The part of the picture under the pointer (the player sets it). */
  hover: PartId | null = null;
  private P = -1;
  private turning = 0;
  private minute = -1;
  /** How many minutes go by in a second, and how long the last one shown has stood. */
  private flow = 0;
  private stood = 0;

  update(P: number, dt: number) {
    const was = this.P < 0 ? P : this.P;
    this.P = P;
    this.beats.length = 0;
    const before = this.lost;
    this.lost = lostAt(P);
    this.kept = keptAt(P);
    this.unread = unreadAt(P);
    this.year = yearAt(P);

    // The board: a rush of flaps as the words change, dying away as the last ones land; and as long as its clock runs
    // through the night, or back.
    for (const w of when.board) if (was < w !== P < w) this.turning = 1;
    this.turning = Math.max(0, this.turning - dt / 1.1);
    const minute = CLOCK.some(([a, b]) => this.t > a && this.t < b) ? minuteAt(this.t, hours) : -1;
    const gone = minute < 0 || this.minute < 0 ? 0 : Math.abs(minute - this.minute);
    this.minute = minute;
    this.flow += (gone / Math.max(dt, 0.004) - this.flow) * Math.min(1, dt * 12);
    this.stood += dt;
    const flap = gone > 0 && this.stood >= STAY;
    if (flap) this.stood = 0;
    const to = Math.max(this.turning > 0 ? Math.pow(this.turning, 1.6) : 0, Math.min(0.7, Math.max(0, this.flow - 1 / STAY) / 200));
    this.rustle += (to - this.rustle) * Math.min(1, dt * 14);

    if (!(P > was && P - was < 0.5)) return;
    const add = (n: number, type: Beat["type"], pan: (i: number) => number) => {
      for (let i = 0; i < Math.min(n, 6); i++) this.beats.push({ type, pan: pan(i) });
    };
    add(this.lost.website - before.website, "lost", (i) => -0.55 + 1.1 * rnd(this.lost.website - i));
    add(this.lost.inbox - before.inbox, "lost", (i) => -0.05 + 0.4 * rnd(this.lost.inbox - i));
    add(this.lost.admin - before.admin, "lost", (i) => -0.4 + 0.5 * rnd(this.lost.admin - i));
    add(this.lost.followup - before.followup, "lost", (i) => 0.1 + 0.4 * rnd(this.lost.followup - i));
    const second = past(when.page, P);
    if (second > past(when.page, was)) this.beats.push({ type: "second", pan: 0.15, n: second - 1 });
    if (flap) this.beats.push({ type: "minute", pan: 0 });
    const marks = past(when.undo, P);
    if (marks > past(when.undo, was)) this.beats.push({ type: "undo", pan: 0.25, n: marks - 1 });
    const named = past(when.names, P);
    for (let i = past(when.names, was); i < named; i++) this.beats.push({ type: "name", pan: -0.6 + (1.1 * i) / Math.max(1, when.names.length - 1), n: i });
    const bell = Math.floor(P / BELL);
    if (P > 18.5 && P < 26.6 && bell !== Math.floor(was / BELL)) this.beats.push({ type: "kept", pan: (rnd(bell) - 0.5) * 1.3 });
  }
}
