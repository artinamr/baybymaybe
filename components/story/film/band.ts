import { CLIPS, NOTES, PACKS, type Clip } from "./bank";
import { level } from "./ease";

/**
 * THE BAND: the recordings, and what plays them. Which recordings there are, and where in their packs: bank.ts (written
 * by tools/sound/). What is played, and when: music.ts and audio.ts.
 *
 * A pack is one MP3 with many short recordings in it. Nothing of it is fetched before somebody wants sound; then the packs
 * come one at a time, in the order the film needs them. A note whose recording isn't there yet is played by a plain voice.
 */
export const BASE = `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/story/sound/`;

export type Inst = keyof typeof NOTES;

/** The second of film from which each pack is needed, and the one from which it is fetched (the first two at once, one after the other). */
const NEEDED = [-4, -4, 14, 38, 82, 97, 90, 108];
export const FETCHED = [-4, -4, -4, 12, 40, 58, 62, 86];

/** A line can fall silent and never say so: after so long without a word (ms) it is let go of, and asked again; so often in all, and no sooner than after so many seconds. */
const QUIET = 30000;
const [ASKS, SLOWLY] = [12, 20];

/**
 * THE MIXING DESK. Where each of the band sits (left -1, right 1); how much of the hall is in it (dB: 0, as much echo as
 * sound); what is taken off its top (Hz; 0: nothing, or note by note, see TONE); its level (dB).
 */
const DESK = {
  // The piano by night, close by, its lid closed; far away in the hall; and by day.
  piano: [-0.06, -7, 0, 0],
  far: [0.24, 5, 0, -2],
  light: [0.05, -6.5, 0, 0],
  harp: [-0.42, -4.5, 0, 0],
  bass: [0.2, -9, 0, 1.5],
  cello: [0.36, -5, 0, 1.5],
  viola: [0.14, -3, 0, 0],
  violin: [-0.34, -3.5, 0, -1],
  lone: [0.1, -2, 0, 0],
  pizz: [0.22, -5, 0, 0],
  pluck: [0.24, -8, 0, 1.5],
  trem: [-0.08, -3, 0, 0],
  solo: [-0.16, -3, 0, -0.5],
  horn: [-0.26, -2, 0, 0],
  wind: [-0.2, -1, 0, 0],
  vibes: [0.3, -7, 0, -1],
  chime: [-0.26, -6, 0, -1.5],
  glass: [0.0, -2, 6500, 0],
  bell: [0.0, 0, 5000, 0],
  drum: [0.02, -8, 0, 0],
  /** What is tapped and stamped by day: nothing sharp about it. */
  soft: [0.1, -7, 3200, 0],
  /** Under a hand, close by, with felt between. */
  felt: [0.05, -13, 2400, 0],
  /** The machine and the weather: all round, not much echo. */
  hum: [0.0, -12, 0, 0],
} as const satisfies Record<string, readonly [number, number, number, number]>;
export type Seat = keyof typeof DESK;
/** Who sits with others. */
const WITH: Partial<Record<Inst, Seat>> = { flute: "wind", clarinet: "wind", bowed: "glass", violins: "violin", violas: "viola", cellos: "cello" };
/** By day the strings play out (their stronger takes, which speak at once and shake more warmly); until those are there, the night's play for them. */
const SOFTER: Partial<Record<Inst, Inst>> = { violins: "violin", violas: "viola", cellos: "cello" };

/**
 * What is played softly is dull, and what is played hard is bright: an instrument's top (Hz) at a middling strength (0.35),
 * and how much it opens and closes with it. (It is taken off note by note: a string that swells grows brighter.)
 */
const TONE: Partial<Record<Seat, readonly [number, number]>> = {
  piano: [1900, 0.7], far: [2600, 0.6], light: [3800, 0.7], harp: [5200, 0.6], bass: [900, 0.6], cello: [2600, 0.7], viola: [3200, 0.75], violin: [5200, 0.7],
  lone: [2600, 0.7], pizz: [3600, 0.7], pluck: [1700, 0.7], trem: [4200, 0.8], solo: [5200, 0.6], horn: [1700, 0.9], wind: [3600, 0.6], vibes: [5600, 0.6], chime: [8000, 0.4],
};
/**
 * The same recording twice in a row is what gives a machine away. So a note that is struck again soon (in so many seconds:
 * later than that nobody can compare them) is played from its second take (its clip's name has a b), or else from the
 * recording above it, then from the one below it, if that is no further off than so many half-tones...
 */
const SAME = 2.6;
const TURNS: Partial<Record<Inst, number>> = { piano: 4, pizz: 3, pluck: 3, vibes: 4, harp: 5, chime: 4 };
/** ...and every touch has its own small oddities (0..1, by its number: the same ones every time the film passes there). */
const odd = (k: number, i: number) => {
  const x = Math.sin(k * 12.9898 + i * 78.233) * 43758.5453;
  return x - Math.floor(x);
};

/**
 * What is bowed or blown is played by people, and they are never all quite together nor quite at a piano's pitch: by day each
 * begins a little before its moment or after it (in so many seconds), and lies up to three cents beside its note; but never
 * more than a quarter of a hertz, so that two on the same note, or an octave apart, don't beat quicker than once a second.
 */
export const PEOPLE = new Set<Inst>(["violin", "viola", "cello", "violins", "violas", "cellos", "bass", "solo", "horn", "flute"]);
const TOGETHER = 0.03;
const beside = (n: number, k: number) => (2 * odd(k, 5) - 1) * Math.min(3, 420 / hz(n));
/**
 * On the same bow as the note before it, a note doesn't begin where the bow takes hold, but further into its recording (from
 * so many seconds to so many: never twice from the same place); it comes in so quickly; and the finger slides the last of the
 * way (at most so many half-tones, in about three times so long).
 */
const INTO = [0.16, 0.6];
const [OVER, SLIDES, SLIDE] = [0.06, 0.8, 0.024];

/** What stands in for a recording that isn't there yet: how high it sounds (Hz), and how long (s). */
const PLAIN: Record<string, [number, number]> = { switch: [1900, 0.02], flap: [3400, 0.012], china: [1300, 0.09], stone: [820, 0.07], tooth: [640, 0.03], tick: [2500, 0.025], tap: [420, 0.05], press: [62, 0.25], lift: [520, 0.05], drum: [58, 0.3], timp: [74, 0.4], boom: [48, 0.8], stuck: [220, 0.12], pull: [1800, 0.03] };

const hz = (n: number) => 440 * Math.pow(2, (n - 69) / 12);
/** Where a recording can turn (none: it is over when it is over). */
const turnsOf = (c: Clip) => c.slice(3) as readonly number[];
export const gain = (db: number) => Math.pow(10, db / 20);

/** How many may sound at once. */
const MANY = 40;
/** What will be gone in so many seconds takes no room any more. */
const GOING = 0.25;
/** So long before and after each turning point of a held note, all of them are made one and the same (seconds). */
const SEAM = 0.02;
/** Which way it goes on at the next one is settled at least so long before it (seconds). */
const SOON = 0.09;

/** A held note, and where in its recording it is. */
type Round = {
  s: AudioBufferSourceNode;
  /** The recording's own beginning in its pack, and its turning points after that (seconds). */
  zero: number;
  turns: readonly number[];
  speed: number;
  /** At second `t` of the context it was at `x`; it goes round from turning point `from` to turning point `to`. */
  t: number;
  x: number;
  from: number;
  to: number;
  /** The stretch it is in, how often in a row, whether it is settled what comes after it; and its number, for the dice. */
  here: number;
  again: number;
  said: boolean;
  k: number;
};

export type Voice = {
  g: GainNode;
  from: number;
  until: number;
  much: number;
  day: boolean;
  /** Bowed, blown, or held down: it would go on for so long. */
  held: boolean;
  /** How strong it is at a second of the context's clock. (Not every browser says what a gain is while it changes. Null: whoever has it sets it, and nothing is planned for it ahead.) */
  strong: ((t: number) => number) | null;
  stop: (at: number) => void;
  /** How fast it is played; and how bright it is (`shade` says how bright, for its strength). */
  rate: AudioParam | null;
  tone: AudioParam | null;
  shade: (v: number) => number;
  round: Round | null;
};
export type Way = {
  /** Where on the desk; or a thing: how far to the left or right (-1..1), and whether it is far off, or close by. */
  on?: Seat;
  pan?: number;
  far?: boolean;
  near?: boolean;
  /** Held so long (seconds; without it a note dies away by itself), then let go in so long. */
  hold?: number;
  out?: number;
  /** It comes in over so long. */
  in?: number;
  /** A bow leans into a long note, and comes out of it again: by so much of its strength. */
  swell?: number;
  /** Or how its strength goes in all: seconds after it begins, how much of it; and in straight lines from one to the next. */
  arc?: readonly (readonly [number, number])[];
  /** It comes out of the note before it, on the same bow: so many half-tones up, or down. */
  slur?: number;
  /** So many cents over its note (or under it): where a singer would have it. */
  cents?: number;
  /** Played so many times as fast. */
  rate?: number;
  /** How much it matters: the least is left out first when there is too much at once. */
  much?: number;
  /** It belongs to the day's music, and goes with it. */
  day?: boolean;
  /** Its number: which touch of all of them this is. */
  k?: number;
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
  /** For the checks: told of everything that is played, and of everything that is let go before its time (tools/qa/film-sound.mjs). */
  heard: ((e: { at: number; what: string; note: number | null; v: number; hold: number; out: number; on: string; rate: number; top: number }) => void) | null = null;
  dropped: ((e: { at: number; from: number; what: string; v: number; seconds: number }) => void) | null = null;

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
    // (What is needed right here first: the last that came into use; then what comes. And what couldn't be had lets the others go before it.)
    for (let k = 0; k < PACKS.length; k++) {
      if (this.packs[k] || this.asked[k] >= ASKS || T < FETCHED[k]) continue;
      const by = next < 0 ? -1 : this.asked[k] - this.asked[next];
      if (by < 0 || (!by && T >= NEEDED[k] && T > 14)) next = k;
    }
    if (next >= 0) void this.load(next);
  }

  /** All of it, at once (the checks: they play to a file). */
  async all() {
    for (let k = 0; k < PACKS.length; k++) if (!this.packs[k]) await this.load(k);
  }

  private async load(k: number) {
    this.busy = true;
    this.asked[k]++;
    const [file, size] = PACKS[k];
    const line = new AbortController();
    const listen = () => setTimeout(() => line.abort(), QUIET);
    let quiet = listen();
    try {
      const r = await fetch(BASE + file, { priority: k < 2 ? "auto" : "low", signal: line.signal });
      if (!r.ok) throw new Error(String(r.status));
      const data = new Uint8Array(size);
      const reader = r.body!.getReader();
      for (let n = 0; n < size; ) {
        const { done, value } = await reader.read();
        if (done) throw new Error("cut short");
        clearTimeout(quiet);
        quiet = listen();
        data.set(value, n);
        n += value.length;
      }
      clearTimeout(quiet);
      const buffer = await new Promise<AudioBuffer>((done, fail) => void this.ctx.decodeAudioData(data.buffer, done, fail)?.catch?.(fail));
      this.packs[k] = this.ready(k, buffer);
    } catch {
      // (Again in a while; and if it can't be had, the plain voices play on.)
      this.again = this.ctx.currentTime + Math.min(SLOWLY, 4 * this.asked[k]);
    }
    clearTimeout(quiet);
    this.busy = false;
  }

  /**
   * Decoders cut a different bit off an MP3's beginning each: its place is found by the blip at its head. And a held note's
   * turning points sound alike (tools/sound/cook.py): the moment round the first is laid over the others once more, so that
   * they are exactly the same, and it can go from any of them to any other without a seam.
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
      const [a, ...more] = turnsOf(c).map((x) => Math.round((zero + c[1] + x) * sampleRate));
      const end = Math.round((zero + c[1] + c[2]) * sampleRate);
      for (const b of more)
        for (let i = -n; i < n && b + i < end; i++) d[b + i] += (d[a + i] - d[b + i]) * (i < 0 ? 1 + (i + 1) / n : 1 - i / n);
    }
    return { buffer, zero };
  }

  has(clip: string) {
    return !!this.packs[CLIPS[clip]?.[0]];
  }

  /** The recording a note is played from (the nearest there is; or, not to have the same one twice, the next), and how much faster. */
  static pick(inst: Inst, note: number, not = ""): [clip: string, rate: number] {
    let best = 0;
    // (Its other take?)
    if (not.endsWith("b")) not = "";
    else if (not && CLIPS[not + "b"]) return [not + "b", Math.pow(2, (note - Number(not.slice(inst.length))) / 12)];
    for (const n of NOTES[inst]) if (inst + n !== not && (!best || Math.abs(n - note) < Math.abs(best - note) || (Math.abs(n - note) === Math.abs(best - note) && n > best))) best = n;
    if (not && Math.abs(best - note) > TURNS[inst]!) return Band.pick(inst, note);
    return [inst + best, Math.pow(2, (note - best) / 12)];
  }
  /** How bright all of them are: by night the piano's lid is down and the strings have their mutes on (1); by day, not. */
  open = 1;
  /** What each note of an instrument was last played from, and when. */
  private had = new Map<string, [clip: string, when: number]>();

  /** What takes a note's top off, by how strongly it is played. */
  private shade(seat: Seat | undefined, n: number | null, v: number): [BiquadFilterNode | null, (v: number) => number] {
    const [top, by] = (seat && TONE[seat]) ?? [0, 0];
    if (!top || n === null) return [null, () => 0];
    // (A high note keeps its own first partials, however soft it is.)
    const least = Math.min(16000, 1.6 * hz(n));
    const shade = (x: number) => Math.min(18000, Math.max(least, top * this.open * Math.pow(Math.max(0.02, x) / 0.35, by)));
    const lp = this.ctx.createBiquadFilter();
    lp.type = "lowpass";
    lp.Q.value = -3;
    // (Worked out anew 375 times a second, not 48,000: nobody hears the difference, and it is half of what it costs.)
    lp.frequency.automationRate = "k-rate";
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

  /** Where a sound goes: a seat (an instrument has its own, unless a place is given); or a place from left to right (nine of them; nine close by; three far off). */
  private seat({ on, pan, far, near }: Way, inst?: Inst): [GainNode, string] {
    if (!on && inst && pan === undefined) on = WITH[inst] ?? (inst as Seat);
    if (on) return [this.strip(on, DESK[on]), on];
    const n = far ? 1 : 4;
    const k = Math.round(Math.max(-1, Math.min(1, (pan ?? 0) / 0.8)) * n);
    const name = `${far ? "off" : near ? "by" : "at"}${k}`;
    return [this.strip(name, far ? [(0.75 * k) / n, 2, 4200, -2] : [(0.8 * k) / n, near ? -13 : -7, 0, 0]), name];
  }

  /* ---- playing -------------------------------------------------------------------- */

  /** A note of an instrument, `v` strong (1: as loud as a single voice ever is), at `when` on the context's clock. */
  note(inst: Inst, n: number, when: number, v: number, way: Way = {}): Voice | null {
    // (Under the violin's lowest string it is the contrabass that plucks.)
    if (inst === "pizz" && n < 55) inst = "pluck";
    inst = this.who(inst, n);
    const key = `${inst} ${n}`;
    const was = this.had.get(key);
    const [clip, rate] = Band.pick(inst, n, was && Math.abs(when - was[1]) < SAME ? was[0] : "");
    if (TURNS[inst]) this.had.set(key, [clip, when]);
    const cents = (way.cents ?? 0) + (way.day && way.k && PEOPLE.has(inst) ? beside(n, way.k) : 0);
    return this.play(clip, when, v, { ...way, rate: rate * (way.rate ?? 1) * Math.pow(2, cents / 1200) }, n, inst);
  }
  /** Who plays it: whoever is asked, or, as long as their recordings aren't there, somebody else. */
  who(inst: Inst, n: number): Inst {
    const softer = SOFTER[inst];
    return softer && !this.has(Band.pick(inst, n)[0]) ? softer : inst;
  }

  /** A recording. */
  play(clip: string, when: number, v: number, way: Way = {}, n: number | null = null, inst?: Inst): Voice | null {
    const c = CLIPS[clip];
    if (!c || v <= 0.0005) return null;
    const { hold, out = 0.25, much = 1, day = false, k = 0, swell = 0, slur = 0 } = way;
    // (No hand is ever quite the same: a hair's breadth later, a little softer or stronger, duller or brighter; a thing, a little higher or lower.)
    if (k) v *= 0.93 + 0.14 * odd(k, 1);
    const rate = (way.rate ?? 1) * (k && n === null ? 0.985 + 0.03 * odd(k, 2) : 1);
    const at = Math.max(when + (!k ? 0 : day && !slur && inst && PEOPLE.has(inst) ? TOGETHER * (odd(k, 3) - 0.5) : 0.006 * odd(k, 3)), this.ctx.currentTime);
    if (!this.room(much, at)) return null;
    const [seat, on] = this.seat(way, inst);
    const pack = this.packs[c[0]];
    const g = this.ctx.createGain();
    const [, start, length] = c;
    const turns = turnsOf(c);
    // How long it lasts by itself; one that goes round, as long as it is held.
    const own = turns.length ? Infinity : length / rate;
    const until = Math.min(at + own, hold === undefined ? (turns.length ? at + 2 : Infinity) : at + hold + out * 1.6);
    // (Its strength in straight lines: seconds after it begins, how strong; and then it is let go.)
    const arc = way.arc ?? (way.in ? [[0, 0], [way.in, 1]] : swell && hold ? [[0, 1 - 1.4 * swell], [0.45 * hold, 1 + 0.5 * swell], [hold, 1 - 1.4 * swell]] : null);
    const lines = (arc ?? [[0, 1]]).map(([x, y]): [number, number] => [x, y * v]);
    if (slur) lines.splice(0, lines.filter(([x]) => x <= OVER).length, [0, 0], [OVER, lines[1] ? level(lines, OVER) : v]);
    lines.forEach(([x, y], i) => (i ? g.gain.linearRampToValueAtTime(y, at + x) : g.gain.setValueAtTime(y, at)));
    const lets = hold !== undefined && at + hold < until ? hold : Infinity;
    if (lets < Infinity) g.gain.setTargetAtTime(0, at + lets, out / 4);
    const strong = (t: number) => (lines.length > 1 ? level(lines, Math.min(t - at, lets)) : v) * Math.exp((-4 * Math.max(0, t - at - lets)) / out);
    const [lp, shade] = this.shade(way.on ?? (inst && (WITH[inst] ?? (inst as Seat))), n, v);
    if (lp) {
      const by = k ? 0.9 + 0.2 * odd(k, 4) : 1;
      lp.frequency.value *= by;
      // (And as it grows stronger it grows brighter, more than it grows louder.)
      arc?.forEach(([x, y], i) => (i ? lp.frequency.linearRampToValueAtTime(by * shade(v * y ** 1.9), at + x) : lp.frequency.setValueAtTime(by * shade(v * y ** 1.9), at)));
      g.connect(lp).connect(seat);
    } else g.connect(seat);
    this.heard?.({ at, what: clip, note: n, v, hold: hold ?? 0, out, on, rate, top: lp ? lp.frequency.value : 0 });
    let src: AudioBufferSourceNode | OscillatorNode;
    let speed: AudioParam | null = null;
    let round: Round | null = null;
    if (pack) {
      const s = (src = this.ctx.createBufferSource());
      s.buffer = pack.buffer;
      s.playbackRate.value = rate;
      speed = s.playbackRate;
      const into = slur && turns.length ? INTO[0] + (INTO[1] - INTO[0]) * odd(k, 6) : 0;
      if (into) {
        speed.setValueAtTime(rate * Math.pow(2, -Math.max(-SLIDES, Math.min(SLIDES, slur)) / 12), at);
        speed.setTargetAtTime(rate, at, SLIDE);
      }
      if (turns.length) round = this.rounds(s, pack.zero + start, turns, at, rate, into);
      s.connect(g);
      s.start(at, pack.zero + start + into);
    } else {
      const plain = this.plain(clip, n, at, g, turns.length > 0);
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
      strong,
      rate: speed,
      tone: lp && lp.frequency,
      shade,
      round,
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
    const { rate = 1 } = way;
    s.buffer = pack.buffer;
    s.playbackRate.value = rate;
    const round = this.rounds(s, pack.zero + c[1], turnsOf(c), t, rate);
    s.connect(g);
    s.start(t, pack.zero + c[1]);
    const voice: Voice = { g, from: t, until: Infinity, much: 9, day: !!way.day, held: true, strong: null, rate: s.playbackRate, tone: lp && lp.frequency, shade, round, stop: (at) => ((voice.until = at), s.stop(at)) };
    s.onended = () => this.gone(voice, lp);
    this.voices.push(voice);
    return voice;
  }

  /* ---- a held note never goes the same round for long ------------------------------------- */

  private dice = 1;

  /** Two stretches and three turning points: it begins with the first stretch, and then goes on with either. */
  private rounds(s: AudioBufferSourceNode, zero: number, turns: readonly number[], t: number, speed: number, x = 0): Round | null {
    const r: Round = { s, zero, turns, speed, t, x, from: 0, to: turns.length - 1, here: 0, again: 1, said: true, k: this.dice++ };
    s.loop = true;
    // (Whatever happens to the page from here on, it goes round by itself.)
    if (turns.length > 2 && odd(r.k, 0) < 0.4) r.to = 1;
    else if (turns.length > 2) r.from = 1;
    this.set(r);
    return turns.length > 2 ? r : null;
  }
  private set({ s, zero, turns, from, to }: Round) {
    const { sampleRate } = s.buffer!;
    s.loopStart = Math.round((zero + turns[from]) * sampleRate) / sampleRate;
    s.loopEnd = Math.round((zero + turns[to]) * sampleRate) / sampleRate;
  }

  /** Once a frame: whoever has come into a new stretch is told which one comes after it. No stretch comes three times in a row. */
  turn() {
    const t = this.ctx.currentTime;
    for (const { round: r, until } of this.voices) {
      if (!r || t <= r.t || t > until) continue;
      const { turns } = r;
      const was = r.x;
      const long = turns[r.to] - turns[r.from];
      r.x += (t - r.t) * r.speed;
      r.t = t;
      const wraps = Math.max(0, Math.ceil((r.x - turns[r.to]) / long));
      r.x -= wraps * long;
      const here = r.x < turns[1] ? 0 : 1;
      if (wraps || here !== r.here || r.x < was) {
        r.again = here === r.here ? r.again + 1 : 1;
        r.here = here;
        r.said = false;
      }
      if (r.said || (turns[here + 1] - r.x) / r.speed < SOON) continue;
      r.said = true;
      const next = r.again > 1 || odd(r.k, r.k * 0.37 + t) < 0.6 ? 1 - here : here;
      [r.from, r.to] = next > here ? [1, 2] : [next, here + 1];
      this.set(r);
    }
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

  /** Room for one more? If there are too many already, what can be heard least of them makes way (or the new one stays away, if that is it). */
  private room(much: number, at: number) {
    let [n, least, left] = [0, null as Voice | null, Infinity];
    for (const v of this.voices) {
      if (v.until <= at + GOING) continue;
      n++;
      // (What was struck is half as strong after two thirds of a second, about.)
      const now = v.much * (v.held ? 1 : 0.5 ** (Math.max(0, at - v.from) / 0.7));
      if (now < left) [least, left] = [v, now];
    }
    if (n < MANY) return true;
    if (!least || left > much) return false;
    this.end(least, 0.14);
    return true;
  }

  /** Lets go of a voice, in so many seconds. */
  end(v: Voice, seconds: number) {
    const t = this.ctx.currentTime;
    // (One that hasn't begun yet never does.)
    if (v.from > t + 0.01) return v.stop(v.from);
    const { gain } = v.g;
    this.dropped?.({ at: t, from: v.from, what: v.held ? "held" : "struck", v: gain.value, seconds });
    if (v.strong && gain.cancelAndHoldAtTime) gain.cancelAndHoldAtTime(t);
    else if (v.strong) {
      gain.cancelScheduledValues(t);
      gain.setValueAtTime(v.strong(t), t);
    }
    gain.setTargetAtTime(0, t, seconds / 5);
    v.stop(t + seconds * 1.6);
    // (Should the others need its room, it goes first.)
    v.much *= 0.3;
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
