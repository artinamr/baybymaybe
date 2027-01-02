import type { ChapterId } from "@/content/story";

/**
 * THE FILM'S CLOCK, in screens of scroll: P = scrollY / viewport height over
 * the film's track (docs/STORY.md). Every chapter owns a span of P; inside it
 * the main card (kicker, title, line, fact) and the closing beat have their
 * windows, and the rests are the composed frames the film settles on (the
 * arrow keys step between them, autoplay holds on them to read).
 */

export const FILM_LEN = 29.6;

export type Span = { id: ChapterId; P0: number; P1: number };

export const SPANS: Span[] = [
  { id: "open", P0: 0, P1: 2.4 },
  { id: "website", P0: 2.4, P1: 5.0 },
  { id: "inbox", P0: 5.0, P1: 7.8 },
  { id: "admin", P0: 7.8, P1: 10.6 },
  { id: "followup", P0: 10.6, P1: 12.8 },
  { id: "you", P0: 12.8, P1: 15.0 },
  { id: "turn", P0: 15.0, P1: 18.0 },
  { id: "new-website", P0: 18.0, P1: 19.8 },
  { id: "new-ai", P0: 19.8, P1: 21.8 },
  { id: "new-platform", P0: 21.8, P1: 23.8 },
  { id: "new-followup", P0: 23.8, P1: 25.8 },
  { id: "new-you", P0: 25.8, P1: 28.0 },
  { id: "end", P0: 28.0, P1: FILM_LEN },
];

export const span = (id: ChapterId) => SPANS.find((s) => s.id === id)!;

/** The second of film each chapter starts at, and the film's last: it was shot to these (film.json's map has the same). */
export const CUTS = [0, 14, 29, 44, 58, 68, 79, 98, 108, 120, 131, 143, 156, 160];

/** A place in the scroll, in seconds of film: straight from cut to cut. */
export function secondsAt(P: number): number {
  const i = chapterAt(P);
  const { P0, P1 } = SPANS[i];
  const k = Math.min(1, Math.max(0, (P - P0) / (P1 - P0)));
  return CUTS[i] + k * (CUTS[i + 1] - CUTS[i]);
}

/** The chapter a point of the film belongs to (index into SPANS). */
export function chapterAt(P: number): number {
  for (let i = SPANS.length - 1; i >= 0; i--) if (P >= SPANS[i].P0) return i;
  return 0;
}

/**
 * When each card shows: [in, out] in P; how strong the ground behind its words is at its middle (GROUND, if not said),
 * and where that stands, if it isn't the upper left: at the lower left, or along the foot on both sides (story.css).
 */
export type Card = { id: ChapterId; part: "main" | "second" | "third" | "beat"; in: number; out: number; ground?: number; at?: "low" | "foot" };

/**
 * Enough where the picture is calm. A card over something busier, or brighter, asks for more; by day less will do.
 * (Measured on the film: the least that keeps a title at 5 to 1 or more and the small line at 6 at its worst moment.)
 */
export const GROUND = 0.25;

/**
 * The cards' windows. The main card arrives once its picture has opened and
 * leaves before the beat; the beat closes the chapter. (Worked out from the
 * footage: a card stands while the film's upper left corner is calm.)
 */
export const CARDS: Card[] = [
  { id: "open", part: "main", in: 1.72, out: 2.18 },
  { id: "open", part: "beat", in: 2.23, out: 2.64 },
  { id: "website", part: "main", in: 2.78, out: 3.93, ground: 0.4 },
  // (In a low window the last rows of the hundred reach up to its second line.)
  { id: "website", part: "beat", in: 4.03, out: 4.65, ground: 0.42 },
  // (The next tiles ride by behind its line.)
  { id: "inbox", part: "main", in: 5.11, out: 6.68, ground: 0.56 },
  // (It goes with its rest: then the pile comes in behind its last word.)
  { id: "inbox", part: "beat", in: 7.15, out: 7.54, ground: 0.46 },
  // (A beat for each press, up as its stamp comes down, and gone before the camera moves on to the next.)
  { id: "admin", part: "main", in: 8.0, out: 8.6, ground: 0.34 },
  { id: "admin", part: "second", in: 8.88, out: 9.31, ground: 0.2 },
  { id: "admin", part: "third", in: 9.58, out: 9.92, ground: 0.43 },
  // (Gone before the last press's white dial comes by behind its end.)
  { id: "admin", part: "beat", in: 10.0, out: 10.38, ground: 0.35 },
  { id: "followup", part: "main", in: 10.73, out: 11.79, ground: 0.31 },
  { id: "followup", part: "beat", in: 12.27, out: 12.84, ground: 0.48 },
  // (The clock on the wall comes down through this corner between the two.)
  { id: "you", part: "main", in: 13.6, out: 14.12, ground: 0.46 },
  { id: "you", part: "beat", in: 14.52, out: 14.97, ground: 0.46 },
  // (While the hands come off the wheel, close by; and gone before something bright goes by behind it.)
  { id: "turn", part: "main", in: 15.29, out: 15.59 },
  { id: "turn", part: "beat", in: 17.51, out: 18.12, ground: 0.12, at: "foot" },
  // (Gone before the page's own large words come up behind it.)
  { id: "new-website", part: "main", in: 18.34, out: 18.64, ground: 0.16 },
  // (Gone as Sam picks a time: then the camera goes in, and in a tablet's window the bubble comes up behind it.)
  { id: "new-ai", part: "main", in: 19.8, out: 20.56, ground: 0.12 },
  // (At the lower left: up there the names go by. Gone before the tray it talks about comes past.)
  { id: "new-ai", part: "beat", in: 20.93, out: 21.26, ground: 0.15, at: "low" },
  // (It goes as soon as it has been read: the booking sheet comes under its last word.)
  { id: "new-platform", part: "main", in: 21.87, out: 23.61, ground: 0.34 },
  // (Between the two a year goes by in the tree, and nothing is said.)
  { id: "new-followup", part: "main", in: 23.97, out: 24.48, ground: 0.12 },
  { id: "new-followup", part: "beat", in: 25.28, out: 25.63, ground: 0.12 },
  // (Gone, its last third of a second too, before the line comes up behind it.)
  { id: "new-you", part: "main", in: 26.28, out: 27.03, ground: 0.36 },
];

/** The fact inside a main card takes the line's place a little after it (at the website: as the first give up). */
export const FACT_DELAY = 0.76;

/**
 * Where the picture is light, and the words and controls on it are ink. (Never from a resting place on: it
 * would stand on the edge. The last evening is dusk, until the page's paper comes up.)
 */
const LIGHT: [number, number][] = [
  [17.14, 20.83],
  [21.37, 27.24],
  [29.2, Infinity],
];
export const lightAt = (P: number) => LIGHT.some(([a, b]) => P >= a && P < b);
/** ...and how much of it is day (0..1), as it comes and goes: a white hall is clean, while the night's dark has a fine grain. */
export const dayAt = (P: number) => {
  const soft = (x: number) => x * x * (3 - 2 * x);
  const till = (x: number) => soft(Math.min(1, Math.max(0, x)));
  return Math.max(...LIGHT.map(([a, b]) => till(P - a + 1) * till((b - P) / 0.5 + 1)));
};

/**
 * Composed frames, and the seconds each is held when the film plays by
 * itself: where it comes to rest when you stop, and where the arrow keys and
 * autoplay stop to let you read. Kept clear of the cards' edges, so a rest
 * always has its words fully in.
 */
const STOPS: [number, number][] = [
  // (It opens as far as the second by itself: the whole hall, its name on the wall.)
  [0, 1.0], [1.44, 2.6], [2.06, 4.7],
  // (3.75: the finding has taken the line's place, and this is the time to read it.)
  [2.43, 3.4], [3.2, 4.0], [3.75, 4.7], [4.36, 3.6],
  [5.34, 3.4], [5.98, 2.4], [6.94, 2.6], [7.49, 3.4],
  [8.48, 3.2], [9.2, 2.2], [9.84, 2.4], [10.25, 3.0],
  [11.6, 3.8], [12.62, 3.8],
  // (Both hands on the wheel, the arms wide.)
  [14.03, 4.6], [14.88, 3.2],
  // (The open hands; then the whole hall standing still, just before the tiles begin to tremble. 17.237: from high above, as the new line
  // comes out of the floor, where every name on it stands whole.)
  [15.38, 4.0], [16.05, 2.2], [17.237, 2.6], [17.98, 4.0],
  [18.45, 4.8], [19.01, 1.8],
  // (20.27: the reply in the picture wants reading too. 21.12: so does the answer at night, over her card. 21.517: the morning after, her card, "Answered 8:05am".)
  [20.27, 5.6], [21.12, 3.8], [21.517, 2.4],
  // (23.58: all three of them ticked, the invoice paid.)
  [22.15, 3.8], [22.82, 2.4], [23.58, 3.2],
  // (Five gold stars; and, a year later, booked again. What the bubble says wants reading too.)
  [24.43, 3.6], [25.55, 5.0],
  // (The person beside the lit lamp, to read; then the door open and the way home, without a word on it.)
  [26.68, 4.2], [27.76, 3.4],
  [FILM_LEN, 0],
];
export const RESTS: number[] = STOPS.map((s) => s[0]);

/** How long autoplay holds on a rest (seconds): time to read what is on screen. */
export function dwellAt(P: number): number {
  let best = STOPS[0];
  for (const s of STOPS) if (Math.abs(s[0] - P) < Math.abs(best[0] - P)) best = s;
  return best[1];
}

/**
 * "It only runs while you do." By night the film moves while the reader moves it, and stands when they stop. Then "Let
 * go of the wheel.": from those open hands on it goes on by itself, whenever they do. Nothing says so; whoever does
 * what the film tells them finds out. (clock.ts)
 */
export const LET_GO = 15.38;
/**
 * Seconds from the moment they have let go there: five words to read, and the time to take a hand away. (At every later rest: its
 * own hold.) Whoever stopped a little beside the frame is on their way to it meanwhile, and it stands at least STANDS.
 */
export const LETS_GO = 2.4;
export const STANDS = 0.6;
export const byNight = (P: number) => P < LET_GO - 0.18;

/**
 * What a card says. (Where a chapter has a "second" card, the sentences of the line under its title are dealt
 * out: the first stands under it, and the others follow as beats of their own.)
 */
export function said(c: { id: ChapterId; title: string; line?: string; beat?: string }, part: Card["part"]): { title: string; line?: string } {
  if (part === "beat") return { title: c.beat ?? "" };
  if (!CARDS.some((k) => k.id === c.id && k.part === "second")) return { title: c.title, line: c.line };
  const each = (c.line?.match(/[^.]+\./g) ?? []).map((s) => s.trim());
  return part === "main" ? { title: c.title, line: each[0] } : { title: each[part === "second" ? 1 : 2] ?? "" };
}

/** Where a chapter is entered (the ticks on the bar): its first rest with its first words up. */
export function entry(id: ChapterId): number {
  if (id === "end") return FILM_LEN;
  const s = span(id);
  const c = CARDS.find((k) => k.id === id && k.part === "main");
  return s.P0 && c ? (RESTS.find((r) => r > c.in + 0.05 && r < c.out) ?? s.P0) : s.P0;
}

/**
 * How much scroll there is to a second (seconds a screen), as the scroll's ceiling has it: slower for the slow page, the
 * long night, the flight, the turn. (And from 10 on, where the camera leaves the last press close by: any faster, and
 * what goes past it would flash more than three times in a second. tools/qa/film-ceiling.mjs.)
 */
export function paceAt(P: number): number {
  return P > 5.0 && P < 5.7 ? 6.2
    : P > 5.7 && P < 7.0 ? 7.0
    : P > 16.36 && P < 16.94 ? 11.0
    : P > 15.0 && P < 17.4 ? 7.4
    : P > 9.0 && P < 9.6 ? 6.4
    : P > 10.0 && P < 10.8 ? 6.0
    : P > 11.0 && P < 12.0 ? 6.4
    : P > 24.46 && P < 25.3 ? 7.0
    : P > 26.4 && P < 27.6 ? 6.6
    : 5.4;
}

/**
 * THE SCROLL'S CEILING: however hard the wheel is thrown, the film runs no
 * faster than this many screens a second (about two and a half seconds of film
 * in one: brisk, never a blur). Scrolling is steering, not teleporting.
 */
export function capAt(P: number): number {
  return 2.6 / paceAt(P);
}

/**
 * BY ITSELF IT PLAYS AS IT WAS SHOT: a second of film in a second, one drawn picture to every refresh of the screen. What
 * falls and turns in it, how its people walk, and the score are made for that. (ride.ts)
 * One leg slower than that: here, by the rest it leaves from: `15.38: 0.5` would be half as fast from the open hands on.
 */
const PACE: Record<number, number> = {};
export function paceFrom(rest: number): number {
  for (const at in PACE) if (Math.abs(Number(at) - rest) < 0.01) return PACE[at];
  return 1;
}
/** Milliseconds it takes to get going, and to come to rest again. (Each costs half of that.) */
export const ENDS = 600;

/** How long it takes from one rest to the next (milliseconds). */
export function travelDuration(from: number, to: number): number {
  return ((secondsAt(to) - secondsAt(from)) / paceFrom(from)) * 1000 + ENDS;
}

/** How long it plays from its start to P, holds and all (milliseconds). On a composed frame: until it gets there. */
export function played(P: number): number {
  let ms = 0;
  for (let i = 0; i < RESTS.length - 1 && P > RESTS[i] + 0.01; i++) {
    const [a, b] = [RESTS[i], RESTS[i + 1]];
    ms += dwellAt(a) * 1000 + travelDuration(a, b) * Math.min(1, (P - a) / (b - a));
  }
  return ms;
}

/** Look-dev (`?at=`): which window is open at P (for the overlay's initial state). */
export function cardOn(c: Card, P: number): boolean {
  return P >= c.in && P < c.out;
}
