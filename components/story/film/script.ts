import { CUTS, SPANS } from "../timeline";

/**
 * THE FILM'S BEATS, in seconds of film: when each thing in the picture
 * happens. The footage was shot to these (its own clock is in seconds); the
 * score plays to them and the counters count by them. `at` puts a second of
 * film where it stands in the scroll.
 */

/** A second of film, in screens of scroll: straight from cut to cut, as film.json's map is. */
export function at(t: number): number {
  let i = 0;
  while (i < SPANS.length - 1 && t >= CUTS[i + 1]) i++;
  const { P0, P1 } = SPANS[i];
  return P0 + ((t - CUTS[i]) / (CUTS[i + 1] - CUTS[i])) * (P1 - P0);
}

/** On the way in (seconds from its beginning): the other lamps come on, one after another, from the middle out. */
export const LAMPS_ON = { from: 0.91, to: 2.51, count: 11 };
/** ...and the empty board wakes: a wave of flaps runs over it from the left (seconds before the film's own nought). */
export const BOARD_WAKES = { from: 1.75, to: 0.35 };

/**
 * Words that belong to the picture, and how much of its width they need: from when to when (seconds of film), 0..1. A
 * phone held upright sees two fifths of it; there the picture stands less tall for so long, and shows them whole
 * (reel.ts, `width`). A film may bring its own (film.json `whole`).
 */
export const WHOLE: [from: number, to: number, share: number][] = [
  // The board: The quiet leak.
  [-0.6, 9.2, 0.56],
  // The phone, close: Decks built to last.
  [102.8, 104, 0.48],
  // The reply: Hi Sam, thanks for the details.
  [108.7, 113.5, 0.48],
  // By night: A person will reply by 10am. And under it her card, on its way to the owner's tray.
  [114.85, 116.1, 0.66],
  // The owner, and the whole of the question they answer.
  [117.7, 118.6, 0.47],
];

export const SECONDS = {
  // THE WEBSITE: a phone for a gate, a page that will not load.
  /** The page starts to load, and its seconds are counted (COUNTS.page). */
  tap: 16.2,
  /** The shutter sticks, then goes up, and is up. */
  stuck: 25.5,
  open: 25.9,
  up: 26.57,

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
  /** The email never stops: every second or so another comes down on the pile, all the while the owner turns the wheel. */
  oneMore: [77.24, 78.31, 79.43, 80.5, 81.64, 82.97],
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
  nFill: [120.95, 123.7, 127.75],
  nStamp: [122.55, 126.0, 129.5],
  nReview: 131.6,
  /** (Each as it has all but turned over to gold.) */
  nStars: [132.7, 133.08, 133.46, 133.84, 134.22],
  nThanks: 134.75,
  nRemind: 139.85,
  nBooked: 141.1,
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
    34.32, 34.59, 34.81, 34.99, 35.15, 35.3, 35.35, 35.36, 35.36, 35.48, 35.48, 35.49, 35.49, 35.6, 35.6, 35.6, 35.61, 35.61, 35.71, 35.71, 35.71, 35.72, 35.72, 35.72, 35.81,
    35.81, 35.82, 35.82, 35.82, 35.83, 35.91, 35.92, 35.92, 35.92, 35.93, 35.93, 36.01, 36.02, 36.02, 36.02, 36.03, 36.03, 36.11, 36.12, 36.12, 36.12, 36.13, 36.13, 36.21, 36.22,
    36.22, 36.22, 36.23, 36.23, 36.31, 36.31, 36.32, 36.32, 36.32, 36.33, 36.41, 36.41, 36.41, 36.42, 36.42, 36.42, 36.5, 36.5, 36.51, 36.51, 36.51, 36.52, 36.59, 36.6, 36.6,
    36.6, 36.61, 36.61, 36.68, 36.68, 36.69, 36.69, 36.7, 36.7, 36.77, 36.77, 36.78, 36.78, 36.78, 36.79, 36.85, 36.86, 36.86, 36.86, 36.87, 36.87, 36.93, 36.94, 36.94, 36.94,
    36.95, 37.02, 37.02, 37.03, 37.03, 37.03, 37.11, 37.11, 37.11, 37.12, 37.21, 37.21, 37.22, 37.22, 37.32, 37.32, 37.32, 37.45, 37.45, 37.45, 37.59, 37.59, 37.76, 37.76, 37.96,
    37.97, 38.22,
  ],
  /** In the morning eleven go off the top of the pile, all at once. */
  inbox: Array.from({ length: 11 }, (_, i) => SECONDS.slide + 0.7 + i * 0.06),
  /** Nothing is dropped at the presses. */
  admin: [] as number[],
  /** The last belt ends in mid-air: six ahead of Sam, and Sam. */
  followup: [
    58.29, 58.87, 59.44, 60.02, 60.6, 61.23, 63.55,
  ],
  /** The turn, as the hall's clock runs back: what was stamped on Sam's tile comes off again. Paid, the invoice, the quote, the sheet. */
  undo: [89.72, 90.2, 90.68, 91.16],
  /** The year goes by in the tree: from here, and as the bubble says March, June, September and December. */
  year: [135.0, 135.8, 136.9, 138.02, 138.95],
  /** And it goes by for everyone else: a wave down the line, each tile but Sam's turns round once, and here it stands again, with another name on it. */
  names: Array.from({ length: 14 }, (_, i) => 137.1 + i * 0.1548).filter((_, i) => i !== 6),
  /** What the board on the wall says changes: its flaps turn over, and are heard. (While it is a clock: `minuteAt`.) */
  board: [0.35, 9, 24.6, 27.2, 34, 46.6, 50.1, 53.6, 55.3, 59, 71, 90.6, 113.7, 118.6, 121, 129.4, 132.4, 143.6],
};

/** The evening's breeze off the sea, once the great door stands open: it takes the tree's petals over the floor. [second of film, how strongly it blows]. */
export const BREEZE: [number, number][] = [[151.2, 0], [152.5, 0.25], [153.5, 0.5], [154.9, 1], [156, 0.65], [156.9, 0.7], [158, 1], [159.2, 0.7], [160, 0.5]];

/** The last of the sun goes up over the person, from their feet to their head, and is on their face as they press the lamp: how high it is. [second of film, 0 to 1]. */
export const LAST_SUN: [number, number][] = [[148.7, 0], [150.3, 1], [150.7, 1], [153.2, 0]];

/** How long a mark takes to come off (seconds of film). */
export const UNDO = 0.38;

/** The clock on the wall, minute by minute, where the board shows it: from, to (seconds of film). */
export const CLOCK: [number, number][] = [
  [9, 24.6],
  [27.2, 46.6],
  [90.6, 113.7],
];

/**
 * What it says there: [second of film, minutes since the first midnight], straight in between. The evening goes by, then all
 * of the night in a rush, then the morning; at the turn it runs back to the evening, and Sam writes again.
 */
export const HOURS: [number, number][] = [
  [9, 1176], [12.2, 1178], [27.2, 1179], [32.6, 1180], [33.95, 1180.8], [34.2, 1182.9], [34.4, 1191.7], [34.58, 1208.3], [34.68, 1221], [34.78, 1236.2], [34.9, 1256.5],
  [35.05, 1285.8], [37.75, 1839.7], [38.02, 1892], [38.25, 1931], [38.47, 1958.9], [38.68, 1977.9], [38.9, 1988.6], [38.93, 1989.5], [38.98, 1990.7], [39.02, 1991.4],
  [39.07, 1992.1], [39.12, 1992.6], [39.17, 1992.8], [39.3, 1993], [44, 1994.7], [46.6, 1994.7], [90.4, 2867], [90.8, 2866.2], [91.12, 2862.5], [91.42, 2855.3],
  [91.72, 2844], [92.03, 2827.4], [92.38, 2804.3], [92.75, 2776], [93.77, 2691.9], [94.08, 2669.2], [94.38, 2651], [94.73, 2634.9], [95.08, 2624.5], [95.45, 2619.2],
  [95.9, 2618], [103.59, 2618], [103.6, 2620], [108.79, 2620], [108.8, 2621], [113.7, 2621],
];
export function minuteAt(t: number, hours = HOURS): number {
  let i = 0;
  while (i < hours.length - 2 && t >= hours[i + 1][0]) i++;
  const [[a, m], [b, n]] = [hours[i], hours[i + 1]];
  return Math.floor(m + (n - m) * Math.min(1, Math.max(0, (t - a) / (b - a))) + 0.03);
}
