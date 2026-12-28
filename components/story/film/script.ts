import { SPANS } from "../timeline";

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

export const SECONDS = {
  // THE WEBSITE: a phone for a gate, a page that will not load.
  /** The page starts to load, and the seconds are counted. */
  tap: 17.4,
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
