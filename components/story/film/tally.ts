import type { PartId } from "@/content/story";
import { B, SECONDS, at } from "./script";
import { range, smooth, smoother } from "./ease";

/**
 * WHAT THE FILM HAS COUNTED BY NOW. The picture is a film; the numbers beside
 * it, the sounds under it and what you point at are worked out here, from the
 * film's time P alone, so they are right wherever you land and whichever way
 * you go. (The times are the footage's own, in seconds of film: when each tile
 * goes over the edge, slides off the pile, falls off the end.)
 */

/** The website: fifty-three give up while the page loads. */
const LEAVE = [
  20.49, 20.61, 20.71, 20.8, 20.88, 20.97, 21.04, 21.11, 21.16, 21.18, 21.37, 21.6, 21.67, 21.68, 21.72, 21.82, 21.86, 21.91, 21.92, 21.96, 22.1, 22.16, 22.17, 22.26, 22.38, 22.4, 22.42, 22.45,
  22.52, 22.58, 22.64, 22.74, 23.16, 23.5, 23.53, 23.59, 23.65, 23.78, 23.83, 23.88, 23.9, 23.97, 24.08, 24.16, 24.45, 24.49, 24.58, 24.68, 25.19, 25.35, 25.43, 25.5, 25.55,
].map(at);
/** The inbox: eleven go off the top of the pile at once. */
const SLIDE = Array.from({ length: 11 }, (_, i) => at(SECONDS.slide + 0.7 + i * 0.06));
/** The admin: nothing is dropped at the presses. */
const SLIP: number[] = [];
/** The last belt ends: six ahead of Sam, and Sam. */
const END = [58.29, 58.87, 59.44, 60.02, 60.6, 61.23, SECONDS.fall[0]].map(at);
/** All the other email of the night, on top of Sam's: slowly, then in a flood, then slowly. */
const MAIL = 127;
/** When what the board says changes (its flaps turn over, and are heard). */
const BOARD = [
  0.35, 9, 14.6, 16, 24.6, 27.2, 32.6, 34.6, 35.4, 36, 36.5, 37, 37.6, 38.4, 39.2, 46.6, 50.1, 53.6, 55.3, 59, 64.6, 70, 90.6, 93.4, 94.3, 95.1, 95.9, 103.6, 108.8, 113.7, 118.6, 121, 129.4, 132.4,
  137.2, 143.6,
].map(at);
/** The bells of the new way: one for every so much film. */
const BELL = 0.21;

const past = (list: number[], P: number) => {
  let n = 0;
  for (const t of list) if (P >= t) n++;
  return n;
};

export type Lost = { website: number; inbox: number; admin: number; followup: number };

/** How many customers the old way has lost by P, and where. */
export const lostAt = (P: number): Lost => ({ website: past(LEAVE, P), inbox: past(SLIDE, P), admin: past(SLIP, P), followup: past(END, P) });

/** How many the new way has kept by P. */
export const keptAt = (P: number) => Math.floor(94 * smooth(range(P, 18.5, 26.2)));

/** How many lie in the tray. */
export function unreadAt(P: number): number {
  if (P < B.land) return 0;
  return P < B.night[0] ? 1 : 1 + Math.floor(1 + (MAIL - 1) * smoother(range(P, ...B.night)) + 1e-6);
}

/** Something happened in the film: one lost, one kept. `pan`: where it is heard, left to right. */
export type Beat = { type: "lost" | "kept"; pan: number };

const rnd = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

export class Tally {
  lost = lostAt(0);
  kept = 0;
  unread = 0;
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

  update(P: number, dt: number) {
    const was = this.P < 0 ? P : this.P;
    this.P = P;
    this.beats.length = 0;
    const before = this.lost;
    this.lost = lostAt(P);
    this.kept = keptAt(P);
    this.unread = unreadAt(P);

    // The board: a rush of flaps as the words change, dying away as the last ones land.
    for (const w of BOARD) if (was < w !== P < w) this.turning = 1;
    this.turning = Math.max(0, this.turning - dt / 1.1);
    const to = this.turning > 0 ? Math.pow(this.turning, 1.6) : 0;
    this.rustle += (to - this.rustle) * Math.min(1, dt * 14);

    if (!(P > was && P - was < 0.5)) return;
    const add = (n: number, type: Beat["type"], pan: (i: number) => number) => {
      for (let i = 0; i < Math.min(n, 6); i++) this.beats.push({ type, pan: pan(i) });
    };
    add(this.lost.website - before.website, "lost", (i) => -0.55 + 1.1 * rnd(this.lost.website - i));
    add(this.lost.inbox - before.inbox, "lost", (i) => -0.05 + 0.4 * rnd(this.lost.inbox - i));
    add(this.lost.admin - before.admin, "lost", (i) => -0.4 + 0.5 * rnd(this.lost.admin - i));
    add(this.lost.followup - before.followup, "lost", (i) => 0.1 + 0.4 * rnd(this.lost.followup - i));
    const bell = Math.floor(P / BELL);
    if (P > 18.5 && P < 26.6 && bell !== Math.floor(was / BELL)) this.beats.push({ type: "kept", pan: (rnd(bell) - 0.5) * 1.3 });
  }
}
