import { Unseen, unseen } from "../seen";
import type { Line } from "./line";
import type { FilmDoc } from "./reel";

/**
 * THE TAPE: for browsers that can only play a video. The same film as plain
 * MP4s of some sixteen seconds each. A piece is fetched whole before it is
 * shown: then every place in it is there at once, wherever it was kept. It
 * follows the film's clock: played at whatever speed the clock runs while it
 * runs forward, and placed picture by picture when it runs back, jumps or
 * stands still. The next piece stands ready behind the one that is shown.
 */
type Piece = {
  file: string;
  /** The seconds of film in it. */
  from: number;
  till: number;
  /** Where it lies, once it is here; and its video, while it is needed. */
  url: string;
  el: HTMLVideoElement | null;
  /** There is a picture in it, of this film time. */
  up: boolean;
  at: number;
  seeking: boolean;
  asked: number;
  /** How often it couldn't be played. */
  bad: number;
};

/** What doesn't come is asked for again, after so long at the most (milliseconds)... */
const AGAIN = 3000;
/** ...and only when the piece that is wanted has been missing for so long, without a byte, is the tape given up (seconds). */
const GONE = 20;
/** The next piece is opened so many seconds before it is needed. */
const SOON = 3;
/** A piece comes on show once its picture is so near to the one wanted (seconds). */
const NEAR = 0.3;

export class Tape {
  private pieces: Piece[];
  /** The one on show. */
  private on = 0;
  private dir = 1;
  private want = 0;
  private fps: number;
  /** The system won't let it play (a phone saving its battery): it is only ever sought through. */
  private barred = false;
  private loading: { k: number; stop: AbortController } | null = null;
  /** How often in a row it didn't come (and it is to be asked for again after this rest); how long the one that is wanted has been missing, and when that was last counted. */
  private failed = 0;
  private rest = 0;
  private missing = 0;
  private last = 0;
  private closed = false;
  private wake: (() => void)[] = [];
  /** A new picture since it was last asked. */
  fresh = false;

  /** `stage`: where it is shown just as it is (without one its pictures are only taken from it). `lost`: it can't be played. */
  constructor(
    doc: FilmDoc,
    private line: Line,
    private stage: HTMLElement | null,
    private lost: (e: Error) => void
  ) {
    const fps = (this.fps = doc.fps);
    const all = doc.tape!.pieces;
    this.pieces = all.map(([file, , first], i) => ({
      file,
      from: first / fps,
      till: (all[i + 1]?.[2] ?? doc.frames) / fps,
      url: "",
      el: null,
      up: false,
      at: first / fps,
      seeking: false,
      asked: 0,
      bad: 0,
    }));
    this.fetch();
  }

  /** The video on show, if there is a picture in it. */
  get el(): HTMLVideoElement | null {
    const p = this.pieces[this.on];
    return p.up && p.el!.readyState >= 2 ? p.el : null;
  }
  /** The film time of the picture it shows... */
  get shown() {
    return this.pieces[this.on].at;
  }
  /** ...and how far that is from the one wanted (seconds): the clock waits for it. */
  get lag() {
    return Math.abs(this.want - this.shown);
  }

  /** The file with the picture that is wanted has come. */
  get here() {
    return !!this.pieces[this.piece(this.want)].url;
  }

  /** The first picture that was wanted is there. */
  ready(): Promise<void> {
    return new Promise((ok) => (this.el ? ok() : this.wake.push(ok)));
  }

  private piece(t: number) {
    const k = this.pieces.findIndex((p) => t < p.till - 0.5 / this.fps);
    return k < 0 ? this.pieces.length - 1 : k;
  }

  /** One after another: the piece that is wanted, then those the film is going to, then the others. */
  private fetch() {
    if (this.closed) return;
    const k = this.piece(this.want);
    const order = [k];
    for (let i = 1; i < this.pieces.length; i++) order.push(k + this.dir * i);
    for (let i = 1; i < this.pieces.length; i++) order.push(k - this.dir * i);
    const next = order.find((i) => this.pieces[i] && !this.pieces[i].url);
    if (next === undefined) return;
    if (this.loading) {
      // (Only the one that is wanted right now may push another aside.)
      if (this.loading.k === next || next !== k) return;
      this.loading.stop.abort();
    }
    const mine = (this.loading = { k: next, stop: new AbortController() });
    const over = () => {
      this.rest = 0;
      if (this.loading !== mine) return;
      this.loading = null;
      this.fetch();
    };
    this.line.whole(this.pieces[next].file, mine.stop.signal, "video/mp4").then(
      (file) => {
        if (this.closed) return;
        this.failed = 0;
        this.pieces[next].url = URL.createObjectURL(file);
        over();
      },
      (e) => {
        if (this.closed || mine.stop.signal.aborted) return;
        // (Nobody sees it: `anew` goes on with it.)
        if (e instanceof Unseen) return unseen() ? void (this.loading = null) : over();
        this.rest = window.setTimeout(over, Math.min(AGAIN, 700 * ++this.failed));
      }
    );
  }
  /** The page is seen again: what didn't come, or couldn't be played, before that gets as many chances as if it never had been tried. */
  anew() {
    this.failed = this.missing = 0;
    for (const p of this.pieces) p.bad = 0;
    if (this.rest) this.loading = null;
    clearTimeout(this.rest);
    this.rest = 0;
    if (!this.loading) this.fetch();
  }

  private open(p: Piece) {
    const v = (p.el = document.createElement("video"));
    v.muted = true;
    v.playsInline = true;
    v.preload = "auto";
    v.disablePictureInPicture = true;
    v.setAttribute("aria-hidden", "true");
    v.tabIndex = -1;
    const came = (at: number) => {
      if (p.el !== v) return;
      p.up = true;
      p.at = p.from + at;
      if (this.pieces[this.on] === p) this.fresh = true;
    };
    v.addEventListener("loadeddata", () => came(v.currentTime));
    v.addEventListener("seeked", () => {
      p.seeking = false;
      came(v.currentTime);
    });
    v.addEventListener("error", () => {
      if (this.closed || p.el !== v) return;
      if (++p.bad > 3) return this.lost(new Error("the video can't be played"));
      // (A card that was reset under it: it is opened again. Not one picture in it: the file itself is asked for again.)
      const none = !p.up;
      this.shut(p);
      if (!none) return;
      this.line.spoilt(p.file);
      URL.revokeObjectURL(p.url);
      p.url = "";
      this.fetch();
    });
    const each = (_: number, m?: { mediaTime: number }) => {
      came(m?.mediaTime ?? v.currentTime);
      v.requestVideoFrameCallback?.(each);
    };
    v.requestVideoFrameCallback?.(each);
    if (this.stage) {
      v.style.visibility = "hidden";
      this.stage.appendChild(v);
    }
    v.src = p.url;
    v.load();
    // (An iPhone loads not one picture of it before it is told to play: WebKit, bug 197608. As soon as there is one, `drive`
    // says whether it goes on.)
    this.play(v);
  }
  private play(v: HTMLVideoElement) {
    void v.play().catch((e: DOMException) => (this.barred ||= e.name === "NotAllowedError"));
  }
  private shut(p: Piece) {
    const v = p.el;
    p.el = null;
    p.up = p.seeking = false;
    if (!v) return;
    v.pause();
    v.removeAttribute("src");
    v.load();
    v.remove();
  }

  /** One piece, taken to a moment of the film (or run from there, `speed` seconds of film a second). */
  private drive(p: Piece, t: number, speed: number, now: number) {
    const v = p.el!;
    if (!p.up) return;
    const off = t - p.from - v.currentTime;
    if (!this.barred && speed > 0.12 && off > -0.12 && off < 0.6) {
      const rate = Math.min(4, Math.max(0.1, speed + off * 3));
      if (Math.abs(v.playbackRate - rate) > 0.04) v.playbackRate = rate;
      if (v.paused && !v.ended) this.play(v);
    } else {
      if (!v.paused) v.pause();
      if (Math.abs(off) > 0.6 / this.fps && (!p.seeking || now - p.asked > 600)) {
        p.seeking = true;
        p.asked = now;
        // (Half a frame in, so rounding never lands on the one before.)
        v.currentTime = Math.max(0, Math.min(p.till - p.from - 0.5 / this.fps, t - p.from + 0.5 / this.fps));
      }
    }
    if (!v.requestVideoFrameCallback && !p.seeking && !v.paused) {
      p.at = p.from + v.currentTime;
      if (this.pieces[this.on] === p) this.fresh = true;
    }
  }

  /** Once a frame: the film time wanted, and how fast it runs (seconds of film a second). */
  follow(t: number, speed: number, now: number) {
    this.want = t;
    if (Math.abs(speed) > 0.12) this.dir = Math.sign(speed);
    const k = this.piece(t);
    if (!this.pieces[k].url && this.loading?.k !== k) this.fetch();
    // (Of the page's own time: while it was hidden nobody waited.)
    this.missing = this.pieces[k].url ? 0 : Math.min(this.missing + Math.min(0.1, (now - this.last) / 1000), this.line.silence);
    this.last = now;
    if (this.missing > GONE) return this.lost(new Error("the video doesn't come any more"));
    const soon = k + this.dir;
    const near = (this.dir > 0 ? this.pieces[k].till - t : t - this.pieces[k].from) < SOON;
    this.pieces.forEach((p, i) => {
      const wanted = i === k || i === this.on || (near && i === soon);
      if (wanted && p.url && !p.el) this.open(p);
      else if (!wanted && p.el) this.shut(p);
    });
    const p = this.pieces[k];
    if (p.el) this.drive(p, t, speed, now);
    // (The next one waits at its near end.)
    if (near && this.pieces[soon]?.el) this.drive(this.pieces[soon], this.dir > 0 ? this.pieces[soon].from : this.pieces[soon].till - 1 / this.fps, 0, now);
    if (p.up && !p.seeking && Math.abs(p.at - t) < NEAR && (k !== this.on || this.wake.length)) {
      const was = this.pieces[this.on].el;
      if (k !== this.on && was) {
        was.pause();
        was.style.visibility = "hidden";
      }
      this.on = k;
      this.fresh = true;
      for (const ok of this.wake.splice(0)) ok();
    } else if (k !== this.on) this.pieces[this.on].el?.pause();
    const v = this.pieces[this.on].el;
    if (this.stage && v && this.pieces[this.on].up) v.style.visibility = "visible";
  }

  /** Where its picture is held in the window (as CSS's object-position says it), and how much of it is seen (0..1). */
  place(at: string, seen: string) {
    const v = this.pieces[this.on].el;
    if (!v) return;
    if (v.style.objectPosition !== at) v.style.objectPosition = at;
    if (v.style.opacity !== seen) v.style.opacity = seen;
  }

  stop() {
    for (const p of this.pieces) p.el?.pause();
  }
  close() {
    this.closed = true;
    clearTimeout(this.rest);
    this.loading?.stop.abort();
    for (const p of this.pieces) {
      this.shut(p);
      if (p.url) URL.revokeObjectURL(p.url);
      p.url = "";
    }
  }
}
