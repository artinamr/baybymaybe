import type { Counts } from "./tally";
import type { PartId } from "@/content/story";
import { patient } from "../seen";
import { askReel, early } from "../store";
import { Track, road, type Curve } from "./curve";
import { range, smooth } from "./ease";
import { Line } from "./line";
import { WHOLE } from "./script";

/**
 * THE REEL: what public/story/film.json says about the footage (tools/film/
 * encode.py writes it). Times are seconds of film; `map` ties them to the
 * scroll (P, screens), straight from key to key (its corners are rounded
 * here). Positions are parts of the picture, 0..1 from its top left corner.
 *
 * Before the film's first picture come those of THE WAY IN, from the start
 * screen to where the film begins: their seconds count down to nought.
 */
export type Depth = { y: number; w: number; h: number; rows: number; near: number; far: number; curve: "log" | "inverse" | "linear" };

/** How a coded frame is laid out: the picture in its top left, the depth picture under it. (`codec`: a stream's; the plain video has none.) */
export type Layout = { size: [number, number]; coded: [number, number]; depth: Depth | null; codec?: string };

/** One encode of the film, at one size: the film's own, or a lighter one (these say how they are laid out; film.json leaves it out for the others). */
export type Stream = Layout & {
  /** "av1", "hevc", "h264"; the lighter ones "av1-720" and so on. */
  name: string;
  /** For VideoDecoder. */
  codec: string;
  /** A key frame every so many frames, always. */
  gop: number;
  bytes: number;
  /** [file, bytes, its first frame] */
  chunks: [string, number, number][];
};

/** THE START SCREEN: the hall with its one lamp at every angle of its swing (door.ts). */
export type DoorDoc = {
  /** So many pictures, evenly from `-reach` to `reach` degrees; the middle one hangs straight. */
  count: number;
  reach: number;
  /** Which of them each picture of the stream is: the coarse steps come first. */
  order: number[];
  focus: [number, number];
  /** The lamp itself on each: its middle, and how a metre along it and a metre up it lie there [u, v, ux, vx, uy, vy]. */
  track?: number[][] | null;
  /** One beside each of the film's own, by the same name (one with a strip under its pictures says how that lies: `depth`). */
  streams: Stream[];
};

/**
 * THE SHARP STILLS (sharp.ts): their size, and [the picture of the film it is, file, bytes, how many pixels the film moves there from one
 * picture to the next; the same still in the film's own size, bytes].
 */
export type RestDoc = { size: [number, number]; items: [number, string, number, number, string?, number?][] };

/**
 * THE LAMP IN THE READER'S HAND, where the film rests by night (lamp.ts): what those pictures are made of (four of this
 * size, one under the other, in each file; behind them how near everything is, small and soft), and how the lamp goes:
 * how far along the hand's ray it hangs and how far beside it, how soon its light is gone, its colour; and the film's
 * own curve: what is seen of a grey light from 2^span[0] to 2^span[1], evenly.
 */
export type LampDoc = {
  size: [number, number];
  /** How often the fine part of the distance goes to and fro. */
  folds: number;
  soft: [number, number];
  near: number;
  far: number;
  at: number;
  off: [number, number];
  pool: number;
  warm: [number, number, number];
  span: [number, number];
  curve: number[];
  /** [the picture of the film it is, file, bytes of its pictures, all of its bytes, half the view's width a metre away] */
  items: [number, string, number, number, number][];
};

export type FilmDoc = {
  v: number;
  id: string;
  fps: number;
  /** All of them, those of the way in too. */
  frames: number;
  /** How many of them come before the film; how many of those (the last ones) are the way in; and whether they have their depth with them. */
  lead?: number;
  way?: number;
  deep?: boolean;
  door?: DoorDoc | null;
  rest?: RestDoc | null;
  lamps?: LampDoc | null;
  /** The picture, in the top left of the coded frame. */
  size: [number, number];
  coded: [number, number];
  /** The depth picture under it: from row `y`, cut into strips of `rows` side by side. What white and black mean, in metres. */
  depth?: Depth | null;
  /**
   * The colour of the depth picture says how far everything goes by itself, in points of 1920: in one `per`th of a second
   * of film, and at most `top` (on the start screen: from one picture of its lamp to the next). Then two pictures can be
   * moved to any moment between them (glsl.ts, MOVE).
   */
  moves?: { per: number; top: number } | null;
  map: [number, number][];
  /** [t, x, y]: what must stay in view when the window isn't the picture's shape. */
  focus: number[][];
  /** [from, to, share]: words in it that need so much of its width (script.ts, WHOLE, if it says nothing). */
  whole?: [number, number, number][];
  /** [t, 0..1]: the light in the reader's hand; the dust; how far the picture gives under the pointer; how far it drifts at rest. */
  lamp: number[][];
  dust: number[][];
  parallax: number[][];
  creep: number[][];
  /** Where the picture turns to the page's paper (P). */
  paper: [number, number];
  /** When things are counted in the picture (seconds), if the footage says so itself. */
  counts?: Counts;
  /** Parts you can point at: [t, x0, y0, x1, y1]. */
  spots?: { part: PartId; keys: number[][] }[];
  /** Takes back the lift the shadows were given for the encoder (evenly sampled). */
  ungrade?: number[] | null;
  camera?: { file: string; keys: number; up: "y" | "z" } | null;
  posters?: { step: number; w: number; h: number; cols: number; rows: number; count: number; sheets: string[] } | null;
  streams: Stream[];
  /** While the film is still being drawn: the seconds of it where a preview stands in. */
  drafts?: [number, number][];
  /** The picture alone, finished, for browsers that can only play a video: [file, bytes, its first frame], one after another. */
  tape?: { size: [number, number]; bytes: number; pieces: [string, number, number][] } | null;
};

/** So long it takes (seconds of film) to give way to words that need more of the width, and to come back. */
const GIVES = 1.3;

export class Reel {
  private map: Curve;
  private focus: Track;
  private lamps: Track;
  private dusts: Track;
  private gives: Track;
  private creeps: Track;
  private spots: { part: PartId; t: Track }[];
  /** Seconds: of the film; of the way in before it. */
  readonly length: number;
  readonly before: number;

  constructor(readonly doc: FilmDoc) {
    this.map = road(doc.map);
    const lead = doc.lead ?? 0;
    this.length = (doc.frames - lead - 1) / doc.fps;
    this.before = (doc.way ?? lead) / doc.fps;
    this.focus = new Track(doc.focus);
    this.lamps = new Track(doc.lamp);
    this.dusts = new Track(doc.dust);
    this.gives = new Track(doc.parallax);
    this.creeps = new Track(doc.creep);
    this.spots = (doc.spots ?? []).map((s) => ({ part: s.part, t: new Track(s.keys) }));
  }

  /** Scroll to film time and back. */
  t(P: number) {
    return Math.min(this.length, Math.max(0, this.map.at(P)));
  }
  P(t: number) {
    return this.map.back(t);
  }
  /** A second of film as a place among the stream's pictures, and back. */
  frame(t: number) {
    return t * this.doc.fps + (this.doc.lead ?? 0);
  }
  time(x: number) {
    return (x - (this.doc.lead ?? 0)) / this.doc.fps;
  }
  /** Is this second still a preview, whose pictures are fewer than the film's own? */
  draft(t: number) {
    return !!this.doc.drafts?.some(([from, to]) => t >= from && t < to);
  }
  /** Seconds of film to a screen of scroll there. */
  pace(P: number) {
    return this.map.slope(P);
  }
  focusX(t: number) {
    return this.look(t, 0);
  }
  focusY(t: number) {
    return this.look(t, 1);
  }
  /** (On the way in it goes over from the start screen's to the film's.) */
  private look(t: number, i: 0 | 1) {
    const door = this.doc.door?.focus;
    const at = this.focus.at(t, i);
    if (t >= 0 || !door || !this.before || this.focus.from < 0) return at;
    return door[i] + (at - door[i]) * smooth(range(t, -this.before, 0));
  }
  /** How much of its width a window sees at t that otherwise sees `seen` of it: more, where there are words that need it. */
  width(t: number, seen: number) {
    const all = this.doc.whole ?? WHOLE;
    const need = (i: number) => Math.max(seen, all[i][2]);
    const i = all.findIndex((w) => w[0] > t);
    const b = i < 0 ? all.length : i;
    const a = b - 1;
    const [before, after] = [a >= 0, b < all.length];
    if (before && t <= all[a][1]) return need(a);
    // (From one straight to the next, where there is no time to come back in between.)
    if (before && after && all[b][0] - all[a][1] < 2 * GIVES) return need(a) + (need(b) - need(a)) * smooth(range(t, all[a][1], all[b][0]));
    const back = before ? (need(a) - seen) * (1 - smooth(range(t, all[a][1], all[a][1] + GIVES))) : 0;
    const on = after ? (need(b) - seen) * smooth(range(t, all[b][0] - GIVES, all[b][0])) : 0;
    return seen + Math.max(back, on);
  }
  /**
   * How tall the picture stands at t, of all the height it has (1), where `seen` of its width would be seen at that; `door`: how
   * tall the start screen's stood. On the way in it goes from the one to what the film begins with, straight there.
   */
  tall(t: number, seen: number, door: number) {
    const film = (at: number) => (seen < 1 ? seen / this.width(at, seen) : 1);
    return t < 0 && this.before > 0 && door < 1 ? door + (film(0) - door) * smooth(range(t, -this.before, 0)) : film(t);
  }
  /** What needs to know how near things are (0..1): the way in's pictures may not say, so it comes in with the film. */
  deep(t: number) {
    return !this.before || this.doc.deep ? 1 : smooth(range(t, 0, 1.4));
  }
  lamp(t: number) {
    return this.lamps.at(t);
  }
  dust(t: number) {
    return this.dusts.at(t);
  }
  give(t: number) {
    return this.gives.at(t);
  }
  creep(t: number) {
    return this.creeps.at(t);
  }

  /** The part at a point of the picture: the smallest that holds it. */
  spot(t: number, x: number, y: number): PartId | null {
    let best: PartId | null = null;
    let least = Infinity;
    for (const { part, t: k } of this.spots) {
      if (t < k.from || t > k.to) continue;
      const x0 = k.at(t, 0);
      const y0 = k.at(t, 1);
      const x1 = k.at(t, 2);
      const y1 = k.at(t, 3);
      if (x < x0 || x > x1 || y < y0 || y > y1) continue;
      const a = (x1 - x0) * (y1 - y0);
      if (a < least) {
        least = a;
        best = part;
      }
    }
    return best;
  }
}

/** So long somebody waits for it before the page says that there is no film (seconds). */
const PATIENCE = 20;

/** Read film.json, and what it says about the film's streams put in order. */
export async function loadReel(signal: AbortSignal): Promise<Reel> {
  const line = new Line();
  const doc = await patient(
    async () => {
      const begun = early.reel ?? askReel();
      early.reel = null;
      return JSON.parse(await (await line.whole("film.json", signal, "", begun)).text()) as FilmDoc;
    },
    signal,
    PATIENCE
  );
  if (doc.v !== 1 || !doc.frames || !doc.streams?.length) throw new Error("film.json: not a film this page can play");
  for (const s of doc.streams) {
    s.size ??= doc.size;
    s.coded ??= doc.coded;
    s.depth = doc.depth ? { ...doc.depth, ...s.depth } : null;
  }
  for (const s of doc.door?.streams ?? []) {
    s.coded ??= s.size;
    s.depth = doc.depth && s.depth ? { ...doc.depth, ...s.depth } : null;
  }
  return new Reel(doc);
}
