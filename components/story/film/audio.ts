import type { Tally } from "./tally";
import { clamp01, level, range, smooth } from "./ease";
import { B, BOARD_WAKES, BREEZE, LAMPS_ON, LAST_SUN, SECONDS, UNDO } from "./script";

/**
 * THE SCORE, made live (Web Audio: no files, nothing licensed). Half of the
 * film. Everything is synthesised here:
 *
 *   room      a large room's reverb, generated: noise that decays over ~4.5 s,
 *             darker as it fades
 *   pad       six voices that glide to a new chord as each chapter begins:
 *             dusk, waiting, a cold minor for the night, a sour cluster for
 *             the admin, a low drone a year on; at the turn, nothing; then
 *             lydian, major, warm
 *   line      the wheel's ratchet and the belts' hum while the old line runs:
 *             heard as the picture moves, tooth by tooth, and held when it is
 *   board     its flaps turning over: a dry rustle, as loud as the share of
 *             them that is moving
 *   lost      a falling tone for every customer who leaves
 *   ticks     the clock, faster as the hours fly past
 *   mail      a tile on the pile for every email the badge counts
 *   seconds   the slow page's own count, and each minute of the clock on the wall
 *   presses   iron coming down on paper
 *   storm     every fallen tile going round you, then laid down
 *   turn      the lamps out one by one; silence; a rise; a sub-bass hit as
 *             day breaks and the new floor goes out from your feet
 *   kept      a bell for every customer who stays, or comes back
 *   year      a chord to each season and a bell to each month, down into
 *             the winter and up again; and its weather, as the tree has it:
 *             cicadas over the flowers, wind in the green, thin rain, the
 *             gold blown over the floor, a riroriro on the bare branches,
 *             and a tui as they flower again; under it a run of china, left
 *             to right, as the line's tiles come round with other names
 *   sun       the last of it goes up over the person at the desk, and a chord
 *             goes up with it, one voice after another, and is gone as the
 *             great door opens
 *   breeze    the sea, from the open door, and petals over the floor
 */

const mtof = (m: number) => 440 * Math.pow(2, (m - 69) / 12);

type Mood = { notes: number[]; cut: number; vol: number; sub: number; q?: number };

// One chord per world of colour (MIDI notes, six voices).
const MOODS: Record<string, Mood> = {
  open: { notes: [38, 45, 50, 53, 57, 64], cut: 900, vol: 0.85, sub: 0.6 },
  website: { notes: [45, 52, 57, 59, 62, 64], cut: 1300, vol: 0.9, sub: 0.5 },
  inbox: { notes: [34, 41, 46, 49, 53, 58], cut: 700, vol: 0.85, sub: 0.75 },
  admin: { notes: [37, 44, 49, 50, 56, 61], cut: 1100, vol: 0.75, sub: 0.35, q: 3 },
  followup: { notes: [28, 35, 40, 41, 46, 52], cut: 650, vol: 0.95, sub: 1 },
  you: { notes: [38, 45, 53, 55, 60, 64], cut: 800, vol: 0.7, sub: 0.6 },
  silence: { notes: [38, 45, 53, 55, 60, 64], cut: 300, vol: 0, sub: 0 },
  indigo: { notes: [38, 45, 54, 56, 61, 66], cut: 2600, vol: 0.85, sub: 0.55 },
  teal: { notes: [45, 52, 57, 61, 64, 71], cut: 2800, vol: 0.85, sub: 0.5 },
  platform: { notes: [40, 47, 52, 56, 59, 66], cut: 2600, vol: 0.85, sub: 0.5 },
  gold: { notes: [41, 48, 53, 57, 60, 67], cut: 2400, vol: 0.9, sub: 0.6 },
  home: { notes: [38, 45, 50, 54, 57, 62], cut: 2000, vol: 0.8, sub: 0.55 },
  end: { notes: [41, 48, 53, 57, 60, 67], cut: 1600, vol: 0.45, sub: 0.3 },
  // The year goes by, and comes home: from the gold of the summer through its fourth and its fifth.
  autumn: { notes: [38, 45, 53, 57, 60, 64], cut: 1500, vol: 0.85, sub: 0.6 },
  winter: { notes: [34, 41, 49, 53, 58, 60], cut: 620, vol: 0.95, sub: 0.8 },
  spring: { notes: [36, 43, 52, 58, 62, 67], cut: 2300, vol: 0.85, sub: 0.5 },
};
/** Its seasons, and a bell for each of eleven months, one on the name of each that the picture says; and the two for the twelfth, as it is round. */
const YEAR = ["gold", "autumn", "winter", "spring"];
const MONTHS = [81, 79, 77, 74, 72, 70, 65, 72, 76, 79, 82];
const ROUND = [84, 89];
/** A message's two notes, in the chord of its room: ours, and theirs. */
const PINGS: Record<string, [number, number, number, number]> = { teal: [81, 88, 76, 83], platform: [83, 88, 78, 83], gold: [81, 88, 77, 84] };

function moodAt(P: number): string {
  if (P < 2.4) return "open";
  if (P < 5.0) return "website";
  if (P < 7.8) return "inbox";
  if (P < 10.6) return "admin";
  if (P < 12.8) return "followup";
  if (P < B.handsOff) return "you";
  if (P < B.day) return "silence";
  if (P < 19.8) return "indigo";
  if (P < 21.8) return "teal";
  if (P < 23.8) return "platform";
  if (P < 25.8) return "gold";
  if (P < 28.0) return "home";
  return "end";
}

/** How far the wheel has turned by a second of film, in teeth of its ratchet: a steady hand, then it runs down. */
function teeth(t: number): number {
  const d = SECONDS.still - SECONDS.handsOff;
  const w = Math.min(d, Math.max(0, t - SECONDS.handsOff));
  return 2.4 * (Math.min(t, SECONDS.handsOff) + w - (w * w) / d + (w * w * w) / (3 * d * d));
}

/** The last sun's chord, from the feet to the face. */
const SUNLIGHT = [57, 62, 66, 69, 73, 76];
/** Sam's five stars. */
const STARS = [72, 74, 77, 81, 84];
/** Notes of the current chord's scale for the bells and ticks (pentatonic over the root). */
const PENTA = [0, 2, 4, 7, 9];

/**
 * The pad is the air in the room, and stays under what happens in it: these two hold it there (tools/qa/film-sound.mjs
 * plays the whole score into a file, and says what can be heard over it and what can't).
 */
const PAD = 0.27;
const SUB = 0.065;

/** The whole of it, against other films on the web (tools/qa/film-sound.mjs measures it); and what it never goes over. */
const LOUD = 1.5;
const MOST = 0.89;

/** The rate most loudspeakers run at. */
const RATE = 48000;
/**
 * How long the room rings (until a thousandth is left), how much of that is played (the rest is under everything), and in
 * how many pieces: a browser takes an echo in at one go, 40 ms for the whole of it here, five times that on a slow machine.
 * (Four together cost it a fiftieth of one of its processors more to play than two.)
 */
const RINGS = 4.6;
const HEARD = 3.1;
const PIECES = 4;

/** A step of the score's making: part of a millisecond; as much as half a frame, in one go; only once there is a loudspeaker; not before the film is on its way to it. */
type Step = "bit" | "dear" | "wait" | "late";
/** From this screen of film on, the weather of the year is made ready. */
const NEAR = 19;

/**
 * How strong a band of the noise comes out (its peaks): a narrow one lets very little of it through, and more of it low
 * down, where the noise is. Whatever is struck out of noise is made up for by this, so that its `v` is what is heard.
 */
function through(f: number, q: number): number {
  const x = f / 229;
  const low = 3.2 / (1 + x * x);
  return 1.4 * Math.hypot(0.55 + low, low * x) * Math.sqrt((Math.PI * f) / (q * RATE));
}

/** So many samples of what is made of noise at a time. */
const BIT = 4096;

/** Two seconds of noise, and the room: a cathedral's echo, two channels, darker as it fades. */
class Air {
  readonly noise: Float32Array;
  readonly room: Float32Array[];
  private at = 0;
  private seed = 0x2545f491;
  private low = 0;
  constructor(readonly rate = RATE) {
    this.noise = new Float32Array(rate * 2);
    this.room = [0, 1].map(() => new Float32Array(Math.floor((rate * HEARD) / PIECES) * PIECES));
  }

  /** The next few thousand samples. False once all of it is there. */
  bit(): boolean {
    const { noise, room, rate, at } = this;
    let s = this.seed;
    let low = this.low;
    if (at < noise.length) {
      const to = Math.min(noise.length, at + BIT);
      for (let i = at; i < to; i++) {
        s ^= s << 13;
        s ^= s >>> 17;
        s ^= s << 5;
        const w = s / 2147483648;
        low = 0.97 * low + 0.03 * w;
        noise[i] = w * 0.55 + low * 3.2;
      }
      this.at = to;
    } else {
      const n = room[0].length;
      const ch = Math.floor((at - noise.length) / n);
      const d = room[ch];
      const from = at - noise.length - ch * n;
      const to = Math.min(n, from + BIT);
      if (!from) low = 0;
      const dies = Math.exp(-6.9 / (RINGS * rate));
      let v = 0.9 * Math.exp((-6.9 * from) / (RINGS * rate));
      for (let i = from; i < to; i++) {
        s ^= s << 13;
        s ^= s >>> 17;
        s ^= s << 5;
        // The longer it rings, the more it is filtered.
        low += (s / 2147483648 - low) * (0.94 - (0.9 * i) / (rate * RINGS));
        d[i] = low * v * Math.min(1, i / (rate * 0.012), (n - i) / (rate * 0.4));
        v *= dies;
      }
      this.at += to - from;
      if (to === n) {
        // A few early reflections.
        for (let k = 0; k < 6; k++) {
          const at = Math.floor(rate * (0.019 + k * 0.023 + ch * 0.007));
          if (at < n) d[at] += (0.5 - k * 0.06) * ((s >> k) & 1 ? 1 : -1);
        }
        if (ch) this.level();
      }
    }
    this.seed = s;
    this.low = low;
    return this.at < noise.length + 2 * room[0].length;
  }

  /** As loud as the browser itself would make it (the Web Audio standard's own rule for an echo), were it handed over whole. */
  private level() {
    let power = 0;
    for (const d of this.room) for (let i = 0; i < d.length; i++) power += d[i] * d[i];
    const scale = (0.00125892541 * (44100 / this.rate)) / Math.sqrt(power / (2 * this.rate * RINGS));
    for (const d of this.room) for (let i = 0; i < d.length; i++) d[i] *= scale;
  }
}

/** Two seconds of weather for two ears, to be played round and round: three seasons' worth. */
function* weather(rate: number): Generator<Step, Record<"heat" | "leaves" | "rain", Float32Array[]>> {
  const n = rate * 2;
  const pair = () => [new Float32Array(n), new Float32Array(n)];
  let s = 0x1b873593;
  const white = () => {
    s ^= s << 13;
    s ^= s >>> 17;
    s ^= s << 5;
    return s / 2147483648;
  };
  const rnd = () => 0.5 + 0.5 * white();

  // CICADAS: two choirs, a large kind and a small one, each rattling at its own rate.
  const heat = pair();
  for (const [ch, d] of heat.entries())
    for (const [f, q, beat, v] of [
      [4600 + 150 * ch, 11, 29 + 2 * ch, 1],
      [7200 - 200 * ch, 14, 22 - 3 * ch, 0.75],
    ]) {
      const r = Math.exp((-Math.PI * f) / (q * rate));
      const [a, b] = [2 * r * Math.cos((2 * Math.PI * f) / rate), -r * r];
      let [y1, y2] = [0, 0];
      for (let i = 0; i < n; i++) {
        const y = white() + a * y1 + b * y2;
        y2 = y1;
        y1 = y;
        const p = 0.5 + 0.5 * Math.sin((2 * Math.PI * beat * i) / rate + 2 * ch);
        d[i] += v * y * (0.2 + 0.8 * p * p);
        if (!(i & (BIT - 1))) yield "bit";
      }
    }

  // DRY LEAVES, blown over stone: small scrapes, close together and then not.
  const leaves = pair();
  for (let k = 0; k < 280; k++) {
    const len = Math.floor(rate * (0.006 + 0.026 * rnd()));
    const from = Math.floor(rnd() * (n - len));
    const v = 0.3 + 0.7 * rnd() ** 2;
    const side = rnd();
    let [was, low] = [0, 0];
    for (let i = 0; i < len; i++) {
      const w = white();
      low += (w - 0.8 * was - low) * 0.45;
      was = w;
      const x = low * v * (1 - i / len) ** 2 * Math.min(1, i / 30);
      leaves[0][from + i] += x * (1 - side);
      leaves[1][from + i] += x * side;
    }
    if (!(k & 7)) yield "bit";
  }

  // THIN RAIN: the hiss of all that falls further off, the wind that whistles somewhere, and drops.
  const rain = pair();
  for (const d of rain) {
    const r = Math.exp((-Math.PI * 640) / (22 * rate));
    let [was, y1, y2] = [0, 0, 0];
    for (let i = 0; i < n; i++) {
      const w = white();
      const y = w + 2 * r * Math.cos((2 * Math.PI * (640 + 50 * Math.sin((2 * Math.PI * i) / n))) / rate) * y1 - r * r * y2;
      y2 = y1;
      y1 = y;
      d[i] = 0.05 * (w - 0.7 * was) + 0.0028 * y;
      was = w;
      if (!(i & (BIT - 1))) yield "bit";
    }
  }
  for (let k = 0; k < 420; k++) {
    const dies = rate * (0.002 + 0.005 * rnd());
    const len = Math.floor(dies * 6);
    const from = Math.floor(rnd() * (n - len));
    const f = (2 * Math.PI * (1300 + 2600 * rnd() ** 1.5)) / rate;
    const v = 0.2 + 0.6 * rnd() ** 3;
    const side = rnd();
    for (let i = 0; i < len; i++) {
      const x = Math.sin(f * i * (1 + (0.12 * i) / len)) * Math.exp(-i / dies) * v;
      rain[0][from + i] += x * (1 - side);
      rain[1][from + i] += x * side;
    }
    if (!(k & 7)) yield "bit";
  }

  // All of them equally loud, and no drop or leaf much louder than the rest: what each is heard at is the mix's to say.
  const all = { heat, leaves, rain };
  for (const [l, r] of Object.values(all)) {
    let power = 0;
    for (let i = 0; i < n; i++) power += l[i] * l[i] + r[i] * r[i];
    const by = 0.1 / Math.sqrt(power / (2 * n));
    for (let i = 0; i < n; i++) {
      l[i] = 0.26 * Math.tanh((l[i] * by) / 0.26);
      r[i] = 0.26 * Math.tanh((r[i] * by) / 0.26);
    }
    yield "bit";
  }
  return all;
}

export class Score {
  private ctx: AudioContext | null = null;
  private on = false;
  /** Its making: what is still to be done, of what kind the next step is, and whether there is enough to be heard. */
  private steps = this.making();
  private next: Step | null = "bit";
  private built = false;
  private dearT = 0;
  private master!: GainNode;
  private bus!: GainNode;
  /** Everything goes through this: the turn's silence is total (the room's tail too). */
  private duck!: GainNode;
  private rev!: GainNode;
  private noise!: AudioBuffer;
  private pad: { a: OscillatorNode; b: OscillatorNode; g: GainNode }[] = [];
  private padF!: BiquadFilterNode;
  private padG!: GainNode;
  private sub!: OscillatorNode;
  private subG!: GainNode;
  private roll!: { src: AudioBufferSourceNode; bp: BiquadFilterNode; g: GainNode };
  private hum!: { src: AudioBufferSourceNode; bp: BiquadFilterNode; g: GainNode };
  private wind!: { src: AudioBufferSourceNode; bp: BiquadFilterNode; g: GainNode };
  private windPan!: StereoPannerNode;
  private air!: { src: AudioBufferSourceNode; bp: BiquadFilterNode; g: GainNode };
  private climb!: { o: OscillatorNode; lp: BiquadFilterNode; g: GainNode };
  /** The seasons' weather, and where the leaves are in the room. */
  private seasons: Record<"heat" | "leaves" | "rain", GainNode> | null = null;
  private blown!: StereoPannerNode;
  private wasYear = 0;
  private lastMail = 0;
  private mailT = 0;
  private mood = "";
  /** How far the last sun has come up the person, and its chord while it is there. */
  private sun = 0;
  private glow: { out: GainNode; voices: GainNode[]; os: OscillatorNode[] } | null = null;
  private prevP = -1;
  private tickAcc = 0;
  private tickN = 0;
  private lastLost = 0;
  private lostThisSec = 0;
  private secT = 0;
  private bellsThisSec = 0;
  private pulseAcc = 0;
  private pulseN = 0;
  /** The second of film heard last, and how fast it runs (1: as it plays). */
  private prevT = -1;
  private pace = 0;
  private tooth = 0;
  private toothT = 0;
  private heartAcc = 0;
  private loops: (OscillatorNode | AudioBufferSourceNode)[] = [];
  /** What can be set up a frame or two before it is heard: one of them a frame. */
  private soon: (() => void)[] = [];

  /**
   * ITS MAKING, step by step. A page has one thread for all it does, and what holds that up is seen: so this goes on for
   * `ms` and no longer, and what can't be cut small is done only if nothing on the screen moves (`still`).
   */
  make(ms: number, still = false) {
    const t0 = performance.now();
    while (this.next && performance.now() - t0 < ms) {
      const { next } = this;
      if (next === "dear" ? !still : next === "wait" ? !this.ctx : next === "late" && this.live && this.prevP < NEAR) return;
      const { done, value } = this.steps.next();
      this.next = done ? null : value;
      if (next === "dear") return;
    }
  }

  /** The loudspeaker it plays to. (Played into a file it is made at once: there is nobody to hold up.) */
  attach(ctx: AudioContext) {
    this.ctx ??= ctx;
    while (!this.live && this.next) this.make(Infinity, true);
  }

  private buffer(d: Float32Array[]) {
    const b = this.ctx!.createBuffer(d.length, d[0].length, this.ctx!.sampleRate);
    d.forEach((x, ch) => b.getChannelData(ch).set(x));
    return b;
  }

  private *making(): Generator<Step, void> {
    let made = new Air();
    while (made.bit()) yield "bit";
    yield "wait";
    const c = this.ctx!;
    // (What was made ahead does for a card that runs a little slower, too; for one that runs at twice the rate it is made again.)
    if (c.sampleRate > RATE || c.sampleRate <= RATE * 0.9) {
      made = new Air(c.sampleRate);
      while (made.bit()) yield "bit";
    }
    this.master = c.createGain();
    this.master.gain.value = 0;
    const comp = c.createDynamicsCompressor();
    comp.threshold.value = -10;
    comp.knee.value = 8;
    comp.ratio.value = 8;
    comp.attack.value = 0.004;
    comp.release.value = 0.3;
    // (What is struck hardest is rounded off, never cut: straight up to here, then less and less.)
    const by = c.createGain();
    by.gain.value = LOUD / 2;
    const soft = c.createWaveShaper();
    const from = 0.62;
    const curve = new Float32Array(2049);
    for (let i = 0; i < curve.length; i++) {
      const x = (i - 1024) / 512;
      const v = Math.abs(x);
      curve[i] = v < from ? x : Math.sign(x) * (from + (MOST - from) * Math.tanh((v - from) / (MOST - from)));
    }
    soft.curve = curve;
    this.master.connect(comp).connect(by).connect(soft).connect(c.destination);
    this.duck = c.createGain();
    this.duck.gain.value = 1;
    this.duck.connect(this.master);
    this.bus = c.createGain();
    this.bus.gain.value = 1;
    this.bus.connect(this.duck);
    this.rev = c.createGain();
    this.rev.gain.value = 1;
    const room = c.createGain();
    room.gain.value = 0.55;
    room.connect(this.duck);
    // Noise, for everything that hisses, rolls and clicks.
    this.noise = this.buffer([made.noise]);
    yield "bit";

    // The pad.
    this.padF = c.createBiquadFilter();
    this.padF.type = "lowpass";
    this.padF.frequency.value = 800;
    this.padF.Q.value = 0.7;
    this.padG = c.createGain();
    this.padG.gain.value = 0;
    this.padF.connect(this.padG);
    this.padG.connect(this.bus);
    const padSend = c.createGain();
    padSend.gain.value = 0.8;
    this.padG.connect(padSend).connect(this.rev);
    const lfo = c.createOscillator();
    lfo.frequency.value = 0.07;
    const lfoG = c.createGain();
    lfoG.gain.value = 220;
    lfo.connect(lfoG).connect(this.padF.frequency);
    lfo.start();
    this.loops.push(lfo);
    for (let i = 0; i < 6; i++) {
      yield "bit";
      const a = c.createOscillator();
      const bo = c.createOscillator();
      a.type = "sawtooth";
      bo.type = "triangle";
      a.detune.value = -7 + i;
      bo.detune.value = 6 - i;
      const g = c.createGain();
      const v = 0.06 / (1 + i * 0.12);
      g.gain.value = v;
      a.connect(g);
      // (The last one has a second an octave up: a shimmer, not a whistle.)
      const top = c.createGain();
      top.gain.value = i === 5 ? 0.2 : 1;
      bo.connect(top).connect(g);
      g.connect(this.padF);
      // Each comes and goes by itself, so slowly that the chord only seems to breathe.
      const swell = c.createOscillator();
      swell.frequency.value = 0.037 + i * 0.013;
      const by = c.createGain();
      by.gain.value = v * 0.45;
      swell.connect(by).connect(g.gain);
      swell.start();
      this.loops.push(swell);
      a.frequency.value = mtof(38 + i * 5);
      bo.frequency.value = mtof(38 + i * 5);
      a.start();
      bo.start();
      this.loops.push(a, bo);
      this.pad.push({ a, b: bo, g });
    }
    yield "bit";
    this.sub = c.createOscillator();
    this.sub.type = "sine";
    this.sub.frequency.value = mtof(26);
    this.subG = c.createGain();
    this.subG.gain.value = 0;
    this.sub.connect(this.subG).connect(this.bus);
    this.sub.start();
    this.loops.push(this.sub);

    // Rolling (our customer), and the machine's hum.
    yield "bit";
    this.roll = this.loopNoise(300, 1.1, 0);
    this.hum = this.loopNoise(90, 0.6, 0.0);
    this.windPan = c.createStereoPanner();
    this.wind = this.loopNoise(320, 0.7, 0, this.windPan);
    this.windPan.connect(this.bus);
    // The rise before the day: air, and a note, that climb as the tiles do.
    yield "bit";
    this.air = this.loopNoise(200, 3, 0);
    const o = c.createOscillator();
    o.type = "sawtooth";
    o.frequency.value = 110;
    const lp = c.createBiquadFilter();
    lp.type = "lowpass";
    lp.frequency.value = 400;
    const g = c.createGain();
    g.gain.value = 0;
    o.connect(lp).connect(g).connect(this.bus);
    o.start();
    this.loops.push(o);
    this.climb = { o, lp, g };
    const airSend = c.createGain();
    airSend.gain.value = 0.6;
    this.air.g.connect(airSend).connect(this.rev);
    const humSend = c.createGain();
    humSend.gain.value = 0.6;
    this.hum.g.connect(humSend).connect(this.rev);
    // It can be heard; the room's echo comes to it piece by piece.
    this.built = true;
    if (this.on) this.heard(true);
    const n = made.room[0].length / PIECES;
    for (let k = 0; k < PIECES; k++) {
      yield "dear";
      const conv = c.createConvolver();
      conv.normalize = false;
      conv.buffer = this.buffer(made.room.map((d) => d.subarray(k * n, (k + 1) * n)));
      conv.connect(room);
      if (!k) this.rev.connect(conv);
      else {
        const later = c.createDelay(HEARD);
        later.delayTime.value = (k * n) / made.rate;
        this.rev.connect(later).connect(conv);
      }
    }
    yield "late";
    const sky = yield* weather(c.sampleRate);
    this.blown = c.createStereoPanner();
    const seasons = {} as Record<keyof typeof sky, GainNode>;
    for (const [k, d] of Object.entries(sky) as [keyof typeof sky, Float32Array[]][]) {
      const src = c.createBufferSource();
      src.buffer = this.buffer(d);
      src.loop = true;
      const g = (seasons[k] = c.createGain());
      g.gain.value = 0;
      const out = k === "leaves" ? this.blown : g;
      src.connect(g);
      if (out !== g) g.connect(out);
      out.connect(this.bus);
      const s = c.createGain();
      s.gain.value = 0.3;
      out.connect(s).connect(this.rev);
      src.start();
      this.loops.push(src);
      yield "bit";
    }
    this.seasons = seasons;
  }

  private loopNoise(f: number, q: number, v: number, to: AudioNode = this.bus) {
    const c = this.ctx!;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    src.loop = true;
    const bp = c.createBiquadFilter();
    bp.type = "bandpass";
    bp.frequency.value = f;
    bp.Q.value = q;
    const g = c.createGain();
    g.gain.value = v;
    src.connect(bp).connect(g).connect(to);
    src.start();
    this.loops.push(src);
    return { src, bp, g };
  }

  setOn(on: boolean) {
    this.on = on;
    this.heard(on);
  }
  /** The tab is hidden, or back: nothing plays to an empty room. */
  hush(on: boolean) {
    if (this.on) this.heard(!on);
  }
  /** Up, or down and then asleep (a context that runs costs power, silent or not). */
  private heard(yes: boolean) {
    const c = this.ctx;
    if (!c) return;
    const t = c.currentTime;
    if (this.built) {
      this.master.gain.cancelScheduledValues(t);
      this.master.gain.setTargetAtTime(yes ? 0.9 : 0, t, yes ? 0.25 : 0.12);
    }
    clearTimeout(this.nap);
    if (!this.live) return;
    if (!yes) this.nap = window.setTimeout(() => void c.suspend(), 900);
    else if (c.state === "suspended") void c.resume();
  }
  private nap = 0;
  /** (A score played into a file, for the checks, has no loudspeaker to rest.) */
  private get live() {
    return !(typeof OfflineAudioContext !== "undefined" && this.ctx instanceof OfflineAudioContext);
  }

  dispose() {
    if (!this.ctx) return;
    clearTimeout(this.nap);
    if (this.live) void this.ctx.suspend();
    for (const source of this.loops) {
      try {
        source.stop();
      } catch {
        /* already stopped */
      }
    }
    this.loops = [];
    try {
      this.master?.disconnect();
    } catch {
      /* already gone */
    }
  }

  /* ---- one-shot voices ------------------------------------------------------ */

  private pan(x: number) {
    const p = this.ctx!.createStereoPanner();
    p.pan.value = Math.max(-1, Math.min(1, x));
    return p;
  }

  /** A falling tone: a customer lost. */
  private fallTone(pan: number, big = false) {
    const c = this.ctx!;
    const t = c.currentTime;
    const f0 = big ? 520 : 380 + Math.random() * 300;
    const dur = big ? 2.6 : 1.3 + Math.random() * 0.5;
    const o = c.createOscillator();
    o.type = "sine";
    o.frequency.setValueAtTime(f0, t);
    o.frequency.exponentialRampToValueAtTime(f0 / (big ? 8 : 3), t + dur);
    const o2 = c.createOscillator();
    o2.type = "triangle";
    o2.frequency.setValueAtTime(f0 * 1.5, t);
    o2.frequency.exponentialRampToValueAtTime((f0 * 1.5) / (big ? 6 : 3), t + dur);
    const g = c.createGain();
    const v = big ? 0.15 : 0.022;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(v, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    const g2 = c.createGain();
    g2.gain.value = 0.25;
    const p = this.pan(pan);
    o.connect(g);
    o2.connect(g2).connect(g);
    g.connect(p);
    p.connect(this.bus);
    const s = c.createGain();
    s.gain.value = big ? 0.9 : 0.6;
    p.connect(s).connect(this.rev);
    o.start(t);
    o2.start(t);
    o.stop(t + dur + 0.05);
    o2.stop(t + dur + 0.05);
  }

  /** An FM bell: a customer kept. */
  private bell(midi: number, pan: number, v = 0.08, dur = 2.6, when = 0) {
    const c = this.ctx!;
    const t = c.currentTime + when;
    const f = mtof(midi);
    const car = c.createOscillator();
    car.frequency.value = f;
    const mod = c.createOscillator();
    mod.frequency.value = f * 3.5;
    const mg = c.createGain();
    mg.gain.setValueAtTime(f * 2.4, t);
    mg.gain.exponentialRampToValueAtTime(f * 0.05, t + dur * 0.6);
    mod.connect(mg).connect(car.frequency);
    const g = c.createGain();
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(v, t + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0005, t + dur);
    const p = this.pan(pan);
    car.connect(g).connect(p).connect(this.bus);
    const s = c.createGain();
    s.gain.value = 0.7;
    p.connect(s).connect(this.rev);
    car.start(t);
    mod.start(t);
    car.stop(t + dur + 0.05);
    mod.stop(t + dur + 0.05);
  }

  /** One customer's musical fingerprint: unresolved first, resolved later. */
  private theme(resolved: boolean, quiet = false) {
    const notes = resolved ? [74, 78, 81, 86] : [74, 77, 81, 76];
    const c = this.ctx!;
    const t = c.currentTime;
    notes.forEach((note, i) => this.soon.push(() => this.bell(note, (i - 1.5) * 0.13, quiet ? 0.024 : 0.045, 3.2, Math.max(0, t + i * 0.48 - c.currentTime))));
  }

  /** THE LAST SUN, as high as it is (0 to 1): each of its voices comes in as the light gets to it, and goes with it; whichever way the film runs, and at any pace. */
  private sunlight(high: number) {
    const c = this.ctx!;
    const t = c.currentTime;
    if (!this.glow) {
      const out = c.createGain();
      out.gain.value = 1;
      const lp = c.createBiquadFilter();
      lp.type = "lowpass";
      lp.frequency.value = 1900;
      lp.Q.value = 0.4;
      lp.connect(out).connect(this.bus);
      const s = c.createGain();
      s.gain.value = 0.9;
      out.connect(s).connect(this.rev);
      const os: OscillatorNode[] = [];
      const voices = SUNLIGHT.map((note, i) => {
        const g = c.createGain();
        g.gain.value = 0;
        const p = this.pan((i % 2 ? 0.09 : -0.09) * (i + 1));
        g.connect(p).connect(lp);
        for (const off of [-5, 4]) {
          const o = c.createOscillator();
          o.type = "triangle";
          o.frequency.value = mtof(note);
          o.detune.value = off;
          o.connect(g);
          o.start();
          os.push(o);
        }
        return g;
      });
      this.glow = { out, voices, os };
    }
    const { voices, os } = this.glow;
    const n = voices.length;
    voices.forEach((g, i) => g.gain.setTargetAtTime((0.028 / (1 + 0.22 * i)) * smooth(clamp01((high * (n + 2) - i) / 3)), t, high ? 0.16 : 0.5));
    if (high) return;
    os.forEach((o) => o.stop(t + 4));
    this.glow = null;
  }

  /** The old machine's rhythm feels like the owner's heartbeat. */
  private heartbeat(v: number) {
    const c = this.ctx!;
    for (const [delay, strength] of [[0, 1], [0.19, 0.55]]) {
      const t = c.currentTime + delay;
      const o = c.createOscillator();
      o.type = "sine";
      o.frequency.setValueAtTime(76, t);
      o.frequency.exponentialRampToValueAtTime(38, t + 0.23);
      const g = c.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(v * strength, t + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.36);
      o.connect(g).connect(this.bus);
      o.start(t);
      o.stop(t + 0.4);
    }
  }

  /** A short filtered noise burst (ticks, typewriter keys, clicks). */
  private click(f: number, q: number, v: number, dur: number, pan = 0, when = 0, wet = 0.25) {
    const c = this.ctx!;
    const t = c.currentTime + when;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    const bp = c.createBiquadFilter();
    bp.type = "bandpass";
    bp.frequency.value = f;
    bp.Q.value = q;
    const g = c.createGain();
    const all = v / through(f, q);
    g.gain.setValueAtTime(all, t);
    g.gain.exponentialRampToValueAtTime(all * 0.005, t + dur);
    const p = this.pan(pan);
    src.connect(bp).connect(g).connect(p).connect(this.bus);
    if (wet) {
      const s = c.createGain();
      s.gain.value = wet;
      p.connect(s).connect(this.rev);
    }
    src.start(t, Math.random() * 1.5);
    src.stop(t + dur + 0.02);
  }

  /** A tile on a tile: fired clay, struck. Four of a plate's own notes, the higher the sooner gone, and the touch itself. */
  private clink(f: number, v: number, pan = 0, when = 0, wet = 0.5, ring = 1) {
    const c = this.ctx!;
    const t = c.currentTime + when;
    const p = this.pan(pan);
    p.connect(this.bus);
    const s = c.createGain();
    s.gain.value = wet;
    p.connect(s).connect(this.rev);
    for (const [r, a, d] of [[1, 0.5, 0.13], [1.53, 0.32, 0.09], [2.47, 0.22, 0.055], [3.9, 0.12, 0.03]]) {
      const o = c.createOscillator();
      o.frequency.value = f * r * (0.99 + Math.random() * 0.02);
      const g = c.createGain();
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(v * a, t + 0.001);
      g.gain.exponentialRampToValueAtTime(v * a * 0.004, t + d * ring);
      o.connect(g).connect(p);
      o.start(t);
      o.stop(t + d * ring + 0.01);
    }
    this.click(Math.min(9000, f * 3.4), 1.6, v * 0.5, 0.012, pan, when, wet * 0.5);
  }

  /** Metal: a few inharmonic partials, struck. */
  private clang(base: number, v: number, dur: number, pan = 0) {
    const c = this.ctx!;
    const t = c.currentTime;
    const p = this.pan(pan);
    const g = c.createGain();
    g.gain.setValueAtTime(v, t);
    g.gain.exponentialRampToValueAtTime(0.0005, t + dur);
    g.connect(p).connect(this.bus);
    const s = c.createGain();
    s.gain.value = 0.9;
    p.connect(s).connect(this.rev);
    for (const r of [1, 2.76, 5.4, 8.93]) {
      const o = c.createOscillator();
      o.frequency.value = base * r * (0.99 + Math.random() * 0.02);
      const og = c.createGain();
      og.gain.value = 1 / r;
      o.connect(og).connect(g);
      o.start(t);
      o.stop(t + dur);
    }
    this.click(base * 6, 1, v * 0.8, 0.05, pan, 0, 0.3);
  }

  /** A press comes down: its weight, the iron, the paper under it, and the iron going back up. (`v`: 1 for the three; Paid is more.) */
  private stamp(pan: number, v = 1) {
    const c = this.ctx!;
    const t = c.currentTime;
    const o = c.createOscillator();
    o.type = "triangle";
    o.frequency.setValueAtTime(150, t);
    o.frequency.exponentialRampToValueAtTime(47, t + 0.13);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.5 * v, t + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0005, t + 0.42);
    o.connect(g).connect(this.bus);
    const s = c.createGain();
    s.gain.value = 0.35;
    g.connect(s).connect(this.rev);
    o.start(t);
    o.stop(t + 0.45);
    this.click(230, 1.1, 0.42 * v, 0.1, pan, 0, 0.5);
    this.clang(93 / Math.sqrt(v), 0.13 * v, 0.55, pan);
    this.click(1500, 1.4, 0.2 * v, 0.035, pan, 0, 0.4);
    this.click(620, 6, 0.08, 0.05, pan, 0.34, 0.5);
    this.click(1900, 7, 0.05, 0.03, pan, 0.37, 0.5);
  }

  /** A press's blow backwards: it swells out of nothing, and stops dead where the blow was. A mark comes off again. */
  private unstamp(paid: boolean, pan: number) {
    const c = this.ctx!;
    const t = c.currentTime;
    const end = t + UNDO;
    const all = c.createGain();
    all.gain.setValueAtTime(0.0008, t);
    all.gain.exponentialRampToValueAtTime(0.13, end);
    all.gain.linearRampToValueAtTime(0, end + 0.012);
    const p = this.pan(pan);
    all.connect(p).connect(this.bus);
    const s = c.createGain();
    s.gain.value = 0.5;
    p.connect(s).connect(this.rev);
    // The iron rings back into the blow...
    const base = paid ? 70 : 52;
    for (const r of [1, 2.76, 5.4, 8.93]) {
      const o = c.createOscillator();
      o.frequency.value = base * r * (0.99 + Math.random() * 0.02);
      const g = c.createGain();
      g.gain.value = 0.5 / r;
      o.connect(g).connect(all);
      o.start(t);
      o.stop(end + 0.03);
    }
    // ...and the ink is drawn off the card: a breath that rises, and is gone.
    const src = c.createBufferSource();
    src.buffer = this.noise;
    const bp = c.createBiquadFilter();
    bp.type = "bandpass";
    bp.Q.value = 1.6;
    bp.frequency.setValueAtTime(260, t);
    bp.frequency.exponentialRampToValueAtTime(paid ? 2600 : 1900, end);
    src.connect(bp).connect(all);
    src.start(t, Math.random() * 1.5);
    src.stop(end + 0.03);
  }

  /** The hit at the turn: a sub that drops, with a crack of noise. */
  private hit() {
    const c = this.ctx!;
    const t = c.currentTime;
    const o = c.createOscillator();
    o.type = "sine";
    o.frequency.setValueAtTime(70, t);
    o.frequency.exponentialRampToValueAtTime(26, t + 1.6);
    const sh = c.createWaveShaper();
    const curve = new Float32Array(256);
    for (let i = 0; i < 256; i++) {
      const x = i / 128 - 1;
      curve[i] = Math.tanh(x * 2.6);
    }
    sh.curve = curve;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.9, t + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0005, t + 2.6);
    o.connect(sh).connect(g).connect(this.bus);
    const s = c.createGain();
    s.gain.value = 0.5;
    g.connect(s).connect(this.rev);
    o.start(t);
    o.stop(t + 2.7);
    this.click(180, 0.6, 0.6, 0.6, 0, 0, 0.8);
  }

  /** A soft thump as a title lands. */
  land() {
    if (!this.ctx || !this.on || !this.built) return;
    const c = this.ctx;
    const t = c.currentTime;
    const o = c.createOscillator();
    o.type = "sine";
    o.frequency.setValueAtTime(110, t);
    o.frequency.exponentialRampToValueAtTime(48, t + 0.25);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.22, t + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0005, t + 0.45);
    o.connect(g).connect(this.bus);
    const s = c.createGain();
    s.gain.value = 0.3;
    g.connect(s).connect(this.rev);
    o.start(t);
    o.stop(t + 0.5);
  }

  /* ---- the frame -------------------------------------------------------------- */

  /** Air through a band-pass sweeping up then down: an envelope flying past. */
  private whoosh(seconds: number, pan = 0, v = 0.12) {
    const c = this.ctx!;
    const t = c.currentTime;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    const bp = c.createBiquadFilter();
    bp.type = "bandpass";
    bp.Q.value = 1.4;
    bp.frequency.setValueAtTime(300, t);
    bp.frequency.exponentialRampToValueAtTime(2400, t + seconds * 0.45);
    bp.frequency.exponentialRampToValueAtTime(500, t + seconds);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(v / through(1600, 1.4), t + seconds * 0.4);
    g.gain.exponentialRampToValueAtTime(0.0001, t + seconds);
    const p = this.pan(pan);
    src.connect(bp).connect(g).connect(p).connect(this.bus);
    const s = c.createGain();
    s.gain.value = 0.5;
    p.connect(s).connect(this.rev);
    src.start(t, Math.random() * 1.5);
    src.stop(t + seconds + 0.05);
  }

  /** A message arriving: two soft notes. */
  private ping(ours = false, v = 0.05) {
    const [a, b] = (PINGS[this.mood] ?? PINGS.teal).slice(ours ? 0 : 2);
    this.bell(a, 0.15, v, 1.4);
    this.bell(b, 0.2, v * 0.8, 1.6, 0.11);
  }

  /** A small bird, high up: notes that each slide a little (from, to, how long, and the silence after it: Hz and ms). */
  private bird(notes: number[][], pan: number, v: number) {
    const c = this.ctx!;
    const o = c.createOscillator();
    const g = c.createGain();
    g.gain.value = 0;
    let t = c.currentTime + 0.01;
    o.frequency.value = notes[0][0];
    const from = t;
    for (const [a, z, ms, gap] of notes) {
      const d = ms / 1000;
      o.frequency.setValueAtTime(a, t);
      o.frequency.exponentialRampToValueAtTime(z, t + d);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(v, t + d * 0.25);
      g.gain.setValueAtTime(v, t + d * 0.6);
      g.gain.linearRampToValueAtTime(0, t + d);
      t += d + gap / 1000;
    }
    const p = this.pan(pan);
    o.connect(g).connect(p).connect(this.bus);
    const s = c.createGain();
    s.gain.value = 0.7;
    p.connect(s).connect(this.rev);
    o.start(from);
    o.stop(t + 0.05);
  }

  /** THE YEAR: its weather where it is, a bell for every month that has gone, and the birds when it is spring. (And the breeze of the last evening, at the second `T`.) */
  private year(y: number, fwd: boolean, moving: number, t: number, T: number) {
    const was = this.wasYear;
    this.wasYear = y;
    const on = (a: number, b: number, c: number, d: number) => smooth(range(y, a, b)) * (1 - smooth(range(y, c, d)));
    const heat = Math.max(on(-1.3, 0.2, 0.8, 1.2), on(3.7, 4.2, 4.6, 6));
    const green = on(0.95, 1.3, 1.7, 2);
    const rain = on(1.8, 2.15, 2.6, 2.95);
    const leaves = on(2.5, 2.85, 3.3, 3.75);
    const breeze = level(BREEZE, T);
    const live = 0.4 + 0.6 * Math.min(1, 1.8 * moving);
    if (this.seasons) {
      this.seasons.heat.gain.setTargetAtTime(0.32 * heat * live, t, 0.08);
      // (Petals are lighter than leaves.)
      this.seasons.leaves.gain.setTargetAtTime(Math.max(0.72 * leaves, 0.2 * breeze) * live, t, breeze ? 0.3 : 0.07);
      this.seasons.rain.gain.setTargetAtTime(0.6 * rain * live, t, 0.08);
      this.blown.pan.setTargetAtTime(breeze ? 0.1 : -0.8 + 1.6 * range(y, 2.55, 3.7), t, 0.1);
    }
    if (fwd && y > 0 && was < 4.02) {
      const month = Math.floor(3 * Math.min(4, y));
      if (month > 0 && month < 12 && month !== Math.floor(3 * was)) this.bell(MONTHS[month - 1], -0.36 + 0.06 * month, month % 3 ? 0.045 : 0.068, 1.9);
      // (The riroriro: when it is heard it is time to plant. And the tui, for the flowers.)
      if (was < 3.2 && y >= 3.2) this.bird([[4300, 4650, 70, 25], [4650, 4250, 80, 20], [4200, 4550, 75, 25], [4600, 4150, 85, 30], [4100, 4400, 80, 25], [4450, 3900, 150, 0]], -0.45, 0.045);
      if (was < 3.72 && y >= 3.72) this.bird([[2350, 2300, 60, 40], [3050, 3000, 70, 30], [2050, 1850, 190, 0]], 0.5, 0.045);
      if (was < 4 && y >= 4) ROUND.forEach((n, i) => this.bell(n, i ? 0.25 : -0.25, 0.06 - 0.015 * i, 3.4));
    }
    // (Its wind: a breath in the green; low and steady in the winter; a gust that takes the gold from the left to the right.)
    const [blow, f, pan] = [
      [0.09 * green, 640 + 240 * Math.sin(Math.PI * range(y, 0.95, 2)), 0.2],
      [0.11 * rain, 230, 0],
      [0.08 * leaves, 480 + 520 * Math.sin(Math.PI * range(y, 2.5, 3.75)), -0.7 + 1.4 * range(y, 2.55, 3.7)],
      [0.05 * breeze, 420 + 280 * breeze, 0.1],
    ].reduce((a, b) => (b[0] > a[0] ? b : a));
    return { blow: blow * live, f, pan };
  }

  /** A finger on glass: the pad of it, and the nail. */
  private tap() {
    this.click(330, 1.6, 0.16, 0.05, 0.1, 0, 0.3);
    this.click(1900, 2.2, 0.24, 0.018, 0.1, 0.004, 0.3);
  }

  /**
   * On the way in (`t`: seconds since it began; `left`: until the film's own nought): the other lamps come on, each with
   * its switch, and a wave of flaps goes over the empty board, from its left to its right.
   */
  before(t: number, left: number) {
    const was = this.wayT;
    this.wayT = t;
    if (!this.on || !this.built || t <= was || t - was > 0.5) return;
    const x = (left + BOARD_WAKES.from) / (BOARD_WAKES.from - BOARD_WAKES.to);
    this.flaps(x, t - was);
    const { from, to, count } = LAMPS_ON;
    for (let i = 0; i < count; i++) {
      const at = from + (i / (count - 1)) * (to - from);
      if (was >= at || t < at) continue;
      const side = (i % 2 ? 0.12 : -0.12) * (1 + i * 0.6);
      const far = 1 - 0.05 * i;
      this.click(290, 3, 0.36 * far, 0.06, side, 0, 0.9);
      this.click(1900, 8, 0.09 * far, 0.03, side, 0.012, 0.7);
    }
  }
  private wayT = 0;
  private flapsT = 0;

  /** The wave over the empty board, `x` of the way across it: light, and quick, a flap or two at a time, where it is. */
  private flaps(x: number, dt: number) {
    if (x <= 0 || x >= 1) return void (this.flapsT = 0);
    // (It comes in, and it goes out.)
    const v = Math.min(1, x * 5, (1 - x) * 4);
    this.flapsT += dt * 44;
    while (this.flapsT > 1) {
      this.flapsT -= 1;
      this.click(2700 + Math.random() * 2900, 8, (0.05 + 0.045 * Math.random()) * v, 0.015, -0.85 + 1.7 * x + (Math.random() - 0.5) * 0.24, Math.random() * 0.02, 0.35);
    }
  }

  /* ---- the frame -------------------------------------------------------------- */

  update(P: number, tally: Tally, dt: number) {
    const c = this.ctx;
    // (What isn't there yet comes as the film goes on: a bit a frame, what is dear not twice in a quarter of a second.)
    if (this.on && this.next) {
      const now = performance.now();
      const dear = this.next === "dear" && now - this.dearT > 250;
      if (dear) this.dearT = now;
      this.make(2, dear);
    }
    if (!c || !this.on || !this.built) {
      this.prevP = P;
      return;
    }
    this.soon.shift()?.();
    const t = c.currentTime;
    const prev = this.prevP < 0 ? P : this.prevP;
    this.prevP = P;
    const fwd = P > prev && P - prev < 0.5;
    const crossed = (x: number) => fwd && prev < x && P >= x;
    const inW = (a: number, b: number) => P > a && P < b;

    // The chord, per chapter; and as the year goes by, per season (then they follow one another quickly).
    const y = tally.year;
    const year = y > 0 && y < 4.4;
    const m = y > 0 && y < 4 ? YEAR[Math.floor(y)] : moodAt(P);
    if (m !== this.mood) {
      const mood = MOODS[m];
      const glide = m === "indigo" ? 0.05 : year ? 0.12 : 0.9;
      this.pad.forEach((v, i) => {
        const f = mtof(mood.notes[i]);
        v.a.frequency.setTargetAtTime(f, t, glide);
        v.b.frequency.setTargetAtTime(f * (i === 5 ? 2 : 1), t, glide);
      });
      this.sub.frequency.setTargetAtTime(mtof(mood.notes[0] - 12), t, glide);
      this.padF.frequency.setTargetAtTime(mood.cut, t, year ? 0.2 : 1.2);
      this.padF.Q.setTargetAtTime(mood.q ?? 0.7, t, 1.2);
      // The turn: everything stops, at once.
      const silent = m === "silence";
      this.padG.gain.setTargetAtTime(mood.vol * PAD, t, silent ? 0.03 : m === "indigo" ? 0.08 : year ? 0.25 : 1.4);
      this.subG.gain.setTargetAtTime(mood.sub * SUB, t, silent ? 0.03 : 1.5);
      this.mood = m;
      this.pulseAcc = 0;
      if (m === "open") this.theme(false, true);
      if (m === "you") this.theme(false, true);
      if (m === "home") this.theme(true, true);
    }
    const T = tally.t;
    const sun = m === "home" ? level(LAST_SUN, T) : 0;
    if (sun !== this.sun) this.sunlight((this.sun = sun));
    // How fast the film is running: its machines are heard as they move, and are quiet when it is held.
    const speed = this.prevT < 0 || dt <= 0 ? 0 : Math.min(2, Math.abs(T - this.prevT) / dt);
    this.prevT = T;
    this.pace += (speed - this.pace) * Math.min(1, dt * 9);
    const moving = Math.min(1, this.pace);
    const old = P < B.day;
    // (The wheel runs down once it is let go.)
    const running = (1 - range(P, B.handsOff, B.still)) ** 2;
    const silent = P >= B.handsOff && old;
    // THE SILENCE: the last lamp out, the room held still; nothing at all.
    const hush = P >= B.still && P < B.tremble;
    this.duck.gain.setTargetAtTime(hush ? 0 : 1, t, hush ? 0.05 : 0.02);
    // The room: the belts hum under the old way; the new one is nearly quiet, until its great door rolls back.
    const door = inW(...B.nDoor) ? moving : 0;
    this.hum.g.gain.setTargetAtTime(old ? 0.05 * running * (0.35 + 0.65 * moving) : 0.014 + 0.05 * door, t, 0.3);
    this.hum.bp.frequency.setTargetAtTime(old ? 74 + 30 * running : door ? 64 : 170, t, 0.5);
    // The board: its flaps, as many as are turning.
    const act = tally.rustle;
    this.roll.bp.frequency.setTargetAtTime(2100 + 1500 * act, t, 0.08);
    this.roll.g.gain.setTargetAtTime(act * 0.13, t, 0.04);
    if (act > 0.01 && Math.random() < dt * 60 * act) this.click(2400 + Math.random() * 3200, 7, 0.04 + 0.05 * act, 0.018, (Math.random() - 0.5) * 1.5, 0, 0.35);

    // The wheel's ratchet, tooth by tooth.
    const tooth = Math.floor(teeth(T));
    if (tooth !== this.tooth) {
      if (old && Math.abs(tooth - this.tooth) < 12 && t - this.toothT > 0.07) {
        this.toothT = t;
        const near = P > 12.9 && P < B.still ? 1 : 0.32;
        this.click(tooth % 4 ? 760 : 520, 7, 0.07 * near, 0.03, 0.1, 0, 0.4);
      }
      this.tooth = tooth;
    }
    if (inW(12.8, B.handsOff)) {
      this.heartAcc += Math.min(dt, 0.1) * 0.6;
      if (this.heartAcc >= 1) {
        this.heartAcc -= 1;
        this.heartbeat(0.08);
      }
    } else if (P >= 18 && P < 27.6 && !year) {
      // The new line's rhythm: clear, and unhurried.
      this.pulseAcc += Math.min(dt, 0.1) * 1.15;
      if (this.pulseAcc >= 1) {
        this.pulseAcc -= 1;
        this.pulseN++;
        const root = MOODS[this.mood]?.notes[0] ?? 38;
        this.bell(root + [24, 31, 36, 31][this.pulseN % 4], this.pulseN % 2 ? -0.24 : 0.24, 0.016, 1.3);
      }
    }

    // The storm: a wind that goes round the room, and china on china in it; thickest as they are laid.
    const up = range(P, B.tremble, B.storm) * (1 - range(P, B.calm, B.laid));
    const down = range(P, B.day, B.day + 0.2) * (1 - range(P, B.calm, B.laid));
    const w = this.year(y, fwd, moving, t, T);
    this.wind.g.gain.setTargetAtTime(0.13 * up * (0.4 + 0.6 * moving) + w.blow, t, up ? 0.25 : 0.12);
    this.wind.bp.frequency.setTargetAtTime(w.blow ? w.f : 320 + 420 * up + 260 * down + 90 * Math.sin(t * 1.7), t, 0.2);
    this.windPan.pan.setTargetAtTime(w.blow ? w.pan : Math.sin(t * 1.1) * 0.8 * up, t, 0.15);
    const clay = (up * 10 + down * 26) * moving;
    if (clay > 0 && Math.random() < dt * clay) this.clink(620 + Math.random() * 1500, (0.03 + 0.04 * down) * (0.5 + Math.random()), (Math.random() - 0.5) * 1.8, 0, 0.6, 0.8);
    // The rise before the day: it climbs as they do, whatever the pace, and stops as day breaks.
    const k = inW(B.rise, B.day) ? range(P, B.rise, B.day) : 0;
    const v = k * k * (0.3 + 0.7 * moving);
    this.air.g.gain.setTargetAtTime(0.2 * v, t, k ? 0.12 : 0.04);
    this.air.bp.frequency.setTargetAtTime(200 * Math.pow(30, k), t, 0.08);
    this.climb.g.gain.setTargetAtTime(0.045 * v, t, k ? 0.12 : 0.03);
    this.climb.o.frequency.setTargetAtTime(110 * Math.pow(8, k), t, 0.08);
    this.climb.lp.frequency.setTargetAtTime(400 * Math.pow(12, k), t, 0.08);
    // The night's email, one tile on another.
    const mail = tally.unread;
    if (fwd && mail > this.lastMail && t - this.mailT > 0.035) {
      this.mailT = t;
      this.clink(1050 + Math.random() * 500, 0.055 + 0.03 * Math.random(), (Math.random() - 0.5) * 0.4, 0, 0.35, 0.5);
    }
    this.lastMail = mail;

    // What just happened to the film's customers.
    this.secT += dt;
    if (this.secT > 1) {
      this.secT = 0;
      this.lostThisSec = 0;
      this.bellsThisSec = 0;
    }
    for (const e of tally.beats) {
      if (e.type === "lost" && !silent) {
        if (this.lostThisSec < 7 && t - this.lastLost > 0.05) {
          this.lostThisSec++;
          this.lastLost = t;
          this.fallTone(e.pan);
          // China on stone, when it gets there.
          this.clink(780 + Math.random() * 520, 0.06 + 0.04 * Math.random(), e.pan, 0.55 + Math.random() * 0.2, 0.7);
        }
      } else if (e.type === "kept") {
        if (this.bellsThisSec < 4 && !year) {
          this.bellsThisSec++;
          const root = MOODS[this.mood]?.notes[0] ?? 41;
          const note = root + 36 + PENTA[Math.floor(Math.random() * PENTA.length)] + (Math.random() < 0.3 ? 12 : 0);
          this.bell(note, e.pan, 0.036);
        }
      } else if (e.type === "second") {
        // The slow page counts: dry, and at three, when the first of them turns away, a little lower.
        if (e.n) this.click(e.n < 3 ? 2700 : 2100, 11, 0.1, 0.035, e.pan, 0, 0.4);
      } else if (e.type === "name") {
        // A tile of the line has come round: a touch of china, farther off with every one.
        this.clink(1180 + 60 * ((e.n! * 5) % 7), 0.13 - 0.005 * e.n!, e.pan, 0, 0.45 + 0.03 * e.n!, 0.7);
      } else if (e.type === "undo") {
        this.unstamp(!e.n, e.pan);
      } else if (e.type === "minute") {
        // One flap of the clock on the wall.
        this.click(1700, 5, 0.05, 0.03, e.pan, 0, 0.55);
        this.click(640, 4, 0.05, 0.03, e.pan, 0.02, 0.5);
      }
    }

    /* the old way */
    if (crossed(B.tap)) this.tap();
    // The shutter sticks: it jerks, and its slats knock. Then it goes up, slat after slat, quicker and quicker, and stops against its box.
    if (crossed(B.stuck)) {
      this.clang(148, 0.13, 0.35, 0.2);
      for (let i = 0; i < 4; i++) this.click(720 - i * 60, 3, 0.16 - i * 0.03, 0.035, 0.2, 0.012 + i * 0.045, 0.5);
    }
    if (crossed(B.open)) {
      this.clang(170, 0.07, 0.6, 0.2);
      this.click(690, 2, 0.24, 0.05, 0.2, 0, 0.4);
      for (let i = 0; i < 15; i++) this.click(560 + i * 45, 2.4, 0.13, 0.03, 0.2, 0.66 * (i / 15) ** 0.7, 0.45);
    }
    if (crossed(B.up)) {
      this.clang(120, 0.16, 0.4, 0.2);
      this.click(160, 1.3, 0.3, 0.09, 0.2, 0, 0.5);
    }
    if (crossed(B.land)) {
      this.click(240, 2, 0.3, 0.09, 0.1, 0, 0.4);
      this.clink(860, 0.2, 0.1, 0, 0.5);
    }
    if (crossed(B.out)) this.whoosh(0.7, 0.2, 0.05);
    // The presses: a blow, and the iron going back up.
    B.stamp.forEach((s, i) => {
      if (!crossed(s)) return;
      this.stamp(-0.15 + i * 0.15);
    });
    for (const [a, z] of B.move) {
      if (crossed(a)) this.whoosh(0.8, 0.1, 0.05);
      if (crossed(z)) this.clink(980, 0.08, 0.2, 0, 0.45, 0.7);
    }
    if (crossed(B.paid)) this.stamp(0.1, 1.3);
    if (crossed(B.fall[0])) this.fallTone(0.2, true);
    if (crossed(B.fall[1])) {
      // (Sam's: it comes down on the others, turns over, and lies.)
      this.click(200, 1.5, 0.22, 0.1, 0.15, 0, 0.6);
      this.clink(690, 0.26, 0.15, 0, 0.8);
      for (let i = 0; i < 7; i++) this.clink(760 + Math.random() * 700, 0.12 - i * 0.013, 0.2, 0.07 + i * 0.075 + Math.random() * 0.03, 0.7, 0.8);
    }

    // The clock: through the night, faster as the hours fly; 3am.
    const night = inW(...B.night) || inW(...B.nNight);
    if (night || inW(4.9, 7.2)) {
      this.tickAcc += dt * (1 + 9 * moving * (night ? 1 : 0.2));
      while (this.tickAcc > 1) {
        this.tickAcc -= 1;
        this.tickN++;
        this.click(this.tickN % 2 ? 3200 : 2500, 9, 0.08, 0.03, -0.2, 0, 0.35);
      }
    }

    /* the turn */
    if (crossed(B.handsOff)) this.theme(false, true);
    // (One more email, and one more: far off, and left. The last of them comes down on a pile that nobody is at.)
    B.oneMore.forEach((x, i) => crossed(x) && this.clink(1050 + 110 * (i % 3), 0.075, -0.7, 0, 0.9, 0.7));
    for (let i = 0; i < 12; i++)
      if (crossed(B.lampsOut[0] + Math.pow(i / 11, 0.9) * (B.lampsOut[1] - B.lampsOut[0]))) {
        this.click(320, 3, 0.34, 0.05, i % 2 ? 0.5 : -0.5, 0, 0.8);
        this.click(2100, 8, 0.1, 0.03, i % 2 ? 0.5 : -0.5, 0.01, 0.6);
      }
    if (crossed(B.day)) {
      this.hit();
      this.theme(true);
    }
    if (crossed(B.laid)) {
      this.bell(74, 0, 0.1, 4);
      this.bell(81, -0.3, 0.07, 4);
      this.bell(86, 0.3, 0.05, 4);
    }

    /* the new way */
    for (const k of [B.nTap, B.nPick, ...B.nStamp, B.nBooked]) if (crossed(k)) this.tap();
    for (const k of [B.nSent, ...B.nFill]) if (crossed(k)) this.whoosh(0.7, 0.2, 0.035);
    if (crossed(B.nReply)) this.ping(true, 0.06);
    if (crossed(B.nAsk)) this.ping(false, 0.055);
    if (crossed(B.nAnswer)) this.ping(true, 0.05);
    if (crossed(B.nStamp[2])) this.ping(true, 0.07);
    if (crossed(B.nReview)) this.ping(false, 0.055);
    B.nStars.forEach((s, i) => crossed(s) && this.bell(STARS[i], 0.2, 0.06, 1.8));
    if (crossed(B.nThanks) || crossed(B.nRemind)) this.ping(true, 0.05);
    // The lamp clicks off, and the door rolls back.
    if (crossed(B.nLamp)) {
      this.click(3000, 3, 0.25, 0.02);
      this.click(1800, 3, 0.18, 0.03, 0, 0.05);
      this.bell(86, 0, 0.05, 4.2, 0.2);
    }
    // The end: it all settles.
    this.master.gain.setTargetAtTime(this.on ? 0.9 * (1 - 0.6 * range(P, 28.0, 29.2)) : 0, t, 0.5);
  }
}
