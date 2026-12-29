import { CLIPS, NOTES, PACKS } from "./bank";

/**
 * THE BAND: the recordings, and what plays them. Which recordings there are, and where in their packs: bank.ts (written
 * by tools/sound/). What is played, and when: music.ts and audio.ts.
 *
 * A pack is one MP3 with many short recordings in it. Nothing of it is fetched before somebody wants sound; then the packs
 * come one at a time, in the order the film needs them. A note whose recording isn't there yet is played by a plain voice.
 */
const BASE = `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/story/sound/`;

export type Inst = keyof typeof NOTES;

/** The second of film from which each pack is needed, and the one from which it is fetched (the first two at once, one after the other). */
const NEEDED = [-4, -4, 14, 44, 82, 90, 131];
const FETCHED = [-4, -4, -4, 12, 40, 58, 86];

/**
 * THE MIXING DESK. Where each of the band sits (left -1, right 1); how much of the hall is in it (dB: 0, as much echo as
 * sound); what is taken off its top (Hz; 0: nothing, or note by note, see TONE); its level (dB).
 */
const DESK = {
  // The piano by night, close by, its lid closed; far away in the hall; and by day.
  piano: [-0.06, -7, 0, 0],
  far: [0.24, 5, 0, -2],
  light: [0.05, -5, 0, 0],
  harp: [-0.42, -3, 0, 0],
  bass: [0.2, -9, 0, 0],
  cello: [0.36, -4, 0, 0],
  viola: [0.14, -3, 0, 0],
  violin: [-0.34, -1, 0, 0],
  lone: [0.1, -2, 0, 0],
  pizz: [0.26, -5, 0, 0],
  trem: [-0.08, -3, 0, 0],
  solo: [-0.16, -1, 0, 0],
  horn: [-0.26, 0, 0, 0],
  wind: [-0.2, -1, 0, 0],
  vibes: [0.3, -4, 0, 0],
  chime: [-0.26, -2, 0, 0],
  glass: [0.0, 0, 6500, 0],
  bell: [0.0, 0, 5000, 0],
  drum: [0.02, -8, 0, 0],
  /** The machine and the weather: all round, not much echo. */
  hum: [0.0, -12, 0, 0],
} as const satisfies Record<string, readonly [number, number, number, number]>;
export type Seat = keyof typeof DESK;
/** Who sits with others. */
const WITH: Partial<Record<Inst, Seat>> = { flute: "wind", clarinet: "wind", bowed: "glass" };

/**
 * What is played softly is dull, and what is played hard is bright: an instrument's top (Hz) at a middling strength (0.35),
 * and how much it opens and closes with it. (It is taken off note by note: a string that swells grows brighter.)
 */
const TONE: Partial<Record<Seat, readonly [number, number]>> = {
  piano: [1900, 0.7], far: [2600, 0.6], light: [5200, 0.7], harp: [5200, 0.6], bass: [900, 0.6], cello: [2600, 0.7], viola: [3200, 0.75], violin: [5200, 0.7],
  lone: [2600, 0.7], pizz: [3600, 0.7], trem: [4200, 0.8], solo: [5200, 0.6], horn: [1700, 0.9], wind: [3600, 0.6], vibes: [5600, 0.6], chime: [8000, 0.4],
};
/** These are played from a recording above their note, then from one below it, and so on: no two notes in a row are ever quite the same. */
const TURNS: Partial<Record<Inst, number>> = { pizz: 4, vibes: 4, harp: 5 };

/** What stands in for a recording that isn't there yet: how high it sounds (Hz), and how long (s). */
const PLAIN: Record<string, [number, number]> = { switch: [1900, 0.02], flap: [3400, 0.012], china: [1300, 0.09], stone: [820, 0.07], tooth: [640, 0.03], tick: [2500, 0.025], tap: [420, 0.05], press: [62, 0.25], lift: [520, 0.05], drum: [58, 0.3], timp: [74, 0.4], boom: [48, 0.8], stuck: [220, 0.12], pull: [1800, 0.03] };

const hz = (n: number) => 440 * Math.pow(2, (n - 69) / 12);
export const gain = (db: number) => Math.pow(10, db / 20);

/** How many may sound at once. */
const MANY = 40;
/** So long before its end a stretch that goes round is laid over what leads up to its beginning (seconds). */
const SEAM = 0.02;

export type Voice = {
  g: GainNode;
  from: number;
  until: number;
  much: number;
  day: boolean;
  /** Bowed, blown, or held down: it would go on for so long. */
  held: boolean;
  stop: (at: number) => void;
  /** How fast it is played; and how bright it is (`shade` says how bright, for its strength). */
  rate: AudioParam | null;
  tone: AudioParam | null;
  shade: (v: number) => number;
};
export type Way = {
  /** Where on the desk; or a thing: how far to the left or right (-1..1), and whether it is far off. */
  on?: Seat;
  pan?: number;
  far?: boolean;
  /** Held so long (seconds; without it a note dies away by itself), then let go in so long. */
  hold?: number;
  out?: number;
  /** It comes in over so long. */
  in?: number;
  /** Played so many times as fast. */
  rate?: number;
  /** How much it matters: the least is left out first when there is too much at once. */
  much?: number;
  /** It belongs to the day's music, and goes with it. */
  day?: boolean;
};

export class Band {
  /** Everything heard straight, and everything sent into the hall. */
  readonly out: GainNode;
  readonly hall: GainNode;
  private packs: ({ buffer: AudioBuffer; zero: number } | null)[] = PACKS.map(() => null);
  private asked: number[] = PACKS.map(() => 0);
  private busy = false;
  private again = 0;
  private strips = new Map<string, GainNode>();
  readonly voices: Voice[] = [];
  /** For the checks: told of everything that is played (tools/qa/film-sound.mjs). */
  heard: ((e: { at: number; what: string; note: number | null; v: number; hold: number; on: string }) => void) | null = null;

  constructor(private ctx: BaseAudioContext) {
    this.out = ctx.createGain();
    this.hall = ctx.createGain();
    // (The hall hears one sound, whichever side it comes from: its echo comes from everywhere.)
    this.hall.channelCount = 1;
    this.hall.channelCountMode = "explicit";
  }

  /* ---- the recordings ---------------------------------------------------------- */

  /** Fetches what is needed at this second of film, or will be soon: one pack at a time. */
  feed(T: number) {
    if (this.busy) return;
    const now = this.ctx.currentTime;
    if (now < this.again) return;
    let next = -1;
    // (What is needed right here first: the last that came into use; then what comes.)
    for (let k = 0; k < PACKS.length; k++) if (!this.packs[k] && this.asked[k] < 4 && T >= FETCHED[k] && (next < 0 || (T >= NEEDED[k] && T > 14))) next = k;
    if (next >= 0) void this.load(next);
  }

  /** All of it, at once (the checks: they play to a file). */
  async all() {
    for (let k = 0; k < PACKS.length; k++) if (!this.packs[k]) await this.load(k);
  }

  private async load(k: number) {
    this.busy = true;
    this.asked[k]++;
    try {
      const r = await fetch(BASE + PACKS[k][0], { priority: k < 2 ? "auto" : "low" });
      if (!r.ok) throw new Error(String(r.status));
      const data = await r.arrayBuffer();
      const buffer = await new Promise<AudioBuffer>((done, fail) => void this.ctx.decodeAudioData(data, done, fail)?.catch?.(fail));
      this.packs[k] = this.ready(k, buffer);
    } catch {
      // (Again in a while; and if it can't be had, the plain voices play on.)
      this.again = this.ctx.currentTime + 4 * this.asked[k];
    }
    this.busy = false;
  }

  /**
   * Decoders cut a different bit off an MP3's beginning each: its place is found by the blip at its head. And where a held
   * note goes round, the last moment before its end is laid over the moment before its start, so that there is no seam.
   */
  private ready(k: number, buffer: AudioBuffer) {
    const { sampleRate } = buffer;
    const head = new Float32Array(Math.min(buffer.length, Math.round(0.17 * sampleRate)));
    buffer.copyFromChannel(head, 0);
    let top = 0;
    for (let i = 1; i < head.length; i++) if (Math.abs(head[i]) > Math.abs(head[top])) top = i;
    const zero = top / sampleRate;
    const n = Math.round(SEAM * sampleRate);
    const d = buffer.getChannelData(0);
    for (const c of Object.values(CLIPS)) {
      if (c[0] !== k || c.length < 5) continue;
      const [a, b] = [c[3]!, c[4]!].map((x) => Math.round((zero + c[1] + x) * sampleRate));
      for (let i = 1; i <= n; i++) d[b - i] += (d[a - i] - d[b - i]) * (1 - (i - 1) / n);
    }
    return { buffer, zero };
  }

  has(clip: string) {
    return !!this.packs[CLIPS[clip]?.[0]];
  }

  /** The recording a note is played from (the nearest there is; or, not to have the same one twice, the next), and how much faster. */
  static pick(inst: Inst, note: number, not = ""): [clip: string, rate: number] {
    let best = 0;
    for (const n of NOTES[inst]) if (inst + n !== not && (!best || Math.abs(n - note) < Math.abs(best - note) || (Math.abs(n - note) === Math.abs(best - note) && n > best))) best = n;
    if (not && Math.abs(best - note) > TURNS[inst]!) return Band.pick(inst, note);
    return [inst + best, Math.pow(2, (note - best) / 12)];
  }
  /** What each note of an instrument was last played from. */
  private had = new Map<string, string>();

  /** What takes a note's top off, by how strongly it is played. */
  private shade(seat: Seat | undefined, n: number | null, v: number): [BiquadFilterNode | null, (v: number) => number] {
    const [top, by] = (seat && TONE[seat]) ?? [0, 0];
    if (!top || n === null) return [null, () => 0];
    // (A high note keeps its own first partials, however soft it is.)
    const least = Math.min(16000, 1.6 * hz(n));
    const shade = (x: number) => Math.min(18000, Math.max(least, top * Math.pow(Math.max(0.02, x) / 0.35, by)));
    const lp = this.ctx.createBiquadFilter();
    lp.type = "lowpass";
    lp.Q.value = -3;
    lp.frequency.value = shade(v);
    return [lp, shade];
  }

  /* ---- the desk ------------------------------------------------------------------ */

  /** A place on the desk (made when it is first used). */
  private strip(on: string, [pan, echo, top, level]: readonly number[]) {
    const had = this.strips.get(on);
    if (had) return had;
    const c = this.ctx;
    const g = c.createGain();
    g.gain.value = gain(level);
    let last: AudioNode = g;
    if (top) {
      const lp = c.createBiquadFilter();
      lp.type = "lowpass";
      lp.frequency.value = top;
      lp.Q.value = -3;
      last = g.connect(lp);
    }
    const send = c.createGain();
    send.gain.value = gain(echo);
    last.connect(send).connect(this.hall);
    if (pan) {
      const p = c.createStereoPanner();
      p.pan.value = pan;
      last.connect(p).connect(this.out);
    } else {
      // (In the middle: as strong as a panner would have it there.)
      const p = c.createGain();
      p.gain.value = Math.SQRT1_2;
      last.connect(p).connect(this.out);
    }
    this.strips.set(on, g);
    return g;
  }

  /** Where a sound goes: a seat (an instrument has its own, unless a place is given); or a place from left to right (nine of them; three far off). */
  private seat({ on, pan, far }: Way, inst?: Inst): [GainNode, string] {
    if (!on && inst && pan === undefined) on = WITH[inst] ?? (inst as Seat);
    if (on) return [this.strip(on, DESK[on]), on];
    const n = far ? 1 : 4;
    const k = Math.round(Math.max(-1, Math.min(1, (pan ?? 0) / 0.8)) * n);
    const name = `${far ? "off" : "at"}${k}`;
    return [this.strip(name, far ? [(0.75 * k) / n, 2, 4200, -2] : [(0.8 * k) / n, -7, 0, 0]), name];
  }

  /* ---- playing -------------------------------------------------------------------- */

  /** A note of an instrument, `v` strong (1: as loud as a single voice ever is), at `when` on the context's clock. */
  note(inst: Inst, n: number, when: number, v: number, way: Way = {}): Voice | null {
    const key = `${inst} ${n}`;
    const [clip, rate] = Band.pick(inst, n, TURNS[inst] ? this.had.get(key) : "");
    if (TURNS[inst]) this.had.set(key, clip);
    return this.play(clip, when, v, { ...way, rate: rate * (way.rate ?? 1) }, n, inst);
  }

  /** A recording. */
  play(clip: string, when: number, v: number, way: Way = {}, n: number | null = null, inst?: Inst): Voice | null {
    const c = CLIPS[clip];
    if (!c || v <= 0.0005) return null;
    const { rate = 1, hold, out = 0.25, much = 1, day = false } = way;
    const at = Math.max(when, this.ctx.currentTime);
    if (!this.room(much, at)) return null;
    const [seat, on] = this.seat(way, inst);
    this.heard?.({ at, what: clip, note: n, v, hold: hold ?? 0, on });
    const pack = this.packs[c[0]];
    const g = this.ctx.createGain();
    const [, start, length, from, to] = c;
    // How long it lasts by itself; one that goes round, as long as it is held.
    const own = to === undefined ? length / rate : Infinity;
    const until = Math.min(at + own, hold === undefined ? (to === undefined ? Infinity : at + 2) : at + hold + out * 1.6);
    if (way.in) {
      g.gain.setValueAtTime(0, at);
      g.gain.linearRampToValueAtTime(v, at + way.in);
    } else g.gain.setValueAtTime(v, at);
    if (hold !== undefined && at + hold < until) g.gain.setTargetAtTime(0, at + hold, out / 4);
    const [lp, shade] = this.shade(way.on ?? (inst && (WITH[inst] ?? (inst as Seat))), n, v);
    if (lp) g.connect(lp).connect(seat);
    else g.connect(seat);
    let src: AudioBufferSourceNode | OscillatorNode;
    let speed: AudioParam | null = null;
    if (pack) {
      const s = (src = this.ctx.createBufferSource());
      s.buffer = pack.buffer;
      s.playbackRate.value = rate;
      speed = s.playbackRate;
      if (to !== undefined) {
        const r = pack.buffer.sampleRate;
        s.loop = true;
        s.loopStart = Math.round((pack.zero + start + from!) * r) / r;
        s.loopEnd = Math.round((pack.zero + start + to) * r) / r;
      }
      s.connect(g);
      s.start(at, pack.zero + start);
    } else {
      const plain = this.plain(clip, n, at, g, to !== undefined);
      if (!plain) {
        g.disconnect();
        return null;
      }
      src = plain;
    }
    src.stop(until);
    const voice: Voice = {
      g,
      from: at,
      until,
      much,
      day,
      held: hold !== undefined,
      rate: speed,
      tone: lp && lp.frequency,
      shade,
      stop: (t) => {
        if (t >= voice.until) return;
        voice.until = t;
        src.stop(t);
      },
    };
    src.onended = () => this.gone(voice, lp);
    this.voices.push(voice);
    return voice;
  }

  private gone(voice: Voice, lp: AudioNode | null) {
    voice.g.disconnect();
    lp?.disconnect();
    const i = this.voices.indexOf(voice);
    if (i >= 0) this.voices.splice(i, 1);
  }

  /** One that goes round until it is told to stop; whoever has it sets how loud it is. (Not before its recording is there.) */
  hold(clip: string, way: Way = {}, inst?: Inst, n: number | null = null): Voice | null {
    const c = CLIPS[clip];
    const pack = this.packs[c?.[0]];
    if (!pack || c.length < 5) return null;
    const t = this.ctx.currentTime;
    const g = this.ctx.createGain();
    g.gain.value = 0;
    const [lp, shade] = this.shade(way.on ?? (inst && (WITH[inst] ?? (inst as Seat))), n, 0.02);
    if (lp) g.connect(lp).connect(this.seat(way, inst)[0]);
    else g.connect(this.seat(way, inst)[0]);
    const s = this.ctx.createBufferSource();
    const r = pack.buffer.sampleRate;
    s.buffer = pack.buffer;
    s.playbackRate.value = way.rate ?? 1;
    s.loop = true;
    s.loopStart = Math.round((pack.zero + c[1] + c[3]!) * r) / r;
    s.loopEnd = Math.round((pack.zero + c[1] + c[4]!) * r) / r;
    s.connect(g);
    s.start(t, pack.zero + c[1]);
    const voice: Voice = { g, from: t, until: Infinity, much: 9, day: !!way.day, held: true, rate: s.playbackRate, tone: lp && lp.frequency, shade, stop: (at) => ((voice.until = at), s.stop(at)) };
    s.onended = () => this.gone(voice, lp);
    this.voices.push(voice);
    return voice;
  }

  /** A plain voice in place of a recording: one tone that dies away, or is held. */
  private plain(clip: string, n: number | null, at: number, to: GainNode, held: boolean): OscillatorNode | null {
    const kind = PLAIN[clip.replace(/\d+$/, "")];
    if (n === null && !kind) return null;
    const o = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    o.type = held ? "triangle" : "sine";
    o.frequency.value = n === null ? kind[0] : hz(n);
    // (About as loud as the recording would be.)
    const v = n === null ? 0.3 : 0.11;
    g.gain.setValueAtTime(0, at);
    g.gain.linearRampToValueAtTime(v, at + (held ? 0.12 : 0.004));
    if (!held) g.gain.setTargetAtTime(0, at + 0.004, n === null ? kind[1] : 0.5);
    o.connect(g).connect(to);
    o.start(at);
    return o;
  }

  /** Room for one more? If there are too many already, the least of them makes way (or the new one stays away, if it is the least). */
  private room(much: number, at: number) {
    let n = 0;
    for (const v of this.voices) if (v.until > at) n++;
    if (n < MANY) return true;
    let least: Voice | null = null;
    for (const v of this.voices) if (v.until > at + 0.05 && (!least || v.much < least.much || (v.much === least.much && v.from < least.from))) least = v;
    if (!least || least.much > much) return false;
    this.end(least, 0.05);
    return true;
  }

  /** Lets go of a voice, in so many seconds. */
  end(v: Voice, seconds: number) {
    const t = this.ctx.currentTime;
    // (One that hasn't begun yet never does.)
    if (v.from > t + 0.01) return v.stop(v.from);
    const { gain } = v.g;
    if (gain.cancelAndHoldAtTime) gain.cancelAndHoldAtTime(t);
    else {
      gain.cancelScheduledValues(t);
      gain.setValueAtTime(gain.value, t);
    }
    gain.setTargetAtTime(0, t, seconds / 5);
    v.stop(t + seconds * 1.6);
  }

  /** Lets go of all that is being played, or of all of the day's music. */
  quiet(seconds: number, day = false) {
    for (const v of [...this.voices]) if (!day || v.day) this.end(v, seconds);
  }

  /** One part of the day's music gives way to the next: what is still held of it is let go. */
  leave(seconds: number) {
    for (const v of [...this.voices]) if (v.day && v.held && v.until > this.ctx.currentTime + seconds) this.end(v, seconds);
  }

  dispose() {
    for (const v of [...this.voices]) v.stop(0);
    this.voices.length = 0;
    this.out.disconnect();
    this.hall.disconnect();
  }
}
