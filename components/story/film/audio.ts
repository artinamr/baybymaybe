import { FILM_LEN, SPANS } from "../timeline";
import type { Tally } from "./tally";
import { BASE, Band, gain, type Inst, type Voice, type Way } from "./band";
import { road } from "./curve";
import { level, range, smooth } from "./ease";
import { DAY, FALLS, FILM, HELD, NAMES, RAMP, SLIDE, YEAR, china, type Held, type Note, type Part } from "./music";
import { hall } from "./room";
import { B, BREEZE, SECONDS as S, UNDO, at } from "./script";

/**
 * THE SOUND OF THE FILM: half of it. Real instruments and real things (band.ts plays them, music.ts is the score) in a
 * real hall (room.ts works its echo out). Here is what makes it one with the picture. The whole of it, and where every
 * recording comes from: docs/STORY-SOUND.md.
 *
 * BY NIGHT THE READER TURNS THE MUSIC. Every note stands at a second of the film and is played as that is passed, like the
 * pins on the drum of a music box: scrolled quickly it hurries (and leaves notes out, so that it never smears), backwards
 * it goes backwards, more softly; and when the reader stops, it stops. What was struck rings out in the hall.
 *
 * The hand comes off the wheel, and it runs down. Silence. Then day breaks, and
 *
 * BY DAY IT PLAYS BY ITSELF, a beat a second, whatever the reader does: the film only says which part of it, and what
 * happens in the picture is played over it as it happens. (If nobody comes back for a minute or two it goes to sleep.)
 */

/** The storm holds its breath, and so does its china; the first tiles are laid when the day's first stroke has been heard (on the scroll). */
const [BREATH, LAYING, LAID] = [S.day - 0.18, S.day + 0.3, S.day + 1.7].map(at);

/** Up to this second of film it is night, and from it on day; between them nothing is heard at all. */
const TURNS = (S.still + S.tremble) / 2;

/** How loud all of it is (dB), what it is rounded off from, and what it never goes over. */
const LOUD = 0.5;
const SOFT = 0.62;
const MOST = 0.84;

/** The rate most loudspeakers run at: what is worked out before there is one, is worked out for that. */
const RATE = 48000;
/** (Where our own code can't do the hall's echo, the browser's does: it is given it in so many pieces, for it takes each in at one go, 10 ms for a second of it.) */
const PIECES = 4;
/** From this second of film on the day's hall is made ready. */
const NEAR = 30;

/** A note that stands in the film comes this much after its moment, always (seconds): so all of them keep their distance, whenever in it a frame is drawn. */
const LATE = 0.022;
/** The day's music is given to the browser so far ahead (seconds): the page may be held up as long, and nobody hears it. */
const AHEAD = 0.36;
/** So many notes of it at most are begun in one frame (each costs the page a tenth of a millisecond): the others in the next. */
const HANDS = 16;
/** How long a bow or a breath takes to speak (seconds): in the day's music it begins as much sooner. */
const SPEAKS: Partial<Record<string, number>> = { violin: 0.2, viola: 0.26, cello: 0.2, violins: 0.1, violas: 0.09, cellos: 0.045, solo: 0.05, bass: 0.08, horn: 0.08, bowed: 0.34, glass: 0.04, flute: 0.05 };
/** (One that comes out of the note before it, on the same bow, is there at once.) */
const SLURRED = 0.03;
/** Left alone, the day's music goes on as long as this, then softer and softer, and then it sleeps (seconds). */
const [ALONE, SLEEPS] = [50, 110];

/** Whatever turns over by day (the clock's flaps, the sheets') does it so much more softly than by night. */
const QUIETER = 0.6;

/** The bells of those who stay: B, E and F#, which suit every chord of the day, and leave Sam's own notes to Sam. */
const KEPT = [83, 88, 83, 90, 88, 83, 88, 83];

/** A step of the score's making: a few milliseconds at most; as much as half a frame, in one go; only once there is a loudspeaker; only once it is known who does the echo; not before the film is on its way to it. */
type Step = "bit" | "dear" | "wait" | "who" | "late";

const LAST = 160;
/** The second of film each chapter begins at, from the script's own map. */
const CUTS = SPANS.map(({ P0 }) => {
  let [a, z] = [0, LAST];
  for (let i = 0; i < 40; i++) {
    const m = (a + z) / 2;
    if (at(m) < P0) a = m;
    else z = m;
  }
  return z;
});
/** From the scroll to the seconds of the film, and back: the picture's own road, its rounded corners and all (reel.ts). A film that runs evenly runs evenly here. */
export const ROAD = road([...SPANS.map(({ P0 }, i) => [P0, CUTS[i]] as const), [FILM_LEN, LAST]]);

/** The first of a list that stands after `t`. */
function after(list: Note[], t: number): number {
  let [a, z] = [0, list.length];
  while (a < z) {
    const m = (a + z) >> 1;
    if (list[m].t > t) z = m;
    else a = m + 1;
  }
  return a;
}

const partAt = (T: number) => DAY.reduce((a, p) => (T >= p.from ? p : a), DAY[0]);

const WEATHER = ["cicada", "green", "rain", "wind", "gold0", "gold1"];

export class Score {
  private ctx: AudioContext | null = null;
  private on = false;
  /** Its making: what is still to be done, of what kind the next step is, and whether there is enough to be heard. */
  private steps = this.making();
  private next: Step | null = "bit";
  private built = false;
  private dearT = 0;
  band!: Band;
  private master!: GainNode;
  /** Everything goes through this: the turn's silence is total (the hall's echo too). */
  private duck!: GainNode;
  /** The hall as it is by night, and as it is by day: the way into it, and out of it. Only one of them is ever open. */
  private halls: Partial<Record<"night" | "day", GainNode[]>> = {};
  private inside: "night" | "day" | null = null;

  /** Where the film was last (a second of it, and a month of its year), and the way in: seconds before its nought. */
  private T: number | null = null;
  private y = 0;
  private way: number | null = null;
  /** How fast it runs (1: a second of film a second), if its machines are heard, and how long it has stood (at its end, too). */
  private pace = 0;
  private moving = 0;
  /** Scrolled quickly, more happens in the same time: each of it as much softer. */
  private ease = 1;
  private stood = 0;
  private over = 0;
  private level = 1;
  private hushed = false;
  private offset = NaN;
  private last: Record<string, number> = {};
  private mail = 0;
  private touch = 0;
  /** What is bowed, blown, or goes round, as long as it is heard. */
  private going = new Map<string, { v: Voice; level: number; quiet: number; tau: number }>();
  /** The day's music: where it is, and when its next beat comes (on the loudspeaker's clock). */
  private part: Part | null = null;
  private beat = 0;
  private half = 0;
  private bar = 0;
  private count = 0;
  /** What of it is still to be begun: a note, when, how strong. */
  private due: [Note, number, number][] = [];

  /**
   * ITS MAKING, step by step. A page has one thread for all it does, and what holds that up is seen: so this goes on for
   * `ms` and no longer, and what can't be cut small is done only if nothing on the screen moves (`still`).
   */
  make(ms: number, still = false) {
    const t0 = performance.now();
    while (this.next && performance.now() - t0 < ms) {
      const { next } = this;
      if (next === "dear" ? !still : next === "wait" ? !this.ctx : next === "who" ? this.own === null : next === "late" && this.live && (this.T ?? -9) < NEAR) return;
      const { done, value } = this.steps.next();
      this.next = done ? null : value;
      if (next === "dear") return;
    }
  }

  /** The loudspeaker it plays to. */
  attach(ctx: AudioContext) {
    if (this.ctx) return;
    this.ctx = ctx;
    ctx.addEventListener("statechange", this.calls);
    // (If it can't be had, or not soon, the browser's own node does it.)
    const code = ctx.audioWorklet ? ctx.audioWorklet.addModule(`${BASE}hall.js`) : Promise.reject();
    const soon = new Promise<never>((_, no) => setTimeout(no, 8000));
    this.asked = Promise.race([code, soon]).then(() => void (this.own = true)).catch(() => void (this.own = false));
  }
  /** Does our own code do the hall's echo (public/story/sound/hall.js)? Not known at first. */
  private own: boolean | null = null;
  private asked: Promise<void> | null = null;
  private echoes: AudioWorkletNode[] = [];

  /** For the checks, which play it into a file: all of it is made, at once; and every recording is here. (On the page they come by themselves, once somebody wants sound.) */
  async ready(recordings = true) {
    await this.asked;
    while (this.next) this.make(Infinity, true);
    if (recordings) await this.band.all();
  }

  private *making(): Generator<Step, void> {
    let night = yield* this.works("night", RATE);
    yield "wait";
    const c = this.ctx!;
    // (What was made ahead does for a card that runs a little slower, too; for one that runs at twice the rate it is made again.)
    const rate = c.sampleRate > RATE || c.sampleRate <= RATE * 0.9 ? c.sampleRate : RATE;
    if (rate !== RATE) night = yield* this.works("night", rate);
    this.master = c.createGain();
    this.master.gain.value = 0;
    const comp = c.createDynamicsCompressor();
    comp.threshold.value = -9;
    comp.knee.value = 8;
    comp.ratio.value = 8;
    comp.attack.value = 0.004;
    comp.release.value = 0.3;
    // (What is struck hardest is rounded off, never cut: straight up to here, then less and less.)
    const by = c.createGain();
    by.gain.value = gain(LOUD) / 2;
    const soft = c.createWaveShaper();
    const curve = new Float32Array(2049);
    for (let i = 0; i < curve.length; i++) {
      const x = (i - 1024) / 512;
      const v = Math.abs(x);
      curve[i] = v < SOFT ? x : Math.sign(x) * (SOFT + (MOST - SOFT) * Math.tanh((v - SOFT) / (MOST - SOFT)));
    }
    soft.curve = curve;
    this.master.connect(comp).connect(by).connect(soft).connect(c.destination);
    // (All of Sam's notes lie between the D and the D above it, and so does half of what else is played: a wide dip there, or it would all be middle.)
    const dip = c.createBiquadFilter();
    dip.type = "peaking";
    dip.frequency.value = 680;
    dip.Q.value = 0.8;
    dip.gain.value = -3.2;
    this.duck = c.createGain();
    this.duck.connect(dip).connect(this.master);
    yield "bit";
    this.band = new Band(c);
    this.band.out.connect(this.duck);
    // (Low down a hall this size only muddies the music: less of that goes into it, as a mixing desk would have it.)
    const low = c.createBiquadFilter();
    low.type = "lowshelf";
    low.frequency.value = 190;
    low.gain.value = -7;
    this.band.hall.connect(low);
    for (const k of ["night", "day"] as const) {
      const [into, from] = (this.halls[k] = [c.createGain(), c.createGain()]);
      into.gain.value = from.gain.value = 0;
      low.connect(into);
      from.connect(this.duck);
    }
    // It can be heard; the hall's echo comes to it piece by piece.
    this.built = true;
    if (this.on) this.heard(true);
    yield* this.echo(night, rate, this.halls.night!);
    yield "late";
    yield* this.echo(yield* this.works("day", rate), rate, this.halls.day!);
    this.dawn = true;
  }
  /** The day's hall is there. */
  private dawn = false;

  private *works(which: "night" | "day", rate: number): Generator<Step, Float32Array[]> {
    const made = hall(which, rate);
    for (;;) {
      const step = made.next();
      if (step.done) return step.value;
      yield "bit";
    }
  }

  private *echo(d: Float32Array[], rate: number, [into, from]: GainNode[]): Generator<Step, void> {
    const c = this.ctx!;
    yield "who";
    // (Its blocks have to fit into the silence before the first echo, 61 ms of it.)
    const block = Math.pow(2, Math.floor(Math.log2(0.06 * rate - 256)));
    if (this.own && block >= 512) {
      const node = new AudioWorkletNode(c, "hall", { outputChannelCount: [2], channelCount: 1, channelCountMode: "explicit", processorOptions: { echo: d, block } });
      into.connect(node).connect(from);
      this.echoes.push(node);
      return;
    }
    const n = Math.ceil(d[0].length / PIECES);
    for (let k = 0; k < PIECES; k++) {
      yield "dear";
      const piece = c.createBuffer(2, n, c.sampleRate);
      d.forEach((x, e) => piece.getChannelData(e).set(x.subarray(k * n, (k + 1) * n)));
      const conv = c.createConvolver();
      conv.normalize = false;
      conv.buffer = piece;
      conv.connect(from);
      if (!k) into.connect(conv);
      else {
        const later = c.createDelay(5);
        later.delayTime.value = (k * n) / rate;
        into.connect(later).connect(conv);
      }
    }
  }

  /** Somebody is about to want it (a hand over the door's button for sound): the first thing it needs is fetched already. */
  early() {
    if (this.built && this.live) this.band.feed(-4);
  }
  setOn(on: boolean) {
    this.on = on;
    // (While it is off it isn't told where the film is: it comes in where that is by then.)
    if (!on) this.T = null;
    this.heard(on);
  }
  /** The tab is hidden, or back: nothing plays to an empty room. */
  hush(on: boolean) {
    this.away = on;
    if (this.on) this.heard(!on);
  }
  private away = false;
  /** Up, or down and then asleep (a context that runs costs power, silent or not). */
  private heard(yes: boolean) {
    const c = this.ctx;
    if (!c) return;
    const t = c.currentTime;
    if (this.built) {
      this.level = yes ? 1 : 0;
      this.master.gain.cancelScheduledValues(t);
      this.master.gain.setTargetAtTime(this.level, t, yes ? 0.25 : 0.12);
    }
    clearTimeout(this.nap);
    this.nap = 0;
    if (!this.live) return;
    if (!yes) this.nap = window.setTimeout(() => void c.suspend(), 900);
    else void c.resume().catch(() => {});
  }
  private nap = 0;
  /**
   * Something else has stopped it: a phone does, for a call ("interrupted", iOS says), and may well leave it stopped when that is
   * over. It goes on as soon as it may, if it is to be heard, there is somebody to hear it, and it isn't asleep by our own wish.
   */
  private calls = () => {
    const c = this.ctx!;
    if (this.live && this.on && !this.away && !this.nap && c.state !== "running" && c.state !== "closed") void c.resume().catch(() => {});
  };
  /** (A score played into a file, for the checks, has no loudspeaker to rest.) */
  private get live() {
    return !(typeof OfflineAudioContext !== "undefined" && this.ctx instanceof OfflineAudioContext);
  }

  dispose() {
    if (!this.ctx) return;
    clearTimeout(this.nap);
    this.ctx.removeEventListener("statechange", this.calls);
    if (this.live) void this.ctx.suspend();
    this.on = false;
    this.going.clear();
    if (!this.built) return;
    this.band.dispose();
    for (const node of this.echoes) node.port.postMessage("over");
    this.master.disconnect();
  }

  /* ---- what is played, and when --------------------------------------------------------------------------------- */

  /** Now, on the loudspeaker's clock, but evenly: that clock moves on in steps, and a frame comes where it comes. */
  private now(): number {
    const t = this.ctx!.currentTime;
    if (!this.live) return t;
    const page = performance.now() / 1000;
    const off = t - page;
    this.offset = Math.abs(off - this.offset) < 0.06 ? this.offset + (off - this.offset) * 0.03 : off;
    return page + this.offset;
  }

  /** One note, or one thing, at `when`; `loud` times as strong as it is written. */
  private strike(n: Note, when: number, loud = 1, day = false) {
    if (n.gap) {
      const [what, least] = n.gap;
      if (when - (this.last[what] ?? -9) < least) return;
      this.last[what] = when;
    }
    const v = n.v * loud;
    const t = when + (n.late ?? 0);
    // (By day each has a number of its own every time round: no bar is ever played quite like the last.)
    const way = day ? { ...n, day, k: 1000 + (this.touch = (this.touch % 8000) + 1) } : n;
    const early = (day && (n.slur ? SLURRED : SPEAKS[n.what])) || 0;
    if (n.n === null) this.band.play(n.what, t, v, way);
    else this.band.note(n.what as Inst, n.n, t - early, v, early && n.hold !== undefined ? { ...way, hold: n.hold + early } : way);
  }

  /** Whatever stands between two places of a list, as the film goes from the one to the other in `dt` seconds; `when`: it is there. */
  private pass(list: Note[], from: number, to: number, when: number, dt: number) {
    if (to > from) for (let i = after(list, from); i < list.length && list[i].t <= to; i++) this.strike(list[i], when - dt * ((to - list[i].t) / (to - from)), this.ease);
    else
      for (let i = after(list, from) - 1; i >= 0 && list[i].t > to; i--) {
        const loud = list[i].back ?? (list[i].n === null ? 0 : 0.5);
        if (loud) this.strike(list[i], when - dt * ((list[i].t - to) / (from - to)), loud * this.ease);
      }
  }

  /** What goes round, or is held: as strong as this from now on. It begins when it is first heard, and ends when it isn't any more. */
  private keep(key: string, to: number, tau: number, clip: string, way: Way, inst?: Inst, n: number | null = null) {
    const t = this.ctx!.currentTime;
    let one = this.going.get(key);
    if (to < 0.002) to = 0;
    if (!one) {
      const v = to ? this.band.hold(clip, way, inst, n) : null;
      if (!v) return;
      this.going.set(key, (one = { v, level: 0, quiet: 0, tau }));
    }
    if (Math.abs(to - one.level) > (to ? Math.max(0.0015, one.level * 0.03) : 0)) {
      one.v.g.gain.setTargetAtTime(to, t, tau);
      if (to) one.v.tone?.setTargetAtTime(one.v.shade(to), t, tau);
      one.level = to;
      one.quiet = t;
      one.tau = tau;
    }
    if (one.level || t - one.quiet < Math.max(0.1, one.tau * 8)) return;
    one.v.stop(t);
    this.going.delete(key);
  }

  private holds(h: Held, i: number, T: number) {
    const x = h.year ? this.y : T;
    const { curve: c, stays = 0 } = h;
    const key = `h${i}`;
    const end = c[c.length - 1][0];
    const inside = x > c[0][0] && x < end;
    const had = this.going.get(key);
    if (!had && !inside) return;
    let to = inside ? level(c, x) * (stays + (1 - stays) * this.moving) : 0;
    if (h.waves) to *= 1 - h.waves[1] * (0.5 + 0.5 * Math.cos((2 * Math.PI * this.ctx!.currentTime) / h.waves[0]));
    const [clip, rate] = h.n === null ? [h.what, h.rate ?? 1] : Band.pick(this.band.who(h.what as Inst, h.n), h.n);
    // (What is to stop at once does; the rest of it follows gently.)
    const drops = had && to < had.level && x >= end - 0.06;
    this.keep(key, to, drops ? (h.drop ?? 0.12) : 0.07, clip, { ...h, rate }, h.n === null ? undefined : (h.what as Inst), h.n);
    const one = h.bend && this.going.get(key);
    if (!one) return;
    one.v.rate?.setTargetAtTime(rate * Math.pow(2, level(h.bend!, x) / 12), this.ctx!.currentTime, 0.02);
    // (Bent, it is somewhere else in its recording than the band thinks: it just goes round.)
    one.v.round = null;
  }

  /** A soft thump as a title lands. */
  land() {
    if (!this.ctx || !this.on || !this.built) return;
    this.band.play("drum", this.ctx.currentTime, (this.T ?? 0) < TURNS ? 0.5 : 0.22, { on: "drum", much: 4 });
  }

  /** On the way in (`left`: the seconds to the film's own nought, below it): its notes stand before the film's first second. */
  before(t: number, left: number) {
    this.way = left;
  }

  /* ---- the frame -------------------------------------------------------------------------------------------------- */

  update(P: number, tally: Tally, dt: number) {
    const c = this.ctx;
    // (What isn't there yet comes as the film goes on: a bit a frame, what is dear not twice in a quarter of a second.)
    if (this.on && this.next) {
      const now = performance.now();
      const dear = this.next === "dear" && now - this.dearT > 250;
      if (dear) this.dearT = now;
      this.make(2, dear);
    }
    const T = this.way ?? ROAD.at(P);
    this.way = null;
    if (!c || !this.on || !this.built) return void (this.T = null);
    const was = this.T ?? T;
    const wasY = this.y;
    const y = (this.y = tally.year);
    this.T = T;
    if (this.live) this.band.feed(T);
    this.rests(P, T !== was, dt);
    if (this.live && c.state !== "running") return;

    // How fast the film runs. (It breathes a little even where it stands: that isn't counted.)
    const jump = Math.abs(T - was) > 1;
    const speed = dt > 0 && !jump ? Math.min(3, Math.abs(T - was) / dt) : 0;
    this.pace += (speed - this.pace) * Math.min(1, dt * 9);
    this.ease = 1 / Math.sqrt(Math.max(1, this.pace));
    const moving = smooth(Math.min(1, speed / 0.3));
    this.moving += (moving - this.moving) * (1 - Math.exp(-dt / (moving > this.moving ? 0.09 : 0.42)));
    const fwd = T > was && !jump;
    const when = this.now() + LATE;

    // THE SILENCE: the last lamp out, the hall held still; nothing at all. (In it the night's hall becomes the day's.)
    const hush = P >= B.still && P < B.tremble;
    if (hush !== this.hushed) {
      this.hushed = hush;
      this.duck.gain.setTargetAtTime(hush ? 0 : 1, c.currentTime, hush ? 0.04 : 0.02);
      if (hush) this.quiet(0.3);
    }
    this.enter(T < TURNS || !this.dawn ? "night" : "day");

    // (Somewhere else altogether: what rang there is let go.)
    if (jump) this.quiet(0.5);
    else if (T !== was) {
      this.pass(FILM, was, T, when, dt);
      if (y !== wasY && Math.abs(y - wasY) < 1) this.pass(YEAR, wasY, y, when, dt);
    }
    HELD.forEach((h, i) => this.holds(h, i, T));
    this.band.turn();
    this.happens(P, tally, when, fwd, dt);
    this.weather(T, y);

    // The day.
    if (T >= S.day) this.conduct(T, fwd && was < S.day ? when - dt * ((T - S.day) / (T - was)) : null);
    else if (this.part) {
      this.part = null;
      this.due.length = 0;
      this.band.quiet(1.2, true);
    }
  }

  /** All of it lets go. */
  private quiet(seconds: number) {
    this.band.quiet(seconds);
    this.going.clear();
  }

  /** The end settles; and where nobody has moved for a long time, and nothing is heard any more, it all sleeps. */
  private rests(P: number, moved: boolean, dt: number) {
    const c = this.ctx!;
    this.stood = moved ? 0 : this.stood + dt;
    this.over = P > FILM_LEN - 0.1 ? this.over + dt : 0;
    if (this.away) return;
    const left = Math.min(1 - range(this.over, 5, 14), 1 - range(this.stood, SLEEPS, SLEEPS + 12));
    const to = (1 - 0.6 * range(P, 28.0, 29.2)) * left;
    if (Math.abs(to - this.level) > (to ? 0.01 : 0)) this.master.gain.setTargetAtTime((this.level = to), c.currentTime, 0.5);
    if (!this.live) return;
    if (!left && !this.nap) this.nap = window.setTimeout(() => void c.suspend(), 3000);
    else if (left && this.nap) this.heard(true);
  }

  /** The hall as it is now. */
  private enter(which: "night" | "day") {
    if (which === this.inside) return;
    const t = this.ctx!.currentTime;
    for (const k of ["night", "day"] as const)
      for (const { gain: g } of this.halls[k]!) {
        g.cancelScheduledValues(t);
        g.setValueAtTime(k === this.inside ? 1 : 0, t);
        g.linearRampToValueAtTime(k === which ? 1 : 0, t + 0.2);
      }
    this.inside = which;
    this.band.open = which === "day" ? 1.6 : 1;
  }

  /** What has just happened to the film's customers, and what its board and its storm do. (The film's own list of it: tally.ts.) */
  private happens(P: number, tally: Tally, when: number, fwd: boolean, dt: number) {
    const T = this.T!;
    const { band } = this;
    const rnd = Math.random;
    // (The number of what is struck here: by the second it is struck at.)
    const k0 = 9000 + Math.round(T * 30);
    // The board: its flaps, as many as are turning.
    const act = tally.rustle * (T > S.day ? QUIETER : 1);
    this.keep("flapping", act > 0.02 ? 0.4 * act : 0, 0.05, "flapping", {});
    if (act > 0.03 && rnd() < dt * 22 * act) band.play(`flap${this.other("flap", 3)}`, when, (0.1 + 0.16 * act * rnd()) * (T > S.day ? QUIETER : 1), { pan: (rnd() - 0.5) * 1.5, rate: 0.8 + 0.4 * rnd(), much: 1 });

    // The storm: china on china, here and there in it; and then as they are laid.
    const up = P < BREATH ? range(P, B.tremble, B.storm) : 0;
    const down = range(P, LAYING, LAID) * (1 - range(P, B.calm, B.laid));
    if (rnd() < dt * (7 * up + 9 * down) * this.moving) band.play(`china${this.other("storm", 7)}`, when, this.ease * (0.14 - 0.03 * down) * (0.5 + rnd()), { pan: (rnd() - 0.5) * 1.7, rate: 0.7 + 0.5 * rnd(), much: 1 });

    // The night's email, one tile on another.
    const mail = tally.unread;
    if (fwd && mail > this.mail && when - (this.last.mail ?? -9) > 0.036) {
      this.last.mail = when;
      // (The first few come one by one, and are heard one by one.)
      band.play(`china${3 + (mail % 3)}`, when, this.ease * (0.22 + 0.12 * rnd() + 0.32 * Math.max(0, 1 - mail / 8)), { pan: (rnd() - 0.5) * 0.5, rate: 0.8 + 0.3 * rnd(), much: 3 });
    }
    this.mail = mail;

    const site = T < CUTS[2] ? "website" : T < CUTS[3] ? "inbox" : T < CUTS[4] ? "admin" : "followup";
    let k = tally.lost[site];
    for (const { type, pan, n = 0 } of tally.beats) {
      if (type === "lost") {
        k--;
        // Each that goes has its note, further down (at the ramp, further up)...
        const [note, v] = site === "website" ? [FALLS[k], 0.42] : site === "inbox" ? [SLIDE[k], 0.5] : [RAMP[k], 0.44 + 0.025 * k];
        if (!note) continue;
        // (None rings into the next: low down that would be mud, and up the ramp a cluster.)
        this.strike({ t: 0, what: "pizz", n: note, v, pan, hold: 0.24, out: 0.3, much: 5, gap: site === "website" ? ["fall", 0.062] : undefined }, when, this.ease);
        if (site === "followup") this.strike({ t: 0, what: "piano", n: note, v: v + 0.06, hold: 0.62, out: 0.7, much: 7 }, when, this.ease);
        // ...and it is china on stone when it gets there.
        if (when - (this.last.drop ?? -9) < 0.05) continue;
        this.last.drop = when;
        const [one, late] = [this.other("stone", 6), 0.55 + rnd() * 0.2];
        band.play(`stone${one}`, when + late, this.ease * (0.3 + 0.12 * rnd()), { pan, rate: 0.85 + 0.35 * rnd(), much: 2 });
        band.play(`china${one}`, when + late + 0.004, this.ease * (0.13 + 0.08 * rnd()), { pan, rate: 0.75 + 0.3 * rnd(), much: 1 });
      } else if (type === "second") {
        // The slow page counts: dry; from three on, when the first of them turns away, a little lower, and stronger with each.
        if (n) band.play(`tick${1 + (n % 2)}`, when, n < 3 ? 0.75 : 0.8 + 0.035 * n, { pan, rate: n < 3 ? 1.12 : 0.92, much: 7, k: 900 + n });
      } else if (type === "minute") {
        // One flap of the clock on the wall.
        const [one, soft] = [this.other("minute", 3), T > S.day ? QUIETER : 1];
        band.play(`flap${one}`, when, 0.36 * soft, { pan, rate: 0.72, much: 3, k: k0 });
        band.play(`flap${1 + (one % 3)}`, when + 0.03, 0.2 * soft, { pan, rate: 0.6, much: 2, k: k0 + 1 });
      } else if (type === "undo") {
        // A mark comes off Sam's tile again: a press's blow, backwards. It ends where the blow was.
        const quick = Math.min(1.7, Math.max(0.7, (0.538 / UNDO) * this.pace)) * [0.9, 1.06, 1, 1.1][n % 4];
        band.play("unpress", when, 0.7, { pan, rate: quick, much: 6 });
        // (And there the iron lets go; the last time under the day's first chord.)
        band.play("lift", when + 0.51 / quick - 0.06, [0.7, 0.8, 1, 0.7][n % 4], { pan, rate: [1, 1.12, 1.06, 1.2][n % 4], much: 6 });
      } else if (type === "name") {
        // A tile of the line has come round: china, tuned; farther off with every one.
        const [clip, rate] = china(NAMES[n % NAMES.length]);
        band.play(clip, when, 0.32 - 0.012 * n, { pan, far: n > 7, much: 5, rate });
      } else if (type === "kept" && !(tally.year > -0.2 && tally.year < 4.3)) {
        // A bell for one who stays: on the next half of a beat.
        const wait = this.part ? (((this.beat - when) % 0.5) + 0.5) % 0.5 : 0;
        const soft = T > S.nNight[0] && T < S.nNight[1] ? 0.5 : T > CUTS[11] ? 0.6 : 1;
        band.note("vibes", KEPT[Math.floor(Math.abs(pan) * 1000) % KEPT.length], when + wait, 0.11 * soft, { pan, much: 2, day: true, k: k0 });
      }
    }
  }

  /** One of so many recordings by chance, but never the one there was last. */
  private other(what: string, many: number) {
    const was = this.last[`n${what}`] ?? 0;
    return (this.last[`n${what}`] = 1 + ((was + Math.floor(Math.random() * (many - 1))) % many));
  }

  /** THE YEAR'S WEATHER, as the tree has it; and the breeze of the last evening. */
  private weather(T: number, y: number) {
    const breeze = level(BREEZE, T);
    if (!breeze && !(y > -1.4 && y < 6.1)) return WEATHER.forEach((k) => this.keep(k, 0, 0.1, k, {}));
    const on = (a: number, b: number, c: number, d: number) => smooth(range(y, a, b)) * (1 - smooth(range(y, c, d)));
    const live = 0.6 * (0.45 + 0.55 * this.moving);
    const heat = Math.max(on(-1.3, 0.2, 0.8, 1.2), on(3.7, 4.2, 4.6, 6));
    const leaves = on(2.5, 2.85, 3.3, 3.75);
    this.keep("cicada", 0.5 * heat * live, 0.08, "cicada", {});
    this.keep("green", Math.max(0.72 * on(0.95, 1.3, 1.7, 2), 0.25 * leaves, 0.18 * breeze) * live, 0.12, "green", {});
    this.keep("rain", 0.44 * on(1.8, 2.15, 2.6, 2.95) * live, 0.08, "rain", {});
    this.keep("wind", 1.05 * on(1.75, 2.1, 2.6, 2.95) * live, 0.12, "green", { on: "hum", rate: 0.42 });
    // (The gold blows over the floor from the left to the right; petals are lighter than leaves.)
    const blown = Math.max(1.1 * leaves, 0.26 * breeze) * live;
    const across = (Math.PI / 2) * (breeze ? 0.55 : range(y, 2.55, 3.7));
    this.keep("gold0", blown * Math.cos(across), 0.08, "leaves", { pan: -0.7 });
    this.keep("gold1", blown * Math.sin(across), 0.08, "leaves", { pan: 0.7, rate: 0.94 });
  }

  /* ---- the day's music --------------------------------------------------------------------------------------------- */

  /** Beat after beat, each as soon as it is near. `began`: when day broke, if that was just now. */
  private conduct(T: number, began: number | null) {
    const now = this.ctx!.currentTime;
    // (Whoever goes back and forth over it hears it break once.)
    if (began !== null && began - (this.last.dawn ?? -99) < 6) began = null;
    if (!this.part || began !== null) {
      this.part = partAt(T);
      [this.bar, this.half, this.count, this.touch] = [0, 0, 0, 0];
      this.beat = began ?? now + 0.1;
      if (began !== null) this.last.dawn = began;
      // (And whoever comes in from somewhere else hasn't seen it: they hear what comes after.)
      else if (this.part === DAY[0]) [this.bar, this.count] = [3, 6];
    }
    const to = partAt(T);
    if (to !== this.part && to.now) this.enters(to, to.now);
    // (If the page was held up so long that its time is over, it goes on where it would be by now.)
    while (this.beat < now - 0.12) this.goes(T, 0);
    const loud = 1 - range(this.stood, ALONE, SLEEPS);
    while (this.beat < now + AHEAD) this.goes(T, loud);
    // (What is struck stands before what is bowed in every bar: when day breaks, the bows come a frame later.)
    for (const [n, when, by] of this.due.splice(0, HANDS)) this.strike(n, when, by, true);
  }

  /** Another part of it: what the last one still holds is let go in so many seconds. */
  private enters(part: Part, seconds: number) {
    this.part = part;
    [this.bar, this.half, this.count] = [0, 0, 0];
    this.due.length = 0;
    this.band.leave(seconds);
  }

  /** One beat of it. */
  private goes(T: number, loud: number) {
    const to = partAt(T);
    const [beats, until] = this.part!.least ?? [0, 0];
    if (to !== this.part && (this.count >= beats || T >= until || T < this.part!.from)) this.enters(to, 1);
    const { bars, again } = this.part!;
    if (loud) for (const n of bars[this.bar] ?? []) if (n.t >= this.half && n.t < this.half + 1) this.due.push([n, this.beat + n.t - this.half, loud]);
    this.beat += 1;
    this.count++;
    this.half = 1 - this.half;
    if (!this.half && this.bar < bars.length && ++this.bar === bars.length && again !== null) this.bar = again;
  }
}
