import { unseen } from "../seen";
import type { Picture, Slot } from "./picture";
import type { Layout } from "./reel";
import type { Shelf } from "./shelf";

/**
 * A decoder's picture into its textures, whichever way it came: at once, if
 * the card takes it as it is; its three planes one by one, if the processor
 * decoded it. It is handed back to the decoder either way.
 */
export class Intake {
  private bufs: Uint8Array<ArrayBuffer>[] = [];
  private closed = false;

  constructor(private pic: Picture) {}

  /** `done("in")`: it is there. `"lost"`: it went astray. `"no"`: this browser won't hand its pictures to the card at all. */
  take(slot: Slot, frame: VideoFrame, film: Layout, done: (how: "in" | "lost" | "no") => void) {
    // Decoded by the processor its planes lie in memory, of eight bits or of ten: they go to the card as they are. What the card has decoded it takes over by itself.
    const bytes = frame.format === "I420" ? 1 : (frame.format as string | null) === "I420P10" ? 2 : 0;
    if (!bytes) {
      const go = () => {
        let how: "in" | "no" = "in";
        try {
          this.pic.frame(slot, frame, film);
        } catch {
          how = "no";
        }
        frame.close();
        done(how);
      };
      let wait: Promise<void> | null = null;
      try {
        wait = this.pic.unsure(frame, film);
      } catch {
        /* then the next line says that it won't */
      }
      if (!wait) return go();
      void wait.then(() => {
        if (!this.closed) return go();
        frame.close();
        done("lost");
      });
      return;
    }
    const size = frame.allocationSize();
    const seen = frame.visibleRect;
    const w = seen?.width ?? frame.codedWidth;
    const h = seen?.height ?? frame.codedHeight;
    const full = !!frame.colorSpace?.fullRange;
    let buf = this.bufs.pop();
    if (!buf || buf.length < size) buf = new Uint8Array(size);
    const data = buf;
    frame
      .copyTo(data)
      .then(
        (at) => {
          if (this.closed) return "lost" as const;
          this.pic.planes(slot, data, at, w, h, bytes, full, film);
          return "in" as const;
        },
        () => "lost" as const
      )
      .then((how) => {
        frame.close();
        if (this.bufs.length < 6 / bytes && !this.closed) this.bufs.push(data);
        done(how);
      });
  }
  close() {
    this.closed = true;
    this.bufs.length = 0;
  }
}

/**
 * THE PROJECTOR: decides which pictures are decoded, and keeps the decoded
 * ones that matter most round the playhead, in textures (a decoder's own
 * pictures must be handed back at once: it only has a few).
 *
 * Every picture has a cost: how far it is from the playhead, what lies behind
 * counting for more the faster the film runs. The textures hold the cheapest;
 * the decoder is always sent after the cheapest that is missing: on from where
 * it stands if that gets there, else from the key frame before it. Going back
 * it therefore takes each group whole, from its key frame, while the group
 * after it is still being shown.
 */

/** Microseconds a frame: only the number a picture is known by. */
const STEP = 1000;
/** How many times quicker than the film plays it works while nothing presses (flat out, the card would be late with the screen). */
const CALM = 1.5;
/** One that fails is opened again so many times, after a longer and longer pause (milliseconds): a machine that has just woken up takes a moment to find its card. */
const PAUSES = [0, 250, 500, 1000, 2000];
/** One that has all it can take, and gives nothing back for so long (milliseconds), has failed without a word. */
const MUTE = 3000;

export class Projector {
  private dec: VideoDecoder | null = null;
  private held = new Map<number, Slot>();
  private free: Slot[];
  /** Textures it has the use of (the start screen borrows some). */
  private all: number;
  /** Handed to the decoder and not back yet, in order. */
  private inside: number[] = [];
  /** ...and those on their way into a texture. */
  private landing = new Set<number>();
  /** The next picture a decoder that simply goes on would take (-1: it needs a key frame). */
  private run = -1;
  private intake: Intake;
  private epoch = 0;
  private closed = false;
  /** Failures since it last ran well for a while; and when it may be opened again. */
  private strikes = 0;
  private well = 0;
  private again = 0;
  /** It was told to hand over all it has. How long nothing has come although it should. */
  private flushing = false;
  private mute = 0;

  private x = 0;
  private dir = 0;
  /** What a picture behind the playhead costs, against one ahead. */
  private back = 1.3;
  /** Too fast for every picture: only the key frames ahead (their numbers of frames from the playhead). */
  private leap = 0;
  private fps: number;
  /** Shown right now: never thrown out. */
  private pins: [number, number] = [-1, -1];
  /** Pictures that finer ones have taken the place of, since the last frame and before it (what was on the screen may still be needed, to fade from). */
  private old: Slot[] = [];
  private older: Slot[] = [];
  /** Enough lies ready: no hurry, only as many pictures as there are in the purse. */
  private easy = false;
  private purse = 0;
  private asked = 0;

  /* for the record */
  out = 0;
  skipped = 0;
  errors = 0;
  /** (For the checks: what the last of them said.) */
  why = "";
  /** Its pace: pictures that came straight after another, and the time they took. */
  private busy = 0;
  private quick = 0;
  private busyFrom = 0;
  private lastOut = 0;
  private stuck = 0;

  onFail: () => void = () => {};
  onPicture: () => void = () => {};

  constructor(
    private pic: Picture,
    private shelf: Shelf,
    /** Pictures handed over at a time. */
    private queue: number
  ) {
    this.free = pic.slots.slice();
    this.all = this.free.length;
    this.intake = new Intake(pic);
    this.fps = pic.doc.fps;
    this.reopen();
  }

  private open() {
    const [codedWidth, codedHeight] = this.shelf.stream.coded;
    const epoch = ++this.epoch;
    this.inside.length = 0;
    this.landing.clear();
    this.run = -1;
    this.flushing = false;
    this.mute = 0;
    this.dec = new VideoDecoder({
      output: (f) => (epoch === this.epoch && !this.closed ? this.take(f) : f.close()),
      error: (e) => epoch === this.epoch && !this.closed && (e.name === "QuotaExceededError" ? this.shut() : this.failed(e)),
    });
    this.dec.configure({ codec: this.shelf.stream.codec, codedWidth, codedHeight, optimizeForLatency: false });
  }

  /** (Where the system takes back a decoder that has stood idle, in a hidden tab, that is all: `want` opens the next one.) */
  private shut() {
    try {
      if (this.dec && this.dec.state !== "closed") this.dec.close();
    } catch {
      /* already gone */
    }
    this.dec = null;
  }

  /** The decoder gave up: a new one, a few times; then someone else must play the film. */
  private failed(why: unknown) {
    this.errors++;
    this.why = String(why);
    this.well = 0;
    this.shut();
    const pause = PAUSES[this.strikes++];
    if (pause === undefined) return this.onFail();
    this.again = performance.now() + pause;
    if (!pause) this.reopen();
  }
  private reopen() {
    try {
      this.open();
      this.pump();
    } catch (e) {
      this.failed(e);
    }
  }

  /** Another stream of the same film: what is decoded stays (until it can be had finer, and there is nothing else to do). */
  change(shelf: Shelf) {
    this.shelf = shelf;
    this.strikes = this.well = this.again = 0;
    this.busy = this.quick = 0;
    this.shut();
    this.reopen();
  }

  /** The page is seen again: how long that took is no measure of the decoder. */
  anew() {
    this.busyFrom = this.stuck = this.mute = 0;
  }

  get decoded() {
    return this.held.size;
  }
  get pending() {
    return this.inside.length;
  }
  /** Pictures a second, while it has been at work. */
  get rate() {
    return this.busy > 60 ? (this.quick / this.busy) * 1000 : 0;
  }

  get(frame: number): Slot | null {
    return this.held.get(frame) ?? null;
  }
  /** The nearest picture there is to a frame (within `reach`). */
  nearest(frame: number, reach: number): number {
    for (let i = 0; i <= reach; i++) {
      if (this.held.has(frame - i)) return frame - i;
      if (this.held.has(frame + i)) return frame + i;
    }
    return -1;
  }
  /** How many pictures in a row are ready from the playhead (or from `x`) on, one way. */
  ready(dir: number, most: number, x = this.x): number {
    const last = this.shelf.frames - 1;
    let f = dir >= 0 ? Math.floor(x) : Math.ceil(x);
    let n = 0;
    while (n < most) {
      if (f < 0 || f > last) return most;
      if (!this.held.has(f)) break;
      n++;
      f += dir >= 0 ? 1 : -1;
    }
    return n;
  }

  /**
   * Once a frame: where the playhead is (in frames), which way it goes, how fast (film frames a second); and
   * how many pictures ready in a row are enough not to hurry (none: always as fast as it can).
   */
  want(x: number, dir: number, speed: number, enough = 0) {
    const now = performance.now();
    this.free.push(...this.older);
    this.older = this.old;
    this.old = [];
    const dt = now - this.asked;
    this.purse = Math.min(2, this.purse + (dt / 1000) * CALM * this.fps);
    this.asked = now;
    this.x = x;
    this.dir = dir;
    this.back = 1.3 + 6.7 * Math.min(1, speed / (1.8 * this.fps));
    this.leap = speed > 6 * this.fps ? speed * 0.05 : 0;
    this.easy = enough > 0 && speed < 1.3 * this.fps && this.ready(dir, enough) >= enough;
    if (!this.dec && !this.closed && this.strikes <= PAUSES.length && now >= this.again) this.reopen();
    this.pump();
    // (Counted in frames: while nobody looks it isn't asked for anything.)
    const waits = !!this.dec && (this.flushing || this.inside.length + this.landing.size >= this.queue);
    this.mute = waits ? this.mute + Math.min(50, dt) : 0;
    if (this.mute > MUTE) this.failed("not a word");
    else this.unstick();
  }
  /** What is on the screen now (it is never thrown out). */
  pin(a: number, b: number) {
    this.pins[0] = a;
    this.pins[1] = b;
  }

  private cost(f: number): number {
    const d = this.dir < 0 ? this.x - f : f - this.x;
    return d >= -1 ? Math.abs(d) : -d * this.back;
  }

  /** Of a lighter film than the one that plays now. */
  private coarse(s: Slot) {
    return s.w < this.pic.wide(this.shelf.stream);
  }

  /** The nearest picture that is here, and can be had finer (-1: none). `missing` has come by it. */
  private poor = -1;
  /** The cheapest picture that is neither here nor coming; or else one that can be had finer (-1: all that fit are here). */
  private missing(): number {
    const last = this.shelf.frames - 1;
    this.poor = -1;
    const s = this.dir < 0 ? -1 : 1;
    let a = s > 0 ? Math.floor(this.x) : Math.ceil(this.x);
    let b = a - s;
    for (let n = this.all - 3; n > 0; ) {
      const inA = a >= 0 && a <= last;
      const inB = b >= 0 && b <= last;
      if (!inA && !inB) break;
      let f: number;
      if (inA && (!inB || this.cost(a) <= this.cost(b))) {
        f = a;
        a += s;
      } else {
        f = b;
        b -= s;
      }
      n--;
      const here = this.held.get(f);
      if (here && (this.poor >= 0 || !this.coarse(here))) continue;
      if (this.landing.has(f) || this.inside.includes(f)) continue;
      if (!here) return f;
      this.poor = f;
    }
    return this.poor;
  }

  /** The next key frame on the way, when there is no time for the ones between. */
  private stone(): number {
    const { gop } = this.shelf.stream;
    const s = this.dir < 0 ? -1 : 1;
    let k = Math.round((this.x + s * this.leap) / gop);
    for (let i = 0; i < 4; i++, k += s) {
      const f = k * gop;
      if (f < 0 || f >= this.shelf.frames) return -1;
      if (!this.held.has(f) && !this.landing.has(f) && !this.inside.includes(f)) return f;
    }
    return -1;
  }

  /** What to hand the decoder next (-1: nothing for now). */
  private next(): number {
    if (this.leap) return this.stone();
    const m = this.missing();
    const f = this.towards(m);
    // (What is missing lies behind the film, and too far back for now: what is here, and could be finer, doesn't wait for it.)
    return f < 0 && this.poor >= 0 && this.poor !== m ? this.towards(this.poor) : f;
  }
  /** ...on the way to this one. */
  private towards(m: number): number {
    if (m < 0) return -1;
    const gop = this.shelf.stream.gop;
    const key = m - (m % gop);
    if (this.run >= key && this.run <= m) return this.run;
    // From the key frame. Going back, only once there is room for all that comes out before the one we are after
    // (or it would have to be decoded again), unless that one is needed now.
    if (this.cost(m) > 14) {
      const room = ((this.all - 3) * this.back) / (1 + this.back);
      if (this.cost(key) > room) return -1;
    }
    // (And once there is something new to be had: what comes out before it may be here, and its own data not.)
    let first = key;
    while (first < m && this.held.has(first)) first++;
    return this.shelf.has(first) ? key : -1;
  }

  pump() {
    const dec = this.dec;
    if (!dec || this.closed || dec.state !== "configured") return;
    while (this.inside.length + this.landing.size < this.queue && !(this.easy && this.purse < 1)) {
      const f = this.next();
      if (f < 0) return;
      const data = this.shelf.unit(f);
      if (!data) return;
      if (!this.inside.length) this.busyFrom = 0;
      this.inside.push(f);
      this.run = f + 1;
      this.purse = Math.max(0, this.purse - 1);
      try {
        dec.decode(new EncodedVideoChunk({ type: f % this.shelf.stream.gop === 0 ? "key" : "delta", timestamp: f * STEP, data }));
      } catch (e) {
        this.failed(e);
        return;
      }
    }
  }

  /**
   * Some decoders keep the last few pictures back until they are given more.
   * If one of those is needed now, and there is nothing more to give, they are
   * made to hand them over (the next one they get must be a key frame then).
   */
  private unstick() {
    if (!this.inside.length) {
      this.stuck = 0;
      return;
    }
    const now = performance.now();
    if (!this.stuck || this.lastOut > this.stuck) this.stuck = now;
    if (now - this.stuck < 24 || this.inside.length >= this.queue) return;
    if (this.cost(this.inside[0]) > 12 && !(this.shelf.halted && !this.shelf.has(this.run))) return;
    this.stuck = now;
    if (!this.dec || this.flushing || (this.run % this.shelf.stream.gop !== 0 && this.next() === this.run && this.shelf.has(this.run))) return;
    this.run = -1;
    this.flushing = true;
    const { epoch } = this;
    const done = () => {
      if (epoch === this.epoch) this.flushing = false;
    };
    this.dec.flush().then(done, done);
  }

  /** Fewer textures from now on (for larger pictures), or more. */
  hold(n: number) {
    while (this.pic.slots.length > n) {
      const s = this.lend();
      if (!s) return;
      this.pic.scrap(s);
    }
    this.pic.hold(n).forEach((s) => this.give(s));
  }
  /** One of its textures for something else: a free one, or that of the picture that matters least. */
  lend(): Slot | null {
    const s = this.free.pop() ?? this.least(-1);
    if (s) this.all--;
    return s;
  }
  /** ...and back again. */
  give(s: Slot) {
    this.free.push(s);
    this.all++;
  }

  /** A texture for this picture: a free one, or that of the one that matters least (none, if this one does). */
  private place(f: number): Slot | null {
    const here = this.held.get(f);
    if ((here && !this.coarse(here)) || this.landing.has(f)) return null;
    return this.free.pop() ?? this.least(this.cost(f) + 0.5);
  }
  /** The texture of the picture that costs the most, if that is more than `most`. */
  private least(most: number): Slot | null {
    let worst = -1;
    for (const k of this.held.keys()) {
      if (k === this.pins[0] || k === this.pins[1]) continue;
      const c = this.cost(k);
      if (c > most) {
        most = c;
        worst = k;
      }
    }
    if (worst < 0) return null;
    const slot = this.held.get(worst)!;
    this.held.delete(worst);
    return slot;
  }

  private take(frame: VideoFrame) {
    const f = Math.round(frame.timestamp / STEP);
    const i = this.inside.indexOf(f);
    if (i >= 0) this.inside.splice(0, i + 1);
    const now = (this.lastOut = performance.now());
    this.mute = 0;
    this.out++;
    if (this.strikes && ++this.well > 90) this.strikes = this.well = 0;
    // (Only while it has plenty to do, and the page doesn't sleep: that is its pace, not ours.)
    if (this.busyFrom && this.inside.length > this.queue / 2 && !unseen()) {
      this.busy += now - this.busyFrom;
      this.quick++;
    }
    this.busyFrom = now;
    const slot = this.place(f);
    if (!slot) {
      this.skipped++;
      frame.close();
      this.pump();
      return;
    }
    this.landing.add(f);
    const epoch = this.epoch;
    let direct = true;
    this.intake.take(slot, frame, this.shelf.stream, (how) => {
      this.landing.delete(f);
      if (this.closed) return;
      if (how === "in") {
        const here = this.held.get(f);
        if (here) this.old.push(here);
        this.held.set(f, slot);
        this.onPicture();
      } else this.free.push(slot);
      if (how === "no") {
        // It decodes, but won't hand what it has decoded to the card: another way, or the plain video.
        this.errors++;
        this.onFail();
      } else if (!direct && epoch === this.epoch) this.pump();
    });
    direct = false;
    if (!this.closed && epoch === this.epoch) this.pump();
  }

  /** The textures are gone (the card was reset): so is everything in them. */
  close() {
    this.closed = true;
    this.epoch++;
    this.shut();
    this.held.clear();
    this.free.length = this.old.length = this.older.length = 0;
    this.intake.close();
  }
}
