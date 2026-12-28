# NOT RUN YET (29 Dec 2026, 01:10). The echo in pieces, made while the start screen's lamp turns. Run it from C:/Nerodyn/wt/story, then: npx tsc --noEmit, film-units, film-sound, door.
W = "C:/Nerodyn/wt/story/components/story/"
def edit(path, pairs):
    s = open(W + path, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (path, s.count(a), a[:80])
        s = s.replace(a, b)
    open(W + path, "w", encoding="utf-8", newline="\n").write(s)

edit("film/audio.ts", [
    ('''/** The rate most loudspeakers run at, and how long the room rings. */
const RATE = 48000;
const RINGS = 4.6;
''', '''/** The rate most loudspeakers run at. */
const RATE = 48000;
/**
 * How long the room rings (until a thousandth is left), how much of that is played (the rest is under everything), and in
 * how many pieces: a browser takes an echo in at one go, 40 ms for the whole of it here, five times that on a slow machine.
 */
const RINGS = 4.6;
const HEARD = 3.1;
const PIECES = 2;
'''),
    ('''    this.room = [0, 1].map(() => new Float32Array(Math.floor(rate * RINGS)));
''', '''    this.room = [0, 1].map(() => new Float32Array(Math.floor((rate * HEARD) / PIECES) * PIECES));
'''),
    ('''    for (const [ch, d] of this.room.entries()) {
      let lp = 0;
''', '''    let power = 0;
    for (const [ch, d] of this.room.entries()) {
      let lp = 0;
'''),
    ('''        d[i] = lp * Math.exp(-t * (6.9 / RINGS)) * (t < 0.012 ? t / 0.012 : 1) * 0.9;
''', '''        d[i] = lp * Math.exp(-t * (6.9 / RINGS)) * (t < 0.012 ? t / 0.012 : 1) * 0.9 * Math.min(1, (d.length - i) / (rate * 0.4));
'''),
    ('''        if (at < d.length) d[at] += (0.5 - k * 0.06) * (Math.random() > 0.5 ? 1 : -1);
      }
    }
  }
''', '''        if (at < d.length) d[at] += (0.5 - k * 0.06) * (Math.random() > 0.5 ? 1 : -1);
      }
      for (const x of d) power += x * x;
      yield;
    }
    // As loud as the browser itself would make it (the Web Audio standard's own rule for an echo), were it handed over whole.
    const scale = (0.00125892541 * (44100 / rate)) / Math.sqrt(power / (2 * rate * RINGS));
    for (const d of this.room) for (let i = 0; i < d.length; i++) d[i] *= scale;
  }
'''),
    ('''  private rev!: GainNode;
  private noise!: AudioBuffer;
''', '''  private rev!: GainNode;
  /** The echo comes out here; and what of it the browser has not been given yet. */
  private revOut!: GainNode;
  private pieces: { data: Float32Array[]; from: number }[] = [];
  private noise!: AudioBuffer;
'''),
    ('''    return !!this.ctx || (this.airs ??= new Air()).some(ms);
  }
''', '''    return !!this.ctx || (this.airs ??= new Air()).some(ms);
  }

  /** The next piece of the room's echo, which holds the page up for a frame. False if there was none left to give. */
  echo(): boolean {
    const c = this.ctx;
    const piece = this.pieces.shift();
    if (!c || !piece) return false;
    const conv = c.createConvolver();
    conv.normalize = false;
    conv.buffer = this.buffer(piece.data);
    conv.connect(this.revOut);
    if (!piece.from) this.rev.connect(conv);
    else {
      const later = c.createDelay(HEARD);
      later.delayTime.value = piece.from;
      this.rev.connect(later).connect(conv);
    }
    return true;
  }

  private buffer(d: Float32Array[]) {
    const b = this.ctx!.createBuffer(d.length, d[0].length, this.ctx!.sampleRate);
    d.forEach((x, ch) => b.getChannelData(ch).set(x));
    return b;
  }
'''),
    ('''    const buffer = (d: Float32Array[]) => {
      const b = c.createBuffer(d.length, d[0].length, c.sampleRate);
      d.forEach((x, ch) => b.getChannelData(ch).set(x));
      return b;
    };
''', ''''''),
    ('''    // The room.
    const conv = c.createConvolver();
    conv.buffer = buffer(made.room);
    this.rev = c.createGain();
    this.rev.gain.value = 1;
    const revOut = c.createGain();
    revOut.gain.value = 0.55;
    this.rev.connect(conv).connect(revOut).connect(this.duck);
    // Noise, for everything that hisses, rolls and clicks.
    this.noise = buffer([made.noise]);
''', '''    // The room. (Its echo comes piece by piece: `echo`, behind the door or as soon as the sound is on.)
    this.rev = c.createGain();
    this.rev.gain.value = 1;
    this.revOut = c.createGain();
    this.revOut.gain.value = 0.55;
    this.revOut.connect(this.duck);
    const n = made.room[0].length / PIECES;
    this.pieces = Array.from({ length: PIECES }, (_, k) => ({ data: made.room.map((d) => d.subarray(k * n, (k + 1) * n)), from: (k * n) / made.rate }));
    // Noise, for everything that hisses, rolls and clicks.
    this.noise = this.buffer([made.noise]);
'''),
    ('''    if (!this.ctx || !this.on || t <= was || t - was > 0.5) return;
''', '''    if (!this.ctx || !this.on || t <= was || t - was > 0.5) return;
    this.echo();
'''),
    ('''    const t = c.currentTime;
    const prev = this.prevP < 0 ? P : this.prevP;
''', '''    this.echo();
    const t = c.currentTime;
    const prev = this.prevP < 0 ? P : this.prevP;
'''),
])

s = open(W + "store.ts", encoding="utf-8", newline="").read().replace("\r\n", "\n")
a = s.index("/**\n * Behind the door. The first context of a page opens")
s = s[:a] + '''/**
 * Behind the door. The first context of a page opens the way to the loudspeaker, and some browsers hold the page up
 * for it, a quarter of a second or more: right in the click that starts the film. A blink of silence, loaded and never
 * played, opens it beforehand and beside the page.
 */
export async function openAudio(): Promise<void> {
  try {
    if (audio.ctx) return;
    const hush = new Audio(`data:audio/wav;base64,UklGRmQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YUAAAACA${"gICA".repeat(21)}`);
    hush.preload = "auto";
    await new Promise<void>((done) => {
      hush.oncanplaythrough = hush.onerror = () => done();
      setTimeout(done, 900);
      hush.load();
    });
  } catch {
    /* then the context opens it itself */
  }
}
/** ...and then the context, which stays asleep until a click wants it. (To make it takes a frame or two.) */
export function sleepingAudio(): AudioContext | null {
  try {
    const ctx = context();
    void ctx?.suspend().catch(() => {});
    return ctx;
  } catch {
    return null;
  }
}
'''
open(W + "store.ts", "w", encoding="utf-8", newline="\n").write(s)

edit("film/run.ts", [
    ('import { audio, cmd, events, film, readyAudio } from "../store";', 'import { audio, cmd, events, film, openAudio, sleepingAudio } from "../store";'),
    ('''going: false, hand, freeze: FREEZE });
      return;
''', '''going: false, hand, freeze: FREEZE });
      if (heavy.length && !late() && player.still) {
        const t0 = performance.now();
        while (heavy.length && performance.now() - t0 < 30) heavy.shift()!();
      }
      return;
'''),
    ('''    void readyAudio().then((ctx) => ctx && idle(() => late() || score.attach(ctx)));
''', '''    // (What can't be cut fine takes a frame or more, on a slow machine many: it waits for the moment at which the lamp
    // turns, when nothing moves on the screen and nobody sees that it was held.)
    void openAudio().then(() => {
      const attach = () => audio.ctx && score.attach(audio.ctx);
      const echo = () => score.echo() && heavy.unshift(echo);
      heavy = [sleepingAudio, attach, echo];
    });
'''),
    ('''  let way: number | null = null;
''', '''  let way: number | null = null;
  /** What of the sound's making holds the page up, and is still to be done behind the door. */
  let heavy: (() => unknown)[] = [];
'''),
])
edit("film/sway.ts", [
    ('''  private t = 0;
  private rest = 0;
''', '''  /** It has just turned round: for a moment it stands. */
  turned = false;
  private t = 0;
  private rest = 0;
'''),
    ('''    if (this.end) return this.straight(dt);
''', '''    if (this.end) return this.straight(dt);
    const was = this.v;
'''),
    ('''        this.v = 0;
      }
    }
    return this.a;
''', '''        this.v = 0;
      }
    }
    this.turned = was * this.v <= 0;
    return this.a;
'''),
])
edit("film/player.ts", [
    ('''  private door: Door | null = null;
''', '''  private door: Door | null = null;
  /** Nothing moves on the start screen just now: its lamp is turning, or there is none that swings. */
  get still() {
    return !this.door?.ready || this.door.sway.turned;
  }
'''),
])
print("ok")
