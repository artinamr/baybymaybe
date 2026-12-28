import { SPANS } from "../timeline";
import { smoother } from "./ease";

/**
 * THE FILM'S BEATS, in seconds of film: when each thing in the picture
 * happens. The footage was shot to these (its own clock is in seconds); the
 * score plays to them and the counters count by them. `at` puts a second of
 * film where it stands in the scroll.
 */

/** The second each chapter starts at (timeline.ts SPANS has the same cuts in screens), and the film's last. */
const CUTS = [0, 14, 29, 44, 58, 68, 79, 98, 108, 120, 131, 143, 156, 160];

/** A second of film, in screens of scroll: straight from cut to cut, as film.json's map is. */
export function at(t: number): number {
  let i = 0;
  while (i < SPANS.length - 1 && t >= CUTS[i + 1]) i++;
  const { P0, P1 } = SPANS[i];
  return P0 + ((t - CUTS[i]) / (CUTS[i + 1] - CUTS[i])) * (P1 - P0);
}

/** On the way in (seconds from its beginning): the other lamps come on, one after another, from the middle out. */
export const LAMPS_ON = { from: 0.91, to: 2.51, count: 11 };

export const SECONDS = {
  // THE WEBSITE: a phone for a gate, a page that will not load.
  /** The page starts to load, and its seconds are counted (COUNTS.page). */
  tap: 16.2,
  /** The shutter sticks, then goes up. */
  stuck: 25.5,
  open: 25.9,

  // THE INBOX: over the top of the climb, down into the tray, the night, the morning.
  drop: 32.35,
  land: 33.64,
  night: [33.95, 39.3],
  slide: 40.25,
  out: 42.35,

  // THE ADMIN: three presses, a blow each, and one more: Paid.
  stamp: [46.75, 50.25, 53.75],
  move: [
    [47.9, 49.5],
    [51.4, 53.0],
  ],
  paid: 55.25,

  // THE FOLLOW-UP: the belt ends in mid-air.
  edge: 62.05,
  fall: [63.55, 65.2],

  // THE TURN.
  handsOff: 81.0,
  /** The wheel has run down. */
  still: 84.6,
  lampsOut: [82.0, 84.5],
  /** The fallen tiles tremble, and lift. */
  tremble: 85.9,
  rise: 87.0,
  storm: 89.0,
  /** Day breaks as the first of them is laid; then all of them are. */
  day: 90.9,
  calm: 94.5,
  laid: 97.6,

  // THE NEW LINE.
  nTap: 103.56,
  nSent: 103.9,
  nReply: 108.9,
  nPick: 112.2,
  nNight: [113.6, 118.0],
  nAsk: 113.95,
  nAnswer: 114.85,
  nFill: [120.85, 124.25, 127.65],
  nStamp: [122.45, 125.95, 129.45],
  nReview: 131.7,
  nStars: [133.1, 133.62, 134.14, 134.66, 135.18],
  nThanks: 135.75,
  nRemind: 138.35,
  nBooked: 140.0,
  nLamp: 150.0,
  /** The great door rolls back. */
  nDoor: [150.6, 154.4],
  end: 156.0,
} as const;

type Put<T> = T extends number ? number : { [K in keyof T]: Put<T[K]> };
const put = <T,>(v: T): Put<T> =>
  (typeof v === "number" ? at(v) : Array.isArray(v) ? v.map(put) : Object.fromEntries(Object.entries(v as object).map(([k, x]) => [k, put(x)]))) as Put<T>;

/** The same beats in film time P. */
export const B = put(SECONDS);

/**
 * WHAT IS COUNTED IN THE PICTURE, in seconds of film: one list for the counters (tally.ts) and the score (audio.ts).
 * The footage's own numbers, read from the scripts it was shot with; a film that brings its own (film.json `counts`)
 * has the last word.
 */
export const COUNTS = {
  /** The slow page counts its seconds, nought to nine. As it says three the first of the hundred turns away. */
  page: Array.from({ length: 10 }, (_, i) => 16.2 + i),
  /** Fifty-three give up and go over the edge. */
  website: [
    20.32, 20.45, 20.62, 20.69, 20.76, 20.81, 20.98, 21.02, 21.14, 21.19, 21.2, 21.32, 21.33, 21.51, 21.52, 21.67, 21.71, 21.78, 21.81, 21.89, 21.92, 21.97, 22.01, 22.05, 22.12, 22.36,
    22.4, 22.53, 22.55, 22.56, 22.57, 22.61, 22.71, 22.73, 22.91, 22.91, 22.91, 23.08, 23.1, 23.11, 23.16, 23.25, 23.46, 23.57, 23.68, 24.03, 24.08, 24.1, 24.17, 24.23, 24.29, 24.59,
    24.96,
  ],
  /** The email of the night, one on another on top of Sam's: a hundred and twenty-seven. */
  mail: [
    34.32, 34.59, 34.81, 34.99, 35.15, 35.3, 35.35, 35.37, 35.38, 35.48, 35.49, 35.51, 35.52, 35.6, 35.61, 35.62, 35.64, 35.65, 35.71, 35.72, 35.73, 35.75, 35.76, 35.77, 35.81, 35.82,
    35.84, 35.85, 35.86, 35.87, 35.91, 35.92, 35.94, 35.95, 35.96, 35.98, 36.01, 36.03, 36.04, 36.05, 36.06, 36.08, 36.11, 36.13, 36.14, 36.15, 36.16, 36.18, 36.21, 36.22, 36.24, 36.25,
    36.26, 36.28, 36.31, 36.32, 36.34, 36.35, 36.36, 36.37, 36.41, 36.42, 36.43, 36.44, 36.46, 36.47, 36.5, 36.51, 36.53, 36.54, 36.55, 36.56, 36.59, 36.6, 36.62, 36.63, 36.64, 36.66,
    36.68, 36.69, 36.71, 36.72, 36.73, 36.75, 36.77, 36.78, 36.79, 36.81, 36.82, 36.83, 36.85, 36.87, 36.88, 36.89, 36.9, 36.92, 36.93, 36.94, 36.96, 36.97, 36.98, 37.02, 37.03, 37.04,
    37.06, 37.07, 37.11, 37.12, 37.13, 37.15, 37.21, 37.22, 37.24, 37.25, 37.32, 37.33, 37.34, 37.45, 37.46, 37.47, 37.59, 37.6, 37.76, 37.77, 37.96, 37.98, 38.22,
  ],
  /** In the morning eleven go off the top of the pile, all at once. */
  inbox: Array.from({ length: 11 }, (_, i) => SECONDS.slide + 0.7 + i * 0.06),
  /** Nothing is dropped at the presses. */
  admin: [] as number[],
  /** The last belt ends in mid-air: six ahead of Sam, and Sam. */
  followup: [
    58.29, 58.87, 59.44, 60.02, 60.6, 61.23, 63.55,
  ],
  /** What the board on the wall says changes: its flaps turn over, and are heard. (Its clock is `minuteAt`.) */
  board: [0.35, 9, 24.6, 27.2, 46.6, 50.1, 53.6, 55.3, 59, 64.6, 70, 90.6, 93.4, 94.3, 95.1, 95.9, 103.6, 108.8, 113.7, 118.6, 121, 129.4, 132.4, 137.2, 143.6],
};

/** The clock on the wall is a true one from here to here (seconds of film). */
export const CLOCK = [9, 46.6] as const;

/** What it shows, in minutes after the first midnight: the evening goes by, then all of the night in a rush, then the morning. */
export function minuteAt(t: number): number {
  const [a, b] = SECONDS.night;
  const evening = 19 * 60 + 40;
  if (t < SECONDS.drop) return Math.round(19 * 60 + 24 + (16 * Math.max(0, t)) / SECONDS.drop);
  if (t < 44) return Math.round(evening + 813 * smoother(Math.min(1, Math.max(0, (t - a) / (b - a)))));
  return Math.round(evening + 813 + ((t - 44) / 14) * 372);
}
