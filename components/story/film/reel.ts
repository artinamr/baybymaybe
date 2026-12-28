import type { PartId } from "@/content/story";
import { early } from "../store";
import { Track, road, type Curve } from "./curve";

/**
 * THE REEL: what public/story/film.json says about the footage (tools/film/
 * encode.py writes it). Times are seconds of film; `map` ties them to the
 * scroll (P, screens), straight from key to key (its corners are rounded
 * here). Positions are parts of the picture, 0..1 from its top left corner.
 */
export type Depth = { y: number; w: number; h: number; rows: number; near: number; far: number; curve: "log" | "inverse" | "linear" };

/** How a coded frame is laid out: the picture in its top left, the depth picture under it. */
export type Layout = { size: [number, number]; coded: [number, number]; depth: Depth | null };

/** One encode of the film, at one size: the film's own, or a lighter one (these say how they are laid out; film.json leaves it out for the others). */
export type Stream = Layout & {
  /** "av1", "h264"; "av1-720", "h264-720". */
  name: string;
  /** For VideoDecoder. */
  codec: string;
  /** A key frame every so many frames, always. */
  gop: number;
  bytes: number;
  /** [file, bytes, its first frame] */
  chunks: [string, number, number][];
};

export type FilmDoc = {
  v: number;
  id: string;
  fps: number;
  frames: number;
  /** The picture, in the top left of the coded frame. */
  size: [number, number];
  coded: [number, number];
  /** The depth picture under it: from row `y`, cut into strips of `rows` side by side. What white and black mean, in metres. */
  depth?: Depth | null;
  map: [number, number][];
  /** [t, x, y]: what must stay in view when the window isn't the picture's shape. */
  focus: number[][];
  /** [t, 0..1]: the light in the reader's hand; the dust; how far the picture gives under the pointer; how far it drifts at rest. */
  lamp: number[][];
  dust: number[][];
  parallax: number[][];
  creep: number[][];
  /** Where the picture turns to the page's paper (P). */
  paper: [number, number];
  /** Parts you can point at: [t, x0, y0, x1, y1]. */
  spots?: { part: PartId; keys: number[][] }[];
  /** Takes back the lift the shadows were given for the encoder (evenly sampled). */
  ungrade?: number[] | null;
  camera?: { file: string; keys: number; up: "y" | "z" } | null;
  posters?: { step: number; w: number; h: number; cols: number; rows: number; count: number; sheets: string[] } | null;
  streams: Stream[];
  /** The picture alone, finished, for browsers that can only play a video. */
  tape?: { file: string; bytes: number; size: [number, number] } | null;
};

export const BASE = `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/story/`;

export class Reel {
  private map: Curve;
  private focus: Track;
  private lamps: Track;
  private dusts: Track;
  private gives: Track;
  private creeps: Track;
  private spots: { part: PartId; t: Track }[];
  /** Seconds. */
  readonly length: number;

  constructor(readonly doc: FilmDoc) {
    this.map = road(doc.map);
    this.length = (doc.frames - 1) / doc.fps;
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
  /** Seconds of film to a screen of scroll there. */
  pace(P: number) {
    return this.map.slope(P);
  }
  focusX(t: number) {
    return this.focus.at(t, 0);
  }
  focusY(t: number) {
    return this.focus.at(t, 1);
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

/** Fetch film.json (checked with the server every time: it names the current film's files). */
export async function loadReel(signal: AbortSignal): Promise<Reel> {
  const first = early.reel;
  early.reel = null;
  const res = (await first?.catch(() => null)) ?? (await fetch(`${BASE}film.json`, { cache: "no-cache", signal }));
  if (!res.ok) throw new Error(`film.json: ${res.status}`);
  const doc = (await res.json()) as FilmDoc;
  if (doc.v !== 1 || !doc.frames || !doc.streams?.length) throw new Error("film.json: not a film this page can play");
  for (const s of doc.streams) {
    s.size ??= doc.size;
    s.coded ??= doc.coded;
    s.depth = doc.depth ? { ...doc.depth, ...s.depth } : null;
  }
  return new Reel(doc);
}
