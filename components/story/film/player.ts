import type { PartId } from "@/content/story";
import { patient, unseen } from "../seen";
import { film } from "../store";
import { FILM_LEN, byNight, capAt, dayAt } from "../timeline";
import { Camera, noStep } from "./camera";
import { Creep, Lean, share } from "./creep";
import { Projector } from "./decode";
import { Door } from "./door";
import { clamp01, range, smooth, spring } from "./ease";
import { Lamps } from "./lamp";
import { Line } from "./line";
import { Motes } from "./motes";
import { ONE, Picture, QUIET, blueNoise, windowOn, type Look, type Slot, type View } from "./picture";
import { Posters } from "./posters";
import type { FilmDoc, Reel, Stream } from "./reel";
import { Stills } from "./sharp";
import { Shelf } from "./shelf";
import { Tape } from "./tape";

/**
 * THE PLAYER. It is told once a frame where the film's clock stands (P) and
 * where the reader's hand is, and puts the right picture on the screen:
 *
 *   shelf (the encoded film, fetched round the playhead)
 *     -> projector (decodes it into textures, both ways)
 *       -> picture (draws the moment between two film frames, and all that is live on top).
 *
 * It never shows black and never stops the page: when the film can't keep up
 * it holds the clock back a little (`film.wait`), then lets the small
 * stand-in pictures carry on until the film itself is there again.
 *
 * Before the film there is the start screen (door.ts: the lamp under the
 * reader's hand), and the way in, which plays by itself (`Now.t`: film time
 * below nought).
 */

export type Hand = {
  /** In the window, pixels. */
  cx: number;
  cy: number;
  /** A mouse or a pen is over the page; and over the picture, not on a control. */
  has: boolean;
  free: boolean;
  /** When it last moved. */
  moved: number;
  /** A finger is on the glass. */
  touch: boolean;
};

export type Now = {
  dt: number;
  /** Milliseconds (the frame's own time), and seconds the film has been running. */
  now: number;
  time: number;
  P: number;
  /** Film time, while it is not the scroll that says it (the start screen, the way in); and whether the film was asked for. */
  t: number | null;
  going: boolean;
  hand: Hand;
  /** Look-dev: nothing moves by itself. */
  freeze: boolean;
  /** Nobody moves the film: it plays by itself, or opens. */
  itself?: boolean;
  /** The reader stopped it on this very picture: it doesn't drift away from it. */
  halted?: boolean;
  /** There are words on the picture (at its upper left). */
  words?: boolean;
};

type Kind = "none" | "film" | "still" | "poster" | "tape" | "door";
/** THE FILM'S SIZES, as they stand beside its own (0): the lighter one (-1), for small windows and thin lines; the large one (1). */
type Rank = -1 | 0 | 1;
type Choice = { stream: Stream; hard: boolean; rank: Rank };

/** Seconds of film the machine must decode in one before the processor is given the job. */
const QUICK = 3.75;
/** Pictures in the decoder at a time: enough for all its threads. */
const QUEUE = 14;
/** Seconds a cut takes to dissolve. */
const FADE = 0.12;
/** ...and the lamp's finer pictures, as they come, take the place of the coarser ones. */
const FINER = 0.35;
/** A sharp still comes over the film's own picture, once that stands; and is gone when it moves on. */
const CLEAR = 0.25;
const UNCLEAR = 0.12;
/** The picture is drawn at least this wide (the canvas's pixels) before a still has anything to add to it; and from here on all of its size is of use. */
const WIDE = 1200;
const WIDER = 2200;
/**
 * The lamp in the hand as true light: only where a card draws all the rest in so many milliseconds (at 1920 x 1080); the
 * seconds it takes to come up, and to go again; how many pictures further it may still be seen while it goes (it is of one
 * picture only); how much of its light the words are spared, and how quickly.
 */
const ABLE = 8;
const KINDLE = 0.7;
const QUENCH = 0.25;
/** (When the film goes on by itself it gets going slowly, and both, the sharp still and the true light, take that much longer to go.) */
const GENTLY = 2.5;
const BEYOND = 6;
const HUSH = 0.7;
const HUSHED = 0.3;
/** Going by itself it is kept to whole pictures (clock.ts); so near to one (a share of the way to the next) it is that one. */
const WHOLE = 0.03;
/** ...and where it comes to a stand on one of its pictures. */
const HERE = 0.06;
/** Up to so many pictures a second every moment between two is the true one (four of them to a refresh); beyond, the nearest picture. */
const TRULY = 260;
/** Seconds of film that should lie ready in the way it runs; with less the clock is held back. */
const LEAD = 0.2;
/** Past this pace (seconds of film in one) not every picture can be shown. */
const FAST = 6;
/** Milliseconds the old picture stays after a jump while the new one is decoded (then its stand-in comes). */
const LAND = 170;
/** Real pixels across the whole picture: up to so many the lighter film has all that the window can show; from so many on the large one has more to show than the film's own size. */
const ENOUGH = 1600;
const MORE = 2100;
/** How many times quicker than it plays a film should arrive: with less, a lighter one is taken; a larger one only with twice that. */
const EASE = 1.5;
/** Seconds of film in hand under which such a line begins to matter (and as many real ones, at the pace it runs), and how long it may. */
const SHORT = 3;
const HASTE = 1.6;
const DRY = 0.35;
/** How long the decoder of a card may be behind. */
const LAME = 8;
/** The film slows down gently before it runs out (what is in hand lasts so many seconds longer), and keeps a little in hand. */
const GLIDE = 2;
const KEEP = 0.35;
/** On its small pictures alone the clock is held back by so much (0..1); and for them it goes on, once it has all but stood for so many seconds. */
const SPARSE = 0.62;
const PARCHED = 2.5;
/**
 * Taken along the line on the bar, the film runs through far more than can be fetched or decoded: the small pictures
 * carry it. What is got ready meanwhile is the place it is being taken to, once that is so many seconds of film away,
 * and the hand has kept it there (within half a second of film) for a moment: the last second before it above all, for
 * that is seen first. A cut leaps farther than any hand can pull.
 * It is seen as through a long exposure then (seconds; all of it from so many times the film's own pace on): one picture
 * melts into the next. A film run through like that flickers, and that is more than unpleasant for some.
 */
const RUNS = 1;
const SURE = 0.08;
const SHY = 0.5;
const LEAP = 12;
const EXPOSED = 0.12;
const RACES = [4, 16];
/** Seconds a lighter film stays, once a line has turned out too thin for the one before it. */
const STAYS = 20;
/**
 * Frames kept as textures: of the lighter film, of its own size, of the large one; on a phone (about 145, 240, 270 and
 * 60 MB). While the start screen is up its lamp has most of them (65, on a phone 33), and the film a few beside them.
 */
const RING = { "-1": 96, "0": 72, "1": 48 };
const PHONE = 40;
const BESIDE = 7;

/** Behind the door: seconds without a picture after which a decoder is given up; seconds the plain video has at least, and how long nothing may happen after that. */
const SILENT = 5;
const PATIENCE = 20;
const HOPE = 8;
/** How long a browser may think about what it can play (milliseconds). */
const SAYS = 4000;
/** The plain video is farther than that from where the film is (seconds): the small pictures stand in for it, until it is all but there. */
const STRAY = 0.5;
const BACK = 0.12;

/** From a camera to itself. */
const STANDS = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];

/** A phone; and what a machine can hold. */
export function machine() {
  const coarse = matchMedia("(pointer: coarse)").matches;
  const phone = coarse && Math.min(window.innerWidth, window.innerHeight) < 600;
  return { phone, threads: navigator.hardwareConcurrency || 4 };
}

function rank(s: Stream, doc: FilmDoc): Rank {
  return Math.sign(s.size[0] - doc.size[0]) as Rank;
}

/** A visitor who saves data; a line known to be thin (one that is only far from its servers may still be a fast one: that is measured). */
function spare() {
  const c = (navigator as { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
  return { save: !!c?.saveData, thin: !!c?.effectiveType?.endsWith("2g") };
}

export class Player {
  private pic: Picture | null = null;
  private line = new Line();
  private shelf: Shelf | null = null;
  private proj: Projector | null = null;
  private posters: Posters | null = null;
  private tape: Tape | null = null;
  private tapes: Slot[] = [];
  private tapeAt = 0;
  /** There is a picture in one of them. */
  private taped = false;
  private motes: Motes | null = null;
  private door: Door | null = null;
  /** Nothing moves on the start screen just now: its lamp is turning, or there is none that swings. */
  get still() {
    return this.busy || !this.door?.ready || this.door.sway.turned;
  }
  /** The lamp hangs still for now: something is being made that would hold up its first swing. */
  busy = false;
  /** The start screen is behind us (or there was none): the way in may run. */
  away = false;
  /** ...and what the start screen had of the card is to be given back, as soon as something else stands on the screen. */
  private sheds = false;
  private fine = 0;
  /** Where the hand was, across the window (none: it wasn't there). */
  private swept: number | null = null;
  private cam: Camera | null = null;
  private step = noStep();
  /** How the camera goes from one of two pictures to the other, and back. */
  private there = noStep();
  private back = noStep();
  private creep = new Creep();
  private lean = new Lean();
  private stills: Stills | null = null;
  /** The still at this rest, and how much of it is seen. */
  private pin = -1;
  private clear = 0;
  /** The lamp's true light: the rest it has here, how much of it is seen; and whether it has turned out too much for this machine. */
  private lamps: Lamps | null = null;
  private lampAt = -1;
  private truth = 0;
  private dim = false;
  private hush = 0;
  private choices: Choice[] = [];
  private stream: Choice | null = null;
  /** Which of its sizes the film plays in; and the largest this machine can decode in time. */
  private rank: Rank | null = null;
  private cap: Rank = 1;
  private weighed = false;
  /** Another stream being got ready, because this one can't keep up (`alone`: on a thin line), or the window has grown. */
  private next: { choice: Choice; shelf: Shelf; alone: boolean } | null = null;
  private grown = 0;
  private abort = new AbortController();
  private closed = false;
  private down = false;
  /** The first stretch can play. */
  ready = false;
  private onReady: () => void = () => {};
  private onFail: (e: Error) => void = () => {};
  private mode: "film" | "tape" | "bare" = "film";
  /** Seconds the door has waited (while the page could be seen). */
  private waited = 0;
  private tried = false;
  private measured = false;

  /* where the film is */
  private t0 = 0;
  private x = -1;
  private v = 0;
  private dir = 1;
  /** Where the hand on the bar is taking it, and how long that has been so. */
  private goal = 0;
  private sure = 0;
  /** What is in hand, the way it runs: the first picture that isn't decoded; the first that hasn't come; the seconds up to there (all there is that way: never short). */
  private edge = 0;
  private end = 0;
  private stock = 0;
  /** Milliseconds the right picture has been missing; and since a jump (none: far off). */
  private late = 0;
  private since = Infinity;
  private short = 0;
  private dry = 0;
  private kind: Kind = "none";
  private at = 0;
  private was = 0;
  private fade = FADE;
  /** How wide the film's picture on the screen is (whichever of its sizes it comes from). */
  private grain = 0;
  private fresh = false;
  private looks: Look[] = [];
  private li = 0;

  /* the reader's hand */
  private hx = { x: 0.5, v: 0 };
  private hy = { x: 0.5, v: 0 };
  private hold = 0;
  private px = { x: 0, v: 0 };
  private py = { x: 0, v: 0 };

  /* the canvas */
  private cw = 1;
  private ch = 1;
  /** It has a place of its own, over the words (a phone held upright: story.css), and how tall it stands in that (0..1). */
  private apart = false;
  private tall = 1;
  private still0 = 0;
  private dpr = 1;
  private most = 2.1e6;
  private scale = 1;
  private gaps: number[] = [];
  private slow = 0;

  /** LEAD, in pictures of this film. */
  private lead = 12;

  frames = 0;
  /** Seconds of film fetched ahead of the playhead (the rest as it goes: not everyone stays to the end). */
  ahead = 45;
  /** The second of film on the screen. */
  get t() {
    return this.reel.time(Math.max(0, this.x));
  }
  /** How much of the page's paper lies over the picture (0..1). */
  paper = 0;
  /** Called after every picture drawn (the checks look at it then). */
  probe: ((p: Player) => void) | null = null;

  constructor(
    private canvas: HTMLCanvasElement,
    private stage: HTMLElement,
    readonly reel: Reel,
    private o: { phone: boolean; threads: number; reduced: boolean; codec: string | null; set: string | null; scale: number; straight: boolean }
  ) {
    this.away = o.straight || o.reduced;
  }

  /* ---- getting ready (behind the door) ------------------------------------------ */

  /** Builds everything; done when the first stretch of film can play. */
  open(): Promise<void> {
    this.canvas.addEventListener("webglcontextlost", this.lost);
    this.canvas.addEventListener("webglcontextrestored", this.found);
    return new Promise((ok, no) => {
      this.onReady = ok;
      this.onFail = no;
      this.build().catch((e) => this.fall(e));
    });
  }

  private async build() {
    const { doc } = this.reel;
    this.lead = Math.max(4, Math.min(12, Math.round(LEAD * doc.fps)));
    const lighter = doc.streams.find((s) => rank(s, doc) < 0)?.size;
    const large = doc.streams.find((s) => rank(s, doc) > 0)?.size;
    // (Whether the large one is worth its while is known only once this card has been tried: `prepare`.)
    this.rank ??= this.o.set ? this.suits() : lighter ? (Math.min(0, this.suits()) as Rank) : 0;
    // (A phone keeps small frames, whichever film they come from.)
    const { phone } = this.o;
    const most: [number, number] = phone ? (lighter ?? [1280, 720]) : (large ?? doc.size);
    const size = phone ? most : this.rank < 0 ? lighter! : this.rank > 0 ? most : doc.size;
    // (Asked first, so the answer is there by the time the card is ready.)
    const asked = this.mode !== "film" || this.choices.length ? null : this.choose();
    try {
      this.pic = new Picture(this.canvas, doc, { slots: this.ring, size, most });
    } catch (e) {
      // (As in `broken`.)
      if (unseen()) throw e;
      return this.openTape(true);
    }
    this.pic.size(this.cw * this.density(), this.ch * this.density());
    film.progress = Math.max(film.progress, 0.12);
    if (doc.posters) this.posters = new Posters(this.pic, doc, this.line, this.abort.signal);
    this.motes = new Motes(this.o.phone ? 160 : 380, ONE);
    const pic = this.pic;
    const idle = window.requestIdleCallback ?? ((f: () => void) => window.setTimeout(f, 60));
    idle(() => !this.closed && pic.noise(blueNoise()));

    if (this.mode !== "film") return;
    if (asked) this.choices = await asked;
    if (this.closed || this.down) return;
    if (!this.stream && !this.choices.length) return this.openTape(false);
    this.stream ??= this.choices.shift()!;
    this.shelf ??= this.shelve(this.stream.stream);
  }

  /** How many frames are kept as textures. */
  private get ring() {
    const { door } = this.reel.doc;
    const n = this.o.phone ? PHONE : RING[`${this.rank ?? 0}`];
    return this.away || !door ? n : Math.max(n, Math.ceil(door.count / this.every) + BESIDE);
  }
  /** Of the lamp's pictures on the start screen every so many are kept. */
  private get every() {
    return this.o.phone ? 2 : 1;
  }

  /** The size this window has a use for: with more pixels than the lighter film's? With more than the film's own, and a card that draws them? */
  private suits(): Rank {
    if (this.o.set) return this.o.set === "light" ? -1 : this.o.set === "large" ? 1 : 0;
    const [W, H] = this.reel.doc.size;
    const { save, thin } = spare();
    if (this.o.phone || save || thin || Math.max(this.cw, (this.ch * W) / H) * Math.min(this.dpr, 2) <= ENOUGH) return -1;
    return (this.cost || this.o.scale) && this.pic && this.pic.across > MORE ? 1 : 0;
  }

  /** Which of the film's streams this browser plays, the best for it first. */
  private async choose(): Promise<Choice[]> {
    const { doc } = this.reel;
    if (typeof VideoDecoder === "undefined" || typeof EncodedVideoChunk === "undefined") return [];
    // (A browser that doesn't say is taken for one that can't: nobody waits at the start screen for an answer.)
    const said = <T,>(p: Promise<T>) => Promise.race([p, new Promise<never>((_, no) => setTimeout(() => no(new Error("no answer")), SAYS))]);
    const ask = async (stream: Stream): Promise<Choice | null> => {
      const [codedWidth, codedHeight] = stream.coded;
      try {
        if (!(await said(VideoDecoder.isConfigSupported({ codec: stream.codec, codedWidth, codedHeight }))).supported) return null;
      } catch {
        return null;
      }
      try {
        const i = await said(
          navigator.mediaCapabilities.decodingInfo({
            type: "file",
            video: { contentType: `video/mp4; codecs="${stream.codec}"`, width: codedWidth, height: codedHeight, bitrate: Math.round(this.pull(stream) * 8), framerate: doc.fps },
          })
        );
        return { stream, hard: i.supported && i.powerEfficient, rank: rank(stream, doc) };
      } catch {
        /* it can be played: that is all we know */
        return { stream, hard: false, rank: rank(stream, doc) };
      }
    };
    const can = (await Promise.all(doc.streams.filter((s) => !this.o.codec || coded(s) === this.o.codec).map(ask))).filter((c) => c !== null);
    // AV1 and HEVC carry ten bits (the night's soft slopes have no steps in them) and the same picture in fewer
    // bytes: the first where the card decodes it (the newest machines), the second on most of the others of the last
    // ten years. By the processor they would keep all of it busy (and a first visit waiting, to find out whether it
    // can): then H.264, which nearly every card takes, and any processor; the other two only where there is none.
    // Before all that: the size that suits the window (the others stand by, should this one be too much).
    // (The large one is for cards alone.)
    const worth = (c: Choice) => WORTH[coded(c.stream)][c.hard ? 0 : this.o.phone ? 2 : 1] + (c.rank === this.rank ? 10 : 0);
    return can.filter((c) => c.rank < 1 || (c.hard && !this.o.phone)).sort((a, b) => worth(b) - worth(a));
  }

  /** Bytes it takes to play a second of it. */
  private pull(s: Stream) {
    return (s.bytes / this.reel.doc.frames) * this.reel.doc.fps;
  }
  /** Where the best of the others is that `may` be taken: the widest that the line brings `ease` times quicker than it plays (or, with `any`, the lightest), in the same codec if there is one. */
  private other(may: (c: Choice) => boolean, ease: number, any: boolean): number {
    const { line } = this;
    const now = coded(this.stream!.stream);
    let best = -1;
    let most = -Infinity;
    this.choices.forEach((c, i) => {
      const brings = !line.sure || line.least > ease * this.pull(c.stream);
      if (!may(c) || !(brings || any)) return;
      const worth = (brings ? 100 + 10 * c.rank : -10 * c.rank) + (coded(c.stream) === now ? 1 : 0);
      if (worth > most) {
        most = worth;
        best = i;
      }
    });
    return best;
  }
  /** Where a lighter film than the one that plays is. */
  private lighter() {
    const now = this.stream!;
    return this.other((c) => c.rank < now.rank && (c.hard || !now.hard), EASE, true);
  }
  /** Where a larger one is that suits this window, if the line brings it with ease. */
  private larger() {
    const now = this.stream!;
    const to = Math.min(this.suits(), this.cap);
    return this.other((c) => c.rank > now.rank && c.rank <= to && (c.hard || !now.hard), 2 * EASE, false);
  }
  /** Another of the streams from here on (the first stretch hasn't played yet: from its start). */
  private take(i: number) {
    const was = this.stream!;
    this.stream = this.choices.splice(i, 1)[0];
    this.choices.push(was);
    this.shelf!.close();
    this.shelf = this.shelve(this.stream.stream);
    this.sized(this.stream);
    this.proj?.change(this.shelf);
  }
  /** Another size plays from here on: more of its frames can be kept, or fewer. */
  private sized(now: Choice) {
    if (this.rank === now.rank) return;
    this.rank = now.rank;
    if (this.proj) this.proj.hold(this.ring);
    else this.pic?.hold(this.ring);
  }

  private shelve(stream: Stream): Shelf {
    const { doc } = this.reel;
    const s = new Shelf(this.line, stream, doc.frames, doc.fps, { budget: (this.o.phone ? 48 : 170) * 1048576, spare: spare().save || this.o.phone });
    s.onMore = () => this.shelf === s && this.proj?.pump();
    return s;
  }

  /** Every frame until the film can play: the textures, the shaders, the first stretch, a trial of the decoder. */
  private prepare() {
    const { pic, shelf, stream } = this;
    const { fps } = this.reel.doc;
    if (!pic || !shelf || !stream) return;
    const room = pic.grow(4);
    const built = pic.built();
    shelf.tick(0, 1, 10);
    this.posters?.tick(0, false);
    const first = Math.round(2.4 * fps);
    film.progress = Math.max(film.progress, 0.12 + 0.08 * (built ? 1 : 0) + 0.7 * shelf.part(first));
    if (this.waited > 25 && !shelf.fetched) return this.fall(new Error("the film doesn't arrive"));
    if (!room || !built) return;
    if (!this.measured) {
      this.measured = true;
      void this.fit();
    }
    // Before any of it is shown: is the line slower than this film plays (and some)? Then the lighter one. Or has the
    // window more to show than this one has, on a card that draws it all, and the line is good? Then the large one.
    if (!this.weighed && this.line.sure && (this.cost || this.o.scale || this.waited > 2.5)) {
      this.weighed = true;
      const slow = this.line.rate < EASE * this.pull(stream.stream);
      const i = this.o.set && this.o.set !== "large" ? -1 : slow ? this.lighter() : this.larger();
      if (i >= 0) return this.take(i);
    }
    // The trial needs a run of pictures to be a fair one.
    const run = stream.stream.gop * 2;
    if (!this.proj) {
      if (!shelf.spans(0, run - 1)) return;
      this.proj = new Projector(pic, shelf, QUEUE);
      this.proj.onFail = () => this.broken();
    }
    const proj = this.proj;
    proj.want(0, 1, 0);
    // (A phone's ring holds fewer than that: then all it holds.)
    if (proj.decoded < Math.min(run, 48, pic.slots.length - 4)) {
      // (Nothing comes out of this decoder, for some fail without a word; or hardly anything: the next one.)
      this.trial += this.dt;
      this.silent = proj.out > this.heard ? 0 : this.silent + this.dt;
      this.heard = proj.out;
      if (this.silent > SILENT || this.trial > 12) this.broken();
      return;
    }
    if (!this.tried) {
      this.tried = true;
      // Too slow by the processor: one that asks less of it, from the start.
      if (!this.o.set && !stream.hard && coded(stream.stream) !== "h264" && proj.rate < QUICK * fps) {
        const wide = stream.stream.size[0];
        const i = this.choices.findIndex((c) => (c.stream.size[0] <= wide && (c.hard || coded(c.stream) === "h264")) || c.stream.size[0] < wide);
        if (i >= 0) return this.take(i);
      }
    }
    // Enough to begin with, for the line it comes down: the first seconds if it comes quicker than it plays, more if not.
    const need = (this.pull(this.stream!.stream) * 1.4) / Math.max(1, this.line.rate);
    const enough = Math.min(8, 2.4 * Math.max(1, need));
    film.progress = Math.max(film.progress, 0.9);
    if (!shelf.spans(0, Math.round(enough * fps)) && this.waited < 9) return;
    this.ready = true;
    this.onReady();
    // (Its camera, for the moments between two pictures: a third of a megabyte that nobody should have to wait for.)
    if (!this.cam) void patient(() => Camera.load(this.reel.doc, this.line, this.abort.signal), this.abort.signal, 120).then((c) => (this.cam = c), () => {});
  }

  /** How sharp the picture is drawn: what a frame costs here, measured where nobody sees it (again with what is seen: `now`). */
  private async fit(now?: Look) {
    const { pic } = this;
    if (!pic || this.o.scale) return;
    const l: Look = now ? { ...now, mix: 0.5, moved: pic.moves && now.a.goes, lamp: 1, dust: 1, lit: null, truth: 0 } : { ...this.look(0), a: pic.stand[0], b: pic.stand[1], mix: 0.5, moved: pic.moves, px: 0.5, py: 0.5, lamp: 1, dust: 1 };
    if (!now) this.motes?.step(0.016, 0, null, { x: 0.5, y: 0.5, vx: 0, vy: 0, on: 0 }, 0);
    // (The best answer counts: a card is never quicker than it is.)
    const ms = Math.min(this.cost || Infinity, await pic.cost(l, this.motes, 1920, 1080));
    if (this.pic !== pic || !(ms < Infinity)) return;
    this.cost = ms;
    // A frame leaves about seven milliseconds for the picture (the rest is the decoder's and the browser's).
    const most = Math.min(this.o.phone ? 2.2e6 : 4.3e6, Math.max(0.75e6, (1920 * 1080 * 7) / Math.max(0.2, ms)));
    if (now && most < this.most * 1.08) return;
    this.most = most;
    this.size(this.cw, this.ch, this.dpr);
  }
  private cost = 0;
  /**
   * A machine may be busy with something else in the very moment it is measured, and would be taken for a slow one for the
   * whole visit. So if the answer left something out (the lamp's true light, or some of the sharpness), it is asked again
   * where the film stands and the hand is still; a few times at most.
   */
  private second(dt: number, l: Look, rest: boolean) {
    this.stood = rest && Math.abs(this.hx.v) + Math.abs(this.hy.v) < 0.02 ? this.stood + dt : 0;
    if (!this.asks || this.stood < 2 || this.scale < 1) return;
    const full = Math.min(this.dpr, this.o.phone ? 1.75 : 2) ** 2 * this.cw * this.ch;
    if (!(this.cost >= ABLE && this.reel.doc.lamps && !this.dim) && this.most >= Math.min(full, this.o.phone ? 2.2e6 : 4.3e6)) return;
    this.asks--;
    this.stood = -4;
    void this.fit(l);
  }
  private asks = 3;
  private stood = 0;
  private trial = 0;
  private silent = 0;
  private heard = 0;
  private dt = 0;

  /* ---- the canvas ------------------------------------------------------------------ */

  private density() {
    const cap = this.o.scale || Math.min(this.dpr, this.o.phone ? 1.75 : 2);
    return this.o.scale || Math.min(cap, Math.sqrt(this.most / Math.max(1, this.cw * this.ch))) * this.scale;
  }

  /** The stage's size (CSS pixels); `still`: how tall the start screen's picture stands. The canvas is drawn again before anyone can see it empty. */
  size(w: number, h: number, dpr: number, still = this.still0) {
    this.cw = Math.max(1, w);
    this.ch = Math.max(1, h);
    this.still0 = still;
    this.dpr = dpr;
    this.apart = h < 0.9 * window.innerHeight;
    const { pic } = this;
    if (!pic || this.down) return;
    this.stands(this.t0);
    for (const l of this.looks) l.tall = this.tall;
    const k = this.density();
    const W = Math.max(1, Math.round(w * k));
    const H = Math.max(1, Math.round(h * k));
    if (W === this.canvas.width && H === this.canvas.height) return;
    pic.size(W, H);
    this.pace = 0;
    if (this.kind !== "none") {
      pic.again();
      this.probe?.(this);
    }
  }

  /** What stands on the screen, as a picture of its own (none, if nothing does). */
  copy(): HTMLCanvasElement | null {
    const { pic, canvas } = this;
    if (!pic || this.down || this.kind === "none") return null;
    // (By now the canvas has forgotten what it showed.)
    pic.again();
    const c = document.createElement("canvas");
    c.width = canvas.width;
    c.height = canvas.height;
    c.getContext("2d")?.drawImage(canvas, 0, 0);
    return c;
  }

  /**
   * A phone held upright sees two fifths of the picture's width. Where words in it need more than that (reel.ts, `width`)
   * the picture stands less tall for so long, and shows them whole: the room under it grows by what it gives up. So does
   * the start screen's, above its words (story.css, `--box`).
   */
  private stands(t: number) {
    const { reel, ch } = this;
    const [W, H] = reel.doc.size;
    const seen = ((this.cw / ch) * H) / W;
    const tall = this.apart ? reel.tall(t, seen, this.still0 > 0 ? Math.min(1, this.still0 / ch) : 1) : 1;
    if (Math.abs(tall - this.tall) < 1e-4 && (tall < 1 || this.tall === 1)) return;
    this.tall = tall;
    this.stage.style.transform = tall < 1 ? `scaleY(${tall.toFixed(4)})` : "";
  }

  /** Only a machine that has clearly slowed (hot, or busy) gives way, and only downward. */
  private watch(dt: number) {
    this.gaps.push(dt);
    if (this.gaps.length < 90) return;
    const median = this.gaps.sort((a, b) => a - b)[45];
    this.gaps.length = 0;
    this.slow = median > Math.max(0.024, 1.25 * this.pace) ? this.slow + 1 : 0;
    if (this.slow < 2 || this.scale < 0.65 || !this.pic || this.o.scale) return;
    this.slow = 0;
    // Is it the picture, or the browser keeping a pace of its own? (A screen of thirty a second, a battery that is being saved.
    // Then that is its pace, and it isn't asked again until it goes slower still: being asked holds the film up.)
    const l = this.looks[this.li];
    if (!l) return;
    void this.pic.cost({ ...l }, this.motes, this.canvas.width, this.canvas.height).then((ms) => {
      if (this.closed || this.down || !(ms < Infinity)) return;
      if (ms <= 9) this.pace = median;
      // (The lamp's true light goes first.)
      else if (this.truth > 0) this.dim = true;
      else {
        this.scale *= 0.84;
        this.size(this.cw, this.ch, this.dpr);
      }
    });
  }
  /** Seconds from one picture to the next, as this browser paces them (none: as fast as the screen). */
  private pace = 0;

  /* ---- once a frame ------------------------------------------------------------------ */

  /** Before the film can play. */
  wait(dt: number) {
    if (this.closed || this.ready) return;
    if (this.down) return this.bereft(dt);
    this.dt = dt;
    this.waited += dt;
    try {
      if (this.mode === "film") this.prepare();
      else this.trust(dt);
    } catch (e) {
      this.refused(e as Error);
    }
  }

  /** The plain video: its first picture, or nothing for so long that there won't be one. */
  private trust(dt: number) {
    const { tape, reel } = this;
    this.pic?.built();
    this.pic?.grow(0);
    if (!tape) return;
    tape.follow(reel.frame(-reel.before) / reel.doc.fps, 0, performance.now());
    this.silent = tape.here || this.line.silence > 3 ? this.silent + dt : 0;
    if (this.waited > PATIENCE && this.silent > HOPE) this.fall(new Error("the video doesn't come"));
  }

  frame(n: Now) {
    if (this.closed) return;
    if (this.down) return this.bereft(n.dt);
    const { reel } = this;
    const { fps, frames } = reel.doc;
    const { dt } = n;
    const still = this.o.reduced || n.freeze;
    const alone = n.t !== null || !!n.itself;

    // Where the film is: the clock's place, and the drift of a rest on top of it.
    const t0 = n.t ?? reel.t(n.P);
    const pace = dt > 0 ? (t0 - this.t0) / dt : 0;
    if (Math.abs(t0 - this.t0) > 1.5) this.creep.cut();
    this.t0 = t0;
    const moving = Math.abs(pace) > 0.03;
    // (By night, when nobody moves it, nothing moves: "It only runs while you do." By day it drifts a little.)
    // (On the start screen the lamp is what lives. Where the film stands it stands on one of its pictures, whole: where there is a sharp still of a rest, or the lamp in the hand can light it, on that one.)
    const pin = (this.pin = n.t === null ? (this.stills?.at(reel.frame(t0)) ?? -1) : -1);
    const lampAt = (this.lampAt = n.t === null ? (this.lamps?.at(reel.frame(t0)) ?? -1) : -1);
    const stands = n.t === null && (still || n.halted || byNight(n.P));
    const on = pin >= 0 ? this.stills!.frame(pin) : lampAt >= 0 ? this.lamps!.frame(lampAt) : stands ? Math.round(reel.frame(t0)) : -1;
    const stand = on >= 0 ? reel.time(on) - t0 : null;
    const drift = this.mode !== "film" || n.t !== null ? 0 : still ? (moving ? 0 : (stand ?? 0)) : this.creep.step(dt, moving, reel.creep(t0), t0, reel.length - t0, stand, pace);
    const t = Math.min(reel.length, Math.max(-reel.before, t0 + drift));
    let x = reel.frame(t);
    if (Math.abs(x - Math.round(x)) < (alone ? WHOLE : stand !== null && !moving ? HERE : 0.004)) x = Math.round(x);
    const from = this.x < 0 ? x : this.x;
    const gone = x - from;
    this.since += dt * 1000;
    const run = film.scrub && !this.o.reduced && n.t === null;
    if (Math.abs(gone) > (run ? LEAP : 1) * fps) this.v = this.since = 0;
    else if (dt > 0) this.v += (gone / dt - this.v) * (1 - Math.exp(-dt / 0.06));
    // Which way: where the page is pulling, else where the film is going.
    const pull = film.P - film.Ps;
    const push = film.started && (Math.abs(pull) > 0.004 || film.playing || moving);
    if (Math.abs(pull) > 0.004) this.dir = Math.sign(pull);
    else if (Math.abs(this.v) > 0.5) this.dir = Math.sign(this.v);
    this.x = x;
    // (Where it is being taken to, and how long the hand has kept it there.)
    const goal = run ? Math.min(frames - 1, Math.max(0, reel.frame(reel.t(film.P)))) : x;
    const far = Math.abs(goal - x) > RUNS * fps;
    const aim = far ? goal - Math.sign(goal - x) * SHY * fps : x;
    this.sure = far && Math.abs(goal - this.goal) < 0.5 * fps ? this.sure + dt : 0;
    if (!this.sure) this.goal = goal;

    if (this.mode !== "film") this.away = n.going;
    if (this.mode === "bare") {
      this.tape!.follow(x / fps, this.v / fps, n.now);
      // (At the end the page's paper comes up behind it.)
      const seen = 1 - this.pale(n.P);
      this.stage.style.background = seen < 1 ? "var(--paper)" : "";
      const v = this.view();
      // (CSS lays this part of the picture on the same part of the window.)
      const at = (c: number, h: number) => `${(h < 0.4999 ? (100 * (c - h)) / (1 - 2 * h) : 50).toFixed(2)}%`;
      this.tape!.place(`${at(v.cx, v.hx)} ${at(v.cy, v.hy)}`, seen.toFixed(3));
      this.at = this.tape!.shown * fps;
      this.kind = "tape";
      this.brake(dt, push && this.tape!.lag > 0.25 ? 0.7 : 0);
      this.frames++;
      return;
    }
    const pic = this.pic!;
    if (!pic.built()) return;

    let a: Slot | null = null;
    let b: Slot | null = null;
    let mix = 0;
    let kind: Kind = "none";
    let at = x;
    let hold = 0;
    let trail = 0;
    /** How many steps of the film's moves lie between the two (none: they are not moved). */
    let steps = 0;
    const lamp = this.mode === "film" && n.t !== null ? this.hall(n) : null;
    const landing = this.since < Infinity;
    let finer = false;
    if (this.mode === "tape") {
      const tape = this.tape!;
      tape.follow(x / fps, this.v / fps, n.now);
      if (tape.fresh && tape.el) {
        tape.fresh = false;
        this.tapeAt = 1 - this.tapeAt;
        pic.frame(this.tapes[this.tapeAt], tape.el, null);
        this.taped = true;
      }
      // (Until there is a picture of it, and wherever it is still on its way to, the small ones.)
      this.posters?.tick(x, this.taped);
      const lag = this.taped ? tape.lag : Infinity;
      const small = !!this.posters?.has(x);
      if (this.taped && (lag < (this.kind === "poster" ? BACK : STRAY) || !small)) {
        kind = "tape";
        a = b = this.tapes[this.tapeAt];
        at = tape.shown * fps;
      } else if (small) kind = "poster";
      hold = push && lag > 0.25 ? 0.7 : 0;
      this.lacks(kind === "poster" && !run, dt);
      // (Just jumped: it mostly takes no longer than this.)
      if (kind === "poster" && this.taped && this.since < LAND) return this.brake(dt, hold);
    } else {
      const shelf = this.shelf!;
      const proj = this.proj;
      const speed = Math.abs(this.v);
      const wide = n.going || !this.door || this.door.full;
      this.survey(aim);
      if (!far || this.sure > SURE) shelf.tick(this.edge, this.dir, n.t === null || n.going ? this.ahead : wide ? 12 : 5);
      // (The small pictures of other places wait while the film itself is short.)
      this.posters?.tick(x, wide && this.stock > 2 * SHORT, far ? goal : x);
      // (Before the film begins there is no hurry at all: the lamp is swinging, or the words are leaving.)
      proj?.want(aim, this.dir, far ? 0 : speed, n.t !== null ? 3 : Math.ceil(this.lead * 1.5));
      if (this.next && !far) this.hand(x);

      const i = Math.min(frames - 1, Math.floor(x + 1e-3));
      const f = Math.max(0, x - i);
      const j = f > 0.004 && i < frames - 1 ? i + 1 : i;
      let i0 = i;
      let j0 = j;
      a = proj?.get(i) ?? null;
      b = proj?.get(j) ?? null;
      const { lead } = this;
      const ready = proj ? proj.ready(this.dir, lead, x) : 0;
      finer = !!lamp && this.kind === "door" && this.door!.finest !== this.fine;
      if (lamp) {
        ({ a, b, mix } = lamp);
        if (pic.moves && a.goes && b.goes && mix > 0.004 && mix < 0.996) steps = lamp.steps;
        kind = "door";
        this.late = 0;
        this.fine = this.door!.finest;
      } else if (a && b && (this.kind !== "poster" || ready >= lead * 0.66 || !push)) {
        kind = "film";
        if (j > i) {
          const truly = pic.moves && a.goes && b.goes && !!this.cam && reel.time(i) >= this.cam.from && !reel.draft(reel.time(i));
          mix = !truly ? share(f, this.v) : speed > TRULY ? Math.round(f) : f;
          if (truly && mix % 1) steps = reel.doc.moves!.per / fps;
        }
        at = i + mix;
        this.late = 0;
        // (It stands, and here is the same picture out of the whole film, where it was the lighter one's.)
        finer = this.kind === "film" && a.w > this.grain && Math.abs(gone) < 0.3;
        this.grain = a.w;
      } else {
        this.late += dt * 1000;
        // Just jumped: the picture we came from stays the moment it takes (no run of half-right ones).
        if (this.since < LAND && this.kind !== "none") return this.brake(dt, 0);
        // It isn't there: the nearest that is, for a moment; then the stand-ins; then whatever there is.
        const near = this.kind === "poster" ? -1 : (proj?.nearest(Math.round(x), Math.ceil(fps * (this.late < 250 ? 0.36 : 0.05))) ?? -1);
        const any = near >= 0 ? near : this.posters?.has(x) ? -1 : (proj?.nearest(Math.round(x), 400) ?? -1);
        if (any >= 0) {
          kind = "still";
          a = b = proj!.get(any);
          at = i0 = j0 = any;
        } else if (this.posters?.has(x)) kind = "poster";
      }
      const come = shelf.has(Math.min(frames - 1, Math.max(0, i + this.dir * 4)));
      if (push && kind !== "door") {
        // (By itself it waits for its footage, but never for the machine: that leaves pictures out, for the sound goes on.)
        hold = alone && come ? 0 : kind === "poster" ? SPARSE : clamp01((lead - ready) / (lead * 0.75));
        if (speed > FAST * fps) hold = 0;
        else hold = Math.max(hold, this.thin(alone));
        // (Held up altogether, and for so long: the line is gone, or next to nothing comes down it. It goes on then with what there is.)
        this.parched = hold > 0.9 ? this.parched + dt : 0;
        if (this.parched > PARCHED) hold = SPARSE;
      }
      this.lacks(!run && !come && (hold > 0.9 || this.parched > 0 || (kind !== "film" && kind !== "door")), dt);
      if (!run) {
        this.keepUp(dt, push && ready < lead / 3 && come);
        this.outgrow(dt);
      }
      if (kind === "film" || kind === "still") proj!.pin(i0, j0);
    }

    // A cut (a jump; the film taking over from its stand-in): what was there dissolves into what comes.
    if (kind !== "none") {
      const jumps = kind !== "tape" && Math.abs(at - this.at) > Math.abs(gone) + (kind === "poster" ? 0.75 * fps : Math.max(1.5, 0.06 * fps));
      const leap = landing || finer || jumps || soft(kind) !== soft(this.kind);
      const long = run && dt > 0 ? EXPOSED * smooth(range(Math.abs(this.v) / fps, RACES[0], RACES[1])) : 0;
      if (long > 0.004 && this.kind !== "none" && pic.keep()) trail = Math.exp(-dt / long);
      else if (leap && this.kind !== "none" && !n.freeze && pic.keep()) {
        this.was = 1;
        this.fade = finer ? FINER : FADE;
      }
      this.since = Infinity;
    }
    if (kind === "poster") {
      const p = this.posters!.pair(x, this.v);
      if (p) {
        a = p.a;
        b = p.b;
        mix = p.mix;
      } else kind = "none";
    }
    this.brake(dt, hold);
    this.was = n.freeze ? 0 : Math.max(0, this.was - dt / this.fade);
    if (kind === "none" || !a || !b) return;
    this.kind = kind;
    this.at = at;

    /* ---- what is live on top of it ---- */
    const l = this.look((this.li = 1 - this.li));
    l.a = a;
    l.b = b;
    l.mix = mix;
    this.go(l, steps, kind === "film" ? Math.floor(at) : -1);
    l.was = Math.max(smooth(this.was), trail);
    l.plain = kind === "tape";
    l.wide = lamp?.hang && !steps ? lamp.wide : 0;
    if (lamp?.hang) l.hang.set(lamp.hang);
    l.fx = reel.focusX(t);
    l.fy = reel.focusY(t);
    this.stands(t);
    l.tall = this.tall;
    l.even = this.evenly(t);
    const rest = !moving && Math.abs(pull) < 0.0015;
    this.sharpen(n, l, x, rest);
    this.reach(n, l, t, moving);
    this.illuminate(n, l, x, rest);
    l.paper = this.pale(n.P);
    // (Where the pictures begin to say how near things are, the dust is out of sight.)
    l.dust = QUIET.dust * reel.dust(t) * (t < 0.5 && reel.deep(0) < 1 ? smooth(Math.abs(t) * 2) : 1);
    l.time = n.time;
    // (By day none, or next to none: only what keeps a soft slope of light from falling into steps.)
    l.grain = 1 - 0.95 * dayAt(n.P);
    l.still = still;
    if (this.motes && l.dust > 0.001 && !(still && this.fresh)) {
      const held = Math.abs(gone) < fps * 0.5;
      const cam = this.cam && t >= this.cam.from ? this.cam.step(held ? reel.time(from) : t, t, this.step) : null;
      const at = pic.view;
      this.motes.step(
        n.freeze ? 0.016 : dt,
        n.time,
        cam,
        { x: at.cx + (this.hx.x * 2 - 1) * at.hx, y: at.cy + (this.hy.x * 2 - 1) * at.hy, vx: (this.hx.v * this.cw) / (this.ch * this.tall), vy: this.hy.v, on: this.hold },
        cam ? 0 : Math.max(-3, Math.min(3, gone / Math.max(dt, 1e-3) / fps))
      );
      this.fresh = still;
    }
    pic.draw(l, this.motes);
    this.frames++;
    if (this.sheds) {
      // (What the start screen had is given back only now: until this picture stood there, that was what one saw.)
      this.sheds = false;
      this.proj?.hold(this.ring);
    }
    this.probe?.(this);
    if (film.started && dt > 0 && !n.freeze) {
      this.watch(dt);
      this.second(dt, l, rest && n.t === null);
    }
  }

  /** How much of its paper lies over it at P. (All of it before the last picture is drawn: the page's own comes up over that.) */
  private pale(P: number) {
    const { paper } = this.reel.doc;
    return (this.paper = smooth(range(P, paper[0], Math.min(paper[1], FILM_LEN - 0.06))));
  }

  /** What moves the two pictures to the moment between them (glsl.ts, MOVE): `i`: the first of the two, in the film (on the start screen, where the camera stands: -1). */
  private go(l: Look, steps: number, i: number) {
    l.moved = steps > 0;
    l.steps = steps;
    if (!l.moved) return;
    const { there, back, reel } = this;
    if (i < 0) {
      l.go.set(STANDS);
      l.go.set(STANDS, 12);
      l.wide2[0] = l.wide2[1] = 1;
      return;
    }
    this.cam!.step(reel.time(i), reel.time(i + 1), there);
    this.cam!.step(reel.time(i + 1), reel.time(i), back);
    l.go.set(there.m);
    l.go.set(back.m, 12);
    l.wide2[0] = there.fx;
    l.wide2[1] = there.tx;
  }

  /** At rest: the sharp still of the picture that stands there, if there is one and it has come. (A phone unpacks it no larger than the film.) */
  private sharpen(n: Now, l: Look, x: number, rest: boolean) {
    const { dt } = n;
    const { rest: doc, fps } = this.reel.doc;
    const large = !!doc && this.mode === "film" && this.pic!.across > WIDE && !spare().save && !spare().thin;
    const size = doc && !this.o.phone && this.pic!.across > WIDER ? doc.size : this.reel.doc.size;
    if (this.stills && (!large || this.stills.size[0] !== size[0])) {
      this.stills.close();
      this.stills = null;
    }
    if (large) this.stills ??= new Stills(this.pic!, doc, this.line, size);
    const { stills, shelf, stream } = this;
    l.fine = null;
    if (!stills) return void (this.clear = l.clear = 0);
    // (Fetched when the film has what it needs for a while, and only down a line with room to spare.)
    const ample = !!shelf && !!stream && n.going && this.line.rate > 2 * EASE * this.pull(stream.stream) && this.stock > 8;
    stills.tick(x, this.dir, ample && Math.abs(this.v) < 2 * fps);
    const i = this.pin >= 0 ? this.pin : stills.at(x, 12);
    const fine = i >= 0 ? stills.get(i) : null;
    if (!fine) return void (this.clear = l.clear = 0);
    const on = rest && this.pin >= 0 && this.kind === "film" && !this.was && this.at === stills.frame(i);
    this.clear = n.freeze ? (on ? 1 : 0) : clamp01(this.clear + (on ? dt / CLEAR : -dt / (film.playing ? GENTLY * UNCLEAR : UNCLEAR)));
    // (It is of one picture only. The further the film has gone from it, the less it may be seen.)
    const gone = (Math.abs(x - stills.frame(i)) * stills.stride(i)) / 2;
    if (!on) this.clear = Math.min(this.clear, clamp01(1 - gone));
    l.fine = fine;
    l.clear = smooth(this.clear);
  }

  /** The lamp in the hand: where the film rests by night it lights the room truly, once what that picture is made of has come (lamp.ts). */
  private illuminate(n: Now, l: Look, x: number, rest: boolean) {
    const { dt } = n;
    const { pic, shelf, stream } = this;
    const { lamps: doc, fps } = this.reel.doc;
    l.lit = null;
    l.truth = 0;
    this.hush += ((n.words ? HUSH : 0) - this.hush) * (n.freeze ? 1 : 1 - Math.exp(-dt / HUSHED));
    l.hush = this.hush;
    // (Its shaders are made once the start screen has all its own, and first used when nothing moves there.)
    const able =
      !!doc && !this.dim && this.mode === "film" && !this.o.phone && this.scale === 1 && this.cost < ABLE && !spare().save && !spare().thin &&
      (n.t === null || !this.door || this.door.full) && pic!.lamplight(doc, l, n.t === null ? rest : this.still);
    if (able) this.lamps ??= new Lamps(pic!, doc, this.line);
    const { lamps } = this;
    if (!lamps) return void (this.truth = 0);
    // (It has turned out too much for this machine, or the canvas is a smaller one now: it goes as it came.)
    if (!able && this.truth === 0) {
      lamps.close();
      this.lamps = null;
      return;
    }
    // (As the stills are: when the film has what it needs for a while; and after them.)
    const ample = !!shelf && !!stream && n.going && this.line.rate > 2 * EASE * this.pull(stream.stream) && this.stock > 8 && Math.abs(this.v) < 2 * fps;
    lamps.tick(x, this.dir, able && ample && !this.stills?.busy, this.truth > 0);
    const i = this.lampAt >= 0 ? this.lampAt : lamps.at(x, 12);
    const lit = i >= 0 ? lamps.get(i) : null;
    if (!lit) return void (this.truth = 0);
    const on = able && rest && this.lampAt >= 0 && this.kind === "film" && !this.was && this.at === lamps.frame(i);
    const dark = this.truth === 0;
    this.truth = n.freeze ? (on ? 1 : 0) : clamp01(this.truth + (on ? dt / KINDLE : -dt / (film.playing ? GENTLY * QUENCH : QUENCH)));
    if (!on) this.truth = Math.min(this.truth, clamp01(1 - Math.abs(x - lamps.frame(i)) / BEYOND));
    const { cx, cy, hx, hy } = pic!.view;
    l.keep = lamps.hold(i, cx + (l.lx * 2 - 1) * hx, cy + (l.ly * 2 - 1) * hy, dark || n.freeze ? null : dt, l.held, l.lens);
    l.lit = lit;
    l.truth = smooth(this.truth);
  }

  /** The start screen: the lamp swings under the reader's hand, until the film is asked for. (None: it isn't there, or not yet.) */
  private hall(n: Now): ReturnType<Door["pair"]> {
    const { proj, lead } = this;
    const { door: doc } = this.reel.doc;
    if (!proj || this.away) return null;
    const name = this.stream!.stream.name;
    const stream = !this.door && !n.going && !n.freeze && !this.o.reduced && doc?.streams.find((s) => s.name === name);
    if (stream) {
      try {
        this.door = new Door(this.pic!, proj, this.line, doc!, stream, this.every);
      } catch {
        /* it hangs still */
      }
    }
    const { door } = this;
    if (door) {
      door.tick();
      if (door.ready && !this.busy) door.sway.step(n.dt, this.sweep(n), this.side(n));
      if (n.going) door.leave();
    }
    // The lamp is straight, and enough of the way in lies ready: off it goes.
    if (n.going && (!door?.ready || door.sway.settled) && proj.ready(1, lead) >= lead * 0.66) {
      door?.close();
      this.door = null;
      this.away = this.sheds = true;
    }
    return this.door?.pair() ?? null;
  }
  /** How far the hand has swept since the last frame, in windows. */
  private sweep({ hand }: Now): number {
    const at = hand.has || hand.touch ? hand.cx / this.cw : null;
    const by = at !== null && this.swept !== null ? at - this.swept : 0;
    this.swept = at;
    return by;
  }
  /** Which side of the lamp it is on (-1..1). */
  private side({ hand }: Now): number | null {
    if (!hand.has && !hand.touch) return null;
    const { track, count, focus } = this.reel.doc.door!;
    const v = this.view();
    const lamp = ((track?.[count >> 1][0] ?? focus[0]) - v.cx) / v.hx / 2 + 0.5;
    return Math.max(-1, Math.min(1, (hand.cx / this.cw - lamp) * 2));
  }

  /** The reader's hand: the lamp follows it with a little weight, and the room gives way under it. */
  private reach(n: Now, l: Look, t: number, moving: boolean) {
    const { hand, dt } = n;
    const on = hand.has || hand.touch;
    const x = clamp01(hand.cx / this.cw);
    const y = clamp01(hand.cy / (this.ch * this.tall));
    if (this.hold < 0.02) {
      // (It comes in where the hand is, not from where it was last.)
      this.hx.x = x;
      this.hy.x = y;
      this.hx.v = this.hy.v = 0;
    }
    this.hold += ((on ? 1 : 0) - this.hold) * (1 - Math.exp(-dt / (on ? 0.28 : 0.5)));
    if (n.freeze) {
      this.hold = on ? 1 : 0;
      this.hx.x = x;
      this.hy.x = y;
    } else if (on) {
      spring(this.hx, x, 11, dt);
      spring(this.hy, y, 11, dt);
    }
    l.lx = this.hx.x;
    l.ly = this.hy.x;
    const deep = this.reel.deep(t);
    l.lamp = QUIET.lamp * this.reel.lamp(t) * smooth(this.hold) * deep;
    if (this.o.reduced) {
      l.px = l.py = 0;
      return;
    }
    const give = this.reel.give(t) * deep;
    const tx = hand.has ? (x * 2 - 1) * give : 0;
    const ty = hand.has ? (y * 2 - 1) * give : 0;
    if (n.freeze) {
      this.px.x = tx;
      this.py.x = ty;
    } else {
      spring(this.px, tx, 3.6, dt);
      spring(this.py, ty, 3.6, dt);
    }
    // (At rest the picture leans by itself as well, the less the more the hand has it.)
    const [sx, sy] = n.freeze ? [0, 0] : this.lean.step(dt, moving || n.t !== null);
    l.px = this.px.x + sx * give * (1 - Math.min(1, Math.abs(this.px.x)));
    l.py = this.py.x + sy * give * (1 - Math.min(1, Math.abs(this.py.x)));
  }

  private brake(dt: number, to: number) {
    film.wait += (to - film.wait) * (1 - Math.exp(-dt / (to > film.wait ? 0.05 : 0.2)));
    if (film.wait < 0.002) film.wait = 0;
  }

  private look(i: number): Look {
    const s = this.pic!.stand[0];
    return (this.looks[i] ??= { a: s, b: s, mix: 0, moved: false, go: new Float32Array([...STANDS, ...STANDS]), wide2: [1, 1], steps: 1, was: 0, fx: 0.5, fy: 0.5, even: 1, tall: 1, px: 0, py: 0, lx: 0.5, ly: 0.5, lamp: 0, dust: 0, paper: 0, time: 0, grain: 1, still: false, plain: false, hang: new Float32Array(18), wide: 0, fine: null, clear: 0, lit: null, truth: 0, held: new Float32Array(4), lens: new Float32Array(3), keep: 0, hush: 0 });
  }

  /** The part of the picture under the hand. */
  under(hand: Hand): PartId | null {
    if (!hand.has || this.x < 0) return null;
    const v = this.view();
    return this.reel.spot(this.t, v.cx + ((hand.cx / this.cw) * 2 - 1) * v.hx, v.cy + ((hand.cy / (this.ch * this.tall)) * 2 - 1) * v.hy);
  }
  private view(): View {
    if (this.pic) return this.pic.view;
    // (The bare video: the same window, with nothing to spare for the pointer.)
    const { reel, t } = this;
    const [W, H] = reel.doc.size;
    return windowOn(this.bare, W / H, this.cw / this.ch, 1, reel.focusX(t), reel.focusY(t), this.evenly(t), 0, true);
  }
  private bare: View = { cx: 0.5, cy: 0.5, hx: 0.5, hy: 0.5 };
  /** How far the window keeps to the picture's middle: not behind the door, for the still that stands in for it knows only the one way. The way in goes over to it. */
  private evenly(t: number) {
    const { before } = this.reel;
    return before ? smooth(range(t, -before, 0)) : 1;
  }

  /* ---- when things go wrong ------------------------------------------------------------ */

  private survey(x: number) {
    const { frames, fps } = this.reel.doc;
    const s = this.dir < 0 ? -1 : 1;
    const from = s < 0 ? Math.ceil(x) : Math.floor(x);
    this.edge = from + s * (this.proj?.ready(s, RING["-1"], x) ?? 0);
    this.end = Math.round(this.edge + s * this.shelf!.ahead(this.edge, s) * fps);
    this.stock = (s < 0 ? this.end < 1 : this.end > frames - 2) ? Infinity : Math.abs(this.end - from) / fps;
  }
  /** Seconds it has all but stood for want of footage. */
  private parched = 0;
  /** It has been without its footage for more than a moment (the line is gone, or as good as): the page says so. */
  waits = false;
  private lack = 0;
  private lacks(yes: boolean, dt: number) {
    this.lack = Math.max(0, Math.min(2, this.lack + (yes ? dt : -3 * dt)));
    this.waits = this.lack > (this.waits ? 0.3 : 1.2);
  }
  /**
   * How far the clock gives way to the line (0..1): the film runs no faster than what is in hand, and what comes
   * in meanwhile, will last. So a thin line makes it a slower film, not one that runs into a wall. (`alone`: it
   * goes by itself, a second in a second; else as fast as the reader may take it.)
   */
  private thin(alone: boolean): number {
    const { line, next, dir } = this;
    let { stock, end } = this;
    if (!line.sure || stock === Infinity) return 0;
    let brings = 0;
    if (next?.alone) {
      // (The one that takes over goes on from where this one ends.)
      const more = next.shelf.ahead(end, dir);
      stock += more;
      end += (dir < 0 ? -more : more) * this.reel.doc.fps;
      if (more) brings = line.least / next.shelf.pull(end, dir);
    } else brings = line.least / this.shelf!.pull(end, dir);
    const { P } = film;
    const most = alone ? 1 : Math.max(1, this.reel.pace(P) * capAt(P));
    return clamp01(1 - (brings + Math.max(0, stock - KEEP) / GLIDE) / most);
  }

  /**
   * The decoder is behind although the film is here (`slow`), or the line can't bring this film as fast as it
   * plays, and little of it is in hand: after a while of that another stream takes over: one the card decodes,
   * if this one is left to the processor; else a lighter one.
   */
  private keepUp(dt: number, slow: boolean) {
    const { stream, line } = this;
    if (this.next || !stream || this.o.set) return;
    const dry = line.sure && line.least < EASE * this.pull(stream.stream) && this.stock < SHORT + (HASTE * Math.abs(this.v)) / this.reel.doc.fps;
    this.short = Math.max(0, this.short + (slow ? dt : -dt * 0.15));
    this.dry = Math.max(0, this.dry + (dry ? dt : -dt * 0.5));
    const lame = this.short > (stream.hard ? LAME : 2.5);
    const arid = this.dry > DRY;
    if (!lame && !arid) return;
    let i = lame && !stream.hard && !this.o.codec ? this.choices.findIndex((c) => c.hard && c.rank <= stream.rank) : -1;
    if (i < 0) i = this.lighter();
    this.short = this.dry = 0;
    if (i < 0) return;
    if (lame) this.cap = Math.min(this.cap, this.choices[i].rank) as Rank;
    this.ask(i, arid);
  }
  /** The window has grown past what this size can fill (and has kept its own a while), or the line has got better: a larger one, if it can be brought. */
  private outgrow(dt: number) {
    if (this.next || !this.line.sure || this.rank! >= Math.min(this.suits(), this.cap)) this.grown = Math.min(0, this.grown + dt);
    else if ((this.grown += dt) > 1) {
      this.grown = -15;
      const i = this.larger();
      if (i >= 0) this.ask(i, false);
    }
  }
  private ask(i: number, alone: boolean) {
    const choice = this.choices.splice(i, 1)[0];
    this.next = { choice, shelf: this.shelve(choice.stream), alone };
    // (All of a thin line for the one that is to come.)
    if (alone) this.shelf!.halt();
  }
  /** ...once enough of it is here. */
  private hand(x: number) {
    const { choice, shelf, alone } = this.next!;
    const { fps } = this.reel.doc;
    const s = this.dir < 0 ? -fps : fps;
    // On a thin line this film plays out what is in hand of it, and the other goes on from there; else that one comes in
    // where the film is, as soon as there is enough of it on both sides.
    const [from, to] = alone ? [this.edge, this.edge + 0.4 * s] : [x - s, x + 1.5 * s];
    shelf.tick(alone ? this.end : x, this.dir, 12);
    const low = Math.max(0, Math.round(Math.min(from, to)));
    if (!shelf.spans(low - (low % choice.stream.gop), Math.round(Math.max(from, to)))) {
      // (The line has got thin again meanwhile: no more of that.)
      if (alone || !this.line.sure || this.line.least > EASE * this.pull(choice.stream) || this.stock > SHORT) return;
      shelf.close();
      this.choices.push(choice);
      this.next = null;
      this.grown = -STAYS;
      return;
    }
    this.shelf!.close();
    this.shelf = shelf;
    this.choices.push(this.stream!);
    this.stream = choice;
    this.next = null;
    this.short = this.dry = 0;
    if (choice.rank < this.rank!) this.grown = -STAYS;
    this.sized(choice);
    this.proj!.change(shelf);
  }

  /** The decoder won't: another stream, or the tape. */
  private broken() {
    if (this.closed || this.down) return;
    // (What breaks while nobody sees the page is no reason to make do with less for the rest of the film: run.ts, `fail`.)
    if (unseen()) return this.fall(new Error("the decoder was lost"));
    this.trial = this.silent = 0;
    this.tried = false;
    const next = this.choices.shift();
    if (!next) return void this.openTape(false);
    this.shelf?.close();
    this.stream = next;
    this.shelf = this.shelve(next.stream);
    this.sized(next);
    this.proj?.change(this.shelf);
  }

  /** No decoder of our own, or no card: the film as a plain video. */
  private openTape(bare: boolean): void {
    const { doc } = this.reel;
    if (!doc.tape?.pieces?.length) return this.fall(new Error("nothing here can play the film"));
    this.mode = bare ? "bare" : "tape";
    // (It is waited for from now on. What is on the screen stays there until it has a picture.)
    this.taped = false;
    this.waited = this.silent = 0;
    this.door?.close();
    this.door = null;
    this.shelf?.close();
    this.proj?.close();
    this.shelf = null;
    this.proj = null;
    this.tape?.close();
    const tape = (this.tape = new Tape(doc, this.line, bare ? this.stage : null, (e) => this.fall(e)));
    film.progress = Math.max(film.progress, 0.3);
    if (bare) {
      this.canvas.style.display = "none";
      // (It covers the window, and so does the still behind the door from here on: story.css. Nothing squeezes it, and it says itself when it waits.)
      document.documentElement.setAttribute("data-st-tape", "bare");
      this.stage.style.transform = "";
      this.tall = 1;
      this.lack = 0;
      this.waits = false;
    } else if (this.pic && !this.tapes.length) this.tapes = [this.pic.room(...doc.tape.size), this.pic.room(...doc.tape.size)];
    void tape.ready().then(() => {
      if (this.closed || this.ready) return;
      this.ready = true;
      this.onReady();
    });
  }

  /** Nothing plays: the page carries on in words. */
  private fall(e: Error) {
    if (this.closed) return;
    this.onFail(e);
    if (this.ready) this.failed();
  }
  /** Set by the owner: the film broke after it had begun. */
  failed: () => void = () => {};

  private lost = (e: Event) => {
    e.preventDefault();
    if (this.mode === "bare") return;
    this.down = true;
    this.without = 0;
    this.drop(true);
  };
  /** All that lies on the card. (`lost`: the card is gone already.) */
  private drop(lost: boolean) {
    this.door?.close();
    this.door = null;
    this.stills?.close();
    this.stills = null;
    this.lamps?.close();
    this.lamps = null;
    this.truth = 0;
    this.proj?.close();
    this.proj = null;
    this.posters?.close();
    this.pic?.close(lost);
    this.pic = null;
    this.tapes = [];
    this.looks = [];
    this.kind = "none";
    this.was = 0;
  }
  /** A card that took the canvas and then won't have what is to be drawn on it (a driver can be like that): the plain video needs neither. */
  private refused(e: Error) {
    if (this.closed) return;
    if (this.mode === "bare" || !this.pic || unseen()) return this.fall(e);
    console.warn("This card won't draw the film: a plain video instead.", e);
    this.drop(false);
    this.openTape(true);
  }
  /** It isn't given back, and somebody has been waiting for so long (seconds): the plain video, without a card. */
  private bereft(dt: number) {
    this.without += dt;
    if (this.without < 5) return;
    this.down = false;
    this.openTape(true);
  }
  private without = 0;
  /** The card is back: everything on it again, from what is already here. */
  private found = () => {
    if (this.closed || this.mode === "bare") return;
    this.down = false;
    this.build()
      .then(() => {
        const pic = this.pic;
        if (!pic) return;
        pic.grow(Infinity);
        pic.built(true);
        this.size(this.cw, this.ch, this.dpr);
        if (this.mode === "tape") {
          this.tapes = [pic.room(...this.reel.doc.tape!.size), pic.room(...this.reel.doc.tape!.size)];
          this.taped = false;
          // (It stands, perhaps: then no new picture of it comes by itself.)
          this.tape!.fresh = true;
        } else if (this.shelf && this.ready) {
          this.proj = new Projector(pic, this.shelf, QUEUE);
          this.proj.onFail = () => this.broken();
        }
      })
      .catch((e) => this.refused(e));
  };

  /**
   * The page is left, but the browser keeps it for a while in case somebody comes back to it: without all it has on the
   * card (a quarter of a gigabyte, just when the next page wants it), and with everything again once they do.
   */
  park(on: boolean) {
    if (on) {
      const gl = this.pic && this.canvas.getContext("webgl2");
      this.parked = gl?.getExtension("WEBGL_lose_context") ?? null;
      this.parked?.loseContext();
      return;
    }
    const card = this.parked;
    this.parked = null;
    // (Only after it has been told of the loss is it given back; that news may have to wait for the page to wake up.)
    let asked = -1;
    const back = (n: number) => {
      if (!card || this.closed || n > 100 || (asked >= 0 && !this.down)) return;
      if (this.down && (asked < 0 || n - asked > 20)) {
        asked = n;
        card.restoreContext();
      }
      setTimeout(() => back(n + 1), 50);
    };
    back(0);
  }
  private parked: WEBGL_lose_context | null = null;

  /**
   * The tab is hidden, or back. While it was, nobody waited for anything, and whatever came to nothing then (or shortly
   * before) has as many chances again as at the very start.
   */
  pause(on: boolean) {
    this.shelf?.pause(on || !!this.next?.alone);
    if (on) return this.tape?.stop();
    this.waited = this.silent = this.trial = this.without = 0;
    if (this.door?.lame && !this.away) {
      this.door.close();
      this.door = null;
    }
    for (const part of [this.shelf, this.next?.shelf, this.door, this.proj, this.posters, this.tape]) part?.anew();
  }

  /* ---- for the record -------------------------------------------------------------------- */

  state() {
    const { shelf, proj, pic } = this;
    return {
      t: this.reel.time(this.x),
      wanted: this.x,
      shown: this.at,
      kind: this.kind,
      /** This stretch is still a preview: its real pictures are being drawn. */
      draft: this.reel.draft(this.reel.time(this.x)),
      /** Two pictures, moved to the moment between them (and may this film's be moved here at all?). */
      moved: this.looks[this.li]?.moved ?? false,
      moves: pic?.moves ?? false,
      wait: film.wait,
      drift: this.creep.x,
      fading: this.was,
      codec: this.mode === "film" ? (this.stream?.stream.name ?? null) : this.mode,
      hard: this.stream?.hard ?? false,
      buffered: shelf ? Math.min(999, this.stock) : 0,
      ready: proj ? proj.ready(this.dir, 60) : 0,
      decoded: proj?.decoded ?? 0,
      pending: proj?.pending ?? 0,
      fps: proj?.rate ?? 0,
      out: proj?.out ?? 0,
      skipped: proj?.skipped ?? 0,
      errors: proj?.errors ?? 0,
      why: proj?.why ?? "",
      fetched: shelf?.fetched ?? 0,
      rate: this.line.rate,
      memory: { film: shelf?.memory ?? 0, textures: pic?.memory ?? 0 },
      canvas: [this.canvas.width, this.canvas.height],
      /** What is seen of the picture (0..1: left, right, top, bottom), and how tall it stands in its place. */
      seen: (({ cx, cy, hx, hy }) => [cx - hx, cx + hx, cy - hy, cy + hy])(this.view()),
      tall: this.tall,
      cost: this.cost,
      door: this.door ? { angle: this.door.sway.a, speed: this.door.sway.v, level: this.door.finest, full: this.door.full } : null,
      away: this.away,
      lean: [this.lean.at[0], this.lean.at[1]],
      still: this.stills ? { at: this.pin, px: this.pin >= 0 ? this.stills.stride(this.pin) : 0, clear: this.clear, here: this.stills.here, memory: this.stills.memory, fetched: this.stills.fetched } : null,
      lamp: this.lamps ? { at: this.lampAt, truth: this.truth, here: this.lamps.here, ready: this.lamps.ready, fetched: this.lamps.fetched } : null,
    };
  }
  /** Pixels of what is on the screen (for the checks). */
  read(x: number, y: number, w: number, h: number) {
    return this.pic?.read(x, y, w, h) ?? null;
  }
  /** Where a point of the picture is on the canvas, in its pixels. */
  place(u: number, v: number): [number, number] {
    const w = this.view();
    return [((u - w.cx) / w.hx / 2 + 0.5) * this.canvas.width, ((v - w.cy) / w.hy / 2 + 0.5) * this.canvas.height];
  }
  get context() {
    return this.pic?.gl ?? null;
  }

  close() {
    this.closed = true;
    this.abort.abort();
    this.canvas.removeEventListener("webglcontextlost", this.lost);
    this.canvas.removeEventListener("webglcontextrestored", this.found);
    this.next?.shelf.close();
    this.shelf?.close();
    this.door?.close();
    this.stills?.close();
    this.lamps?.close();
    this.proj?.close();
    this.posters?.close();
    this.tape?.close();
    this.pic?.close();
    this.pic = null;
    this.shelf = null;
    this.proj = null;
    this.motes = null;
    film.wait = 0;
  }
}

type Coded = "av1" | "hevc" | "h264";
const coded = (s: Stream) => s.name.split("-")[0] as Coded;
/** What each is worth where the card decodes it; by the processor; by a phone's. */
const WORTH: Record<Coded, [number, number, number]> = { av1: [3, 0.5, 0], hevc: [2.5, 0.4, 0.1], h264: [2, 1, 1] };

/** The film itself and a held frame of it are the same thing to a dissolve. */
const soft = (k: Kind) => (k === "still" ? "film" : k);
