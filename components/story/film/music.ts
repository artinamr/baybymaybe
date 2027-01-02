import type { Inst, Way } from "./band";
import { HOURS, LAMPS_ON, BOARD_WAKES, SECONDS as S } from "./script";

/**
 * THE SCORE of "The quiet leak", written down (docs/STORY-SOUND.md reads it out). Who plays it: band.ts. When: audio.ts.
 *
 * By night the reader turns the music: every note stands at a second of the film, and sounds as that is passed. By day it
 * plays by itself: beat after beat, a second each, and the film only says which part of it. Sam's four notes are in all of
 * it: D F A E by night, which does not come home; D F# A D by day, which does.
 */

/** A note, or a thing: at a second of film (or a beat of its bar), what is played, how strongly, and how. */
export type Note = Way & {
  t: number;
  /** An instrument (then `n` is its note), or one of the recordings by its own name. */
  what: string;
  n: number | null;
  v: number;
  /** Of these no two come closer than so many seconds, however fast the film runs: the later one is left out. */
  gap?: readonly [string, number];
  /** How much of it is heard when the film runs backwards (an instrument: half of it; a thing: nothing). */
  back?: number;
  /** It comes so many seconds later. */
  late?: number;
};

/** What is bowed or blown, or goes round for ever: how strong it is at each second of film. */
export type Held = Way & {
  what: string;
  n: number | null;
  curve: [number, number][];
  /** How much of it stays when the film stands (nothing, unless it says so). */
  stays?: number;
  /** How quickly it follows its curve down (seconds). */
  drop?: number;
  /** By how many half-tones its note is bent at each second. */
  bend?: [number, number][];
  /** Its curve goes by the months of the year in the tree, not by seconds. */
  year?: boolean;
  /** It comes and goes by itself like waves: every so many seconds, by so much of it (0..1). */
  waves?: readonly [every: number, by: number];
};

/* What the picture does at seconds that script.ts doesn't name. */
/** Sam's tile, on its edge on the heap since 65.2, tips back from 65.8 on: here it touches the one behind it, and once more by a hair. */
export const TIPS = [66.2, 66.37] as const;
/** The light through the roof turns from the moon's to the day's, and goes out again with the evening (seconds of film: from, there; from, gone). */
export const MORNING = [40.4, 42.4, 57.6, 61.4] as const;
/** By day a hand is laid on something four times: on Aroha's card, on the button that sends the quote, on the laptop as it shuts, on the lamp (`nLamp`). */
export const TOUCHES = { card: 118.0, button: 125.55, lid: 147.1 } as const;
/** An enquiry comes in when everybody has gone, and is answered: its words come up from 153.2 on, and are all there at 154.6. Two keys. */
export const LATE = [153.3, 154.1] as const;

const STEPS: Record<string, number> = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
/** A note's number, from its name: C4 is 60. */
export function number(name: string): number {
  return STEPS[name[0]] + (name[1] === "#" ? 1 : name[1] === "b" ? -1 : 0) + 12 * (Number(name.slice(-1)) + 1);
}

/** One after another from `t` on, `step` apart: names; two together with a +; a dot is a rest; ! is stronger, - softer. */
export function line(what: Inst, t: number, step: number, notes: string, v: number, way: Partial<Note> = {}): Note[] {
  return notes.split(" ").flatMap((s, i) =>
    s === "."
      ? []
      : s.split("+").map((one) => ({ what, much: 4, ...way, t: t + i * step, n: number(one.replace(/[!-]/, "")), v: v * (one.endsWith("!") ? 1.3 : one.endsWith("-") ? 0.72 : 1) }))
  );
}
/** China that rings at a note: the one of the cups and saucers that is nearest to it, and how much faster it is played. */
export const china = (note: number): [clip: string, rate: number] => {
  const [k, own] = [[1, 95.34], [5, 94.3], [6, 90.66], [7, 90.66], [4, 100.6]].reduce((a, b) => (Math.abs(b[1] - note) < Math.abs(a[1] - note) ? b : a));
  return [`china${k}`, Math.pow(2, (note - own) / 12)];
};
const thing = (what: string, t: number, v: number, way: Partial<Note> = {}): Note => ({ what, n: null, much: 5, ...way, t, v });
const bow = (what: Inst, note: string, curve: Held["curve"], way: Partial<Held> = {}): Held => ({ what, n: number(note), ...way, curve });
const goes = (what: string, curve: Held["curve"], way: Partial<Held> = {}): Held => ({ what, n: null, ...way, curve });

/** The same numbers every time: how a hand is never quite the same. */
let seed = 20;
const rnd = () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
};

/* ================================================================================================================
 * THE FILM'S OWN NOTES: every one of them at its second.
 * ============================================================================================================== */

/** The wheel goes round in 6.68 s: its figure has four notes to half a turn, its ratchet two teeth to each of them. */
const EIGHTH = Math.PI / (4 * 0.94);
const TOOTH = EIGHTH / 2;
const FIRST = 0.28;

/** The white half has few things in it, and each of them softly; all together so many times stronger, it stands beside the night, and not behind it. */
const LIFT = 1.18;
/** THE FADERS, scene by scene: from this second of film on, all that stands below is so many times as strong as it is written. */
const FADERS: [number, number][] = [[-9, 0.76], [0, 0.82], [16.1, 0.8], [25.4, 0.66], [26.6, 0.8], [33.5, 0.64], [44, 0.92], [58, 0.92], [68, 0.96], [81, 0.8], [85.8, 1], [98, LIFT]];
const fader = (t: number) => FADERS.reduce((a, [from, by]) => (t >= from ? by : a), 1);

const film: Note[] = [];
const held: Held[] = [];
const add = (...n: (Note | Note[])[]) => void film.push(...n.flat());
const under = (...h: Held[]) => void held.push(...h.map((x) => (x.year ? x : { ...x, curve: x.curve.map(([t, v]): [number, number] => [t, v * fader(t)]) })));

/** Half a turn of the wheel: a low note, and three over it; the harp an octave higher, as faint as a music box's own echo. */
function turn(t: number, notes: string, v: number, harp = 0) {
  const [low, ...rest] = notes.split(" ");
  add(line("piano", t, 1, low, v, { hold: 4 * EIGHTH, out: 1, gap: ["low", 0.12] }));
  // (Each lets go as the next one comes: the hall still has it.)
  add(line("piano", t + EIGHTH, EIGHTH, rest.join(" "), v * 0.6, { hold: EIGHTH + 0.04, out: 0.5, much: 3, gap: ["figure", 0.09] }));
  if (harp) add(line("harp", t + EIGHTH + 0.012, EIGHTH, rest.map((n) => n.replace(/\d/, (d) => String(+d + 1))).join(" "), v * harp, { hold: EIGHTH + 0.1, out: 0.6, much: 2, gap: ["harp", 0.09] }));
}

/* ---- the way in: a lamp and a note, eleven times; a wave of flaps -------------------------------------------- */
{
  const { from, to, count } = LAMPS_ON;
  "D3 A3 D4 E4 F4 A4 C5 D5 F5 A5 D6".split(" ").forEach((note, i) => {
    const t = -4 + from + (i / (count - 1)) * (to - from);
    const side = (i % 2 ? 0.12 : -0.12) * (1 + i * 0.6);
    add(thing(`switch${1 + (i % 4)}`, t, 0.62 - 0.03 * i, { pan: side, rate: 1 + 0.03 * (i % 3) }));
    add(line("harp", t + 0.02, 1, note, 0.3 - 0.008 * i, { much: 3 }));
  });
  const n = 44;
  for (let k = 0; k < n; k++) {
    const x = k / (n - 1);
    const v = Math.min(1, 0.2 + x * 5, 0.2 + (1 - x) * 4);
    add(thing(`flap${1 + (k % 3)}`, -BOARD_WAKES.from + x * (BOARD_WAKES.from - BOARD_WAKES.to) + 0.02 * rnd(), (0.14 + 0.12 * rnd()) * v, { pan: -0.8 + 1.6 * x + 0.2 * (rnd() - 0.5), rate: 0.85 + 0.35 * rnd(), much: 1 }));
  }
}

/* ---- the hall and its machine: a breath that is always there; the belts; the ratchet, tooth by tooth ---------- */
under(goes("room", [[-3.6, 0], [-1.5, 0.11], [81, 0.1], [84.4, 0.03], [84.6, 0], [90.9, 0], [96, 0.05], [150, 0.05], [156, 0.06], [160, 0.05]], { on: "hum", stays: 1 }));
under(goes("belt", [[-1.5, 0], [0.5, 0.07], [66, 0.07], [70, 0.1], [81, 0.1], [83.6, 0.02], [84.5, 0]], { on: "hum" }));
under(goes("crank", [[66.5, 0], [69, 0.1], [81, 0.1], [83.4, 0]], { on: "hum" }));
for (let k = 0; FIRST + k * TOOTH < S.handsOff + 1.2; k++) {
  const s = FIRST + k * TOOTH;
  // (Once it is let go it runs down as the wheel does: its last tooth comes two and a half seconds after the hand.)
  const t = s < S.handsOff ? s : S.handsOff + (S.still - S.handsOff) * (1 - Math.cbrt(1 - (3 * (s - S.handsOff)) / (S.still - S.handsOff)));
  // (For the lost tile it holds its breath.)
  if (t > TIPS[0] - 0.35 && t < TIPS[1] + 0.35) continue;
  const near = 0.1 + 0.2 * Math.min(1, Math.max(0, (t - 66) / 4));
  add(thing(`tooth${1 + (k % 3)}`, t, (k % 4 ? 0.7 : 1) * near, { pan: 0.1, rate: k % 4 ? 1.04 : 0.94, much: 2, gap: ["tooth", 0.07], back: 0.8 }));
}

/* ---- one business: the wheel's figure, and Sam's four notes far away in the hall ------------------------------ */
{
  const bar = (k: number) => 0.2 + 4 * EIGHTH * k;
  turn(bar(0), "D2 A2 F3 E3", 0.62);
  turn(bar(1), "C2 A2 E3 F3", 0.56, 0.24);
  turn(bar(2), "Bb1 A2 F3 E3", 0.6, 0.26);
  turn(bar(3), "A1 E2 D3 C#3", 0.56, 0.24);
  turn(bar(4), "D2 A2 F3 E3", 0.58, 0.2);
  under(bow("bass", "D2", [[-2.6, 0], [-1, 0.12], [0.8, 0.25], [2.8, 0.2], [3.5, 0]]));
  under(bow("bass", "C2", [[3.4, 0], [4.2, 0.26], [6.2, 0.2], [6.9, 0]]));
  under(bow("bass", "Bb1", [[6.8, 0], [7.6, 0.3], [9.4, 0.24], [10.2, 0]]));
  under(bow("bass", "A1", [[10.1, 0], [11, 0.28], [12.8, 0.22], [13.5, 0]]));
  under(bow("bass", "D2", [[13.5, 0], [14.2, 0.25], [15.8, 0.2], [16.2, 0]]));
  add(line("piano", bar(1) + 2 * EIGHTH, EIGHTH, "D5 F5 A5! E5", 0.52, { on: "far", much: 6 }));
  under(bow("clarinet", "F4", [[6.9, 0], [7.8, 0.17], [9.3, 0.15], [10.2, 0]]));
  under(bow("clarinet", "E4", [[10.1, 0], [11, 0.18], [12.7, 0.13], [13.5, 0]]));
}

/* ---- the slow page: the figure sticks on its last note; the seconds are counted; two notes that can't be borne --- */
add(thing("tap", S.tap, 0.6, { pan: 0.1 }));
{
  const grow: [number, number][] = [[16.2, 0], [17.4, 0.05], [20.2, 0.12], [23, 0.21], [25.2, 0.33], [25.48, 0.35], [25.5, 0]];
  under(bow("viola", "E4", grow, { drop: 0.02 }));
  under(bow("viola", "F4", [[17.2, 0], ...grow.slice(2)], { drop: 0.02 }));
  under(bow("violin", "E5", [[21.6, 0], [23.4, 0.05], [25.48, 0.17], [25.5, 0]], { drop: 0.02 }));
  under(bow("violin", "F5", [[22.2, 0], [23.8, 0.05], [25.48, 0.17], [25.5, 0]], { drop: 0.02 }));
  // (From three on, as they begin to go, each second is heavier.)
  for (let n = 3; n <= 9; n++) {
    // (With its octave: a small loudspeaker has nothing of the low one.)
    add(line("pizz", S.tap + n, 1, "D2", 0.18 + 0.04 * n, { gap: ["pulse", 0.15] }), line("pizz", S.tap + n, 1, "D3", 0.11 + 0.025 * n, { much: 3, gap: ["pulse2", 0.15] }));
    add(thing("timp", S.tap + n, 0.04 + 0.03 * n, { on: "drum", back: 0.5, gap: ["timp", 0.15] }));
  }
}
/** Fifty-three of them go over the edge: down through D minor in thirds, a note each. */
export const FALLS = (() => {
  const scale = [0, 2, 3, 5, 7, 8, 10];
  const at = (k: number) => 38 + 12 * Math.floor(k / 7) + scale[((k % 7) + 7) % 7];
  const out: number[] = [];
  for (let k = 27; out.length < 52; k--) out.push(at(k), at(k - 2));
  return [...out, 38];
})();
// (The shutter jams, rattles up, and bangs as it gets to the top.)
add(thing("stuck", S.stuck, 1.8, { pan: 0.2, much: 8 }), thing("slats", S.open, 2, { pan: 0.2, rate: 1.4, much: 8 }), thing("stuck", S.up, 1.4, { pan: 0.2, rate: 0.72, much: 8 }), thing("drum", S.up, 0.5, { on: "drum" }));
{
  // It goes on.
  const t = S.up + 0.37;
  turn(t, "Bb1 A2 F3 E3", 0.6, 0.26);
  turn(t + 4 * EIGHTH, "A1 E2 D3 C#3", 0.56, 0.24);
  under(bow("cello", "D3", [[t, 0], [t + 1, 0.15], [t + 2.6, 0.13], [t + 3.4, 0]]));
  under(bow("cello", "F3", [[t, 0], [t + 1.2, 0.13], [t + 2.6, 0.12], [t + 3.4, 0]]));
  under(bow("cello", "A2", [[t + 3.3, 0], [t + 4.3, 0.16], [t + 6, 0.15], [t + 6.8, 0]]));
  under(bow("cello", "E3", [[t + 3.3, 0], [t + 4.5, 0.14], [t + 6, 0.14], [t + 6.8, 0]]));
  under(bow("bass", "A1", [[t + 3.3, 0], [t + 4.2, 0.2], [t + 6, 0.17], [t + 6.7, 0]]));
}

/* ---- the in-tray: a voice more, and a voice more, on top of Sam's note; the clock; a thin cold morning ---------- */
add(thing("stone2", S.land, 0.7, { pan: 0.1 }), thing("china2", S.land + 0.012, 0.4, { pan: 0.1 }), thing("drum", S.land, 0.45, { on: "drum" }));
add(line("piano", S.land, 1, "D2!+D3", 0.5, { much: 6 }));
under(bow("bass", "D2", [[33.7, 0], [34.6, 0.16], [37.2, 0.26], [38.3, 0.18], [39.1, 0]]));
(
  [
    ["cello", "A2", 34.3], ["cello", "D3", 34.6], ["cello", "F3", 34.9], ["viola", "A3", 35.15], ["viola", "D4", 35.4], ["viola", "E4", 35.65],
    ["viola", "F4", 35.9], ["viola", "G4", 36.15], ["violin", "Bb4", 36.4], ["violin", "C5", 36.65], ["violin", "E5", 36.9], ["violin", "A5", 37.1],
  ] as [Inst, string, number][]
).forEach(([who, note, t], i) => under(bow(who, note, [[t - 0.25, 0], [t + 0.5, 0.13], [37.7, 0.24], [38.2, 0.14], [39.1 - 0.06 * (12 - i), 0]])));
{
  // The clock on the wall flies through the night: a tick for each half hour of it.
  let k = 0;
  for (let i = 0; i < HOURS.length - 1; i++) {
    const [[a, m], [b, n]] = [HOURS[i], HOURS[i + 1]];
    if (a < S.night[0] || b > S.night[1] || n <= m) continue;
    for (let h = Math.ceil(m / 30) * 30; h < n; h += 30) add(thing(`tick${1 + (k++ % 2)}`, a + ((h - m) / (n - m)) * (b - a), 0.34, { pan: -0.2, gap: ["tick", 0.05], much: 3 }));
  }
  for (let t = 28.6; t < S.night[0]; t++) add(thing(`tick${1 + (k++ % 2)}`, t, 0.16, { pan: -0.2, gap: ["tick", 0.2], much: 2 }));
}
under(bow("violin", "A5", [[38.3, 0], [39.3, 0.13], [41.2, 0.11], [42.3, 0]]));
under(bow("violin", "E6", [[38.6, 0], [39.6, 0.08], [41.2, 0.07], [42.3, 0]]));
add(line("piano", 39.26, 1, "E5", 0.5, { on: "far", much: 6 }));
/** Eleven go off the top of the pile: a run down, all at once. */
export const SLIDE = "A4 G4 F4 E4 D4 C4 Bb3 A3 G3 F3 E3".split(" ").map(number);
add(thing("scrape", S.slide, 0.42, { pan: 0.1 }));
add(line("piano", 41.68, 1, "A1+E2", 0.5, { much: 6 }));
add(thing("scrape", S.out, 0.3, { pan: 0.2, rate: 1.25 }));
{
  // OUTSIDE IT IS DAY (9:13): through the holes in the roof, where the light comes in, comes a little of the morning's air, and
  // a bird, far off, three times. It is out there also while the reader stands still. And it goes again as the light does.
  const [comes, day, dusk, gone] = MORNING;
  for (const [pan, rate] of [[-0.6, 1], [0.6, 0.9]]) under(goes("air", [[comes, 0], [day, 0.07], [43.9, 0.07], [44, 0.05], [dusk, 0.05], [gone, 0]], { pan, rate, stays: 1, waves: [7, 0.35] }));
  add(thing("call1", 43.05, 0.26, { pan: -0.7, far: true }), thing("call2", 51.5, 0.17, { pan: 0.7, far: true }), thing("call3", 57.1, 0.15, { pan: -0.2, far: true, rate: 1.019 }));
}

/* ---- the three presses: exactly the same, three times ------------------------------------------------------------ */
{
  const BEAT = 0.875;
  const TYPED = "D4 F4 A4 E4";
  const typed = (t: number, step: number) => {
    add(line("pizz", t, step, TYPED, 0.52, { much: 6, gap: ["typed", 0.06] }));
    for (let i = 0; i < 4; i++) add(thing(`tick${1 + (i % 2)}`, t + i * step, 0.26, { pan: -0.05, rate: 0.8, gap: ["key", 0.06] }));
  };
  S.stamp.forEach((t, i) => {
    const first = film.length;
    typed(t - 2 * BEAT, BEAT / 2);
    add(thing("press", t, 0.95, { pan: 0.15 * (i - 1), much: 7 }));
    add(line("piano", t, 1, "D2!+A2", 0.42, { hold: 1.6, out: 0.8, much: 6 }), line("pizz", t, 1, "D2", 0.42, { much: 5 }));
    add(thing("lift", t + 0.34, 0.3, { pan: 0.15 * (i - 1) }));
    // (The third time there is no time for it.)
    if (i < 2) add(line("piano", t + BEAT, 1, "A3", 0.3, { much: 5 }));
    // (Exactly the same, down to how the hand falls.)
    for (let j = first; j < film.length; j++) film[j].k = 7000 + j - first;
  });
  for (const [a, z] of S.move) add(thing("scrape", a, 0.24, { pan: 0.1, rate: 0.9 }), thing("china4", z, 0.36, { pan: 0.2 }));
  // PAID: the same four, twice as fast, and home for once: B flat.
  typed(S.paid - BEAT, BEAT / 4);
  add(thing("press", S.paid, 1.1, { pan: 0.1, rate: 0.9, much: 7 }), thing("drum", S.paid, 0.6, { on: "drum" }));
  add(line("piano", S.paid, 1, "Bb1!+F2+Bb2+D3+F3", 0.4, { much: 7 }), line("harp", S.paid + 0.03, 0.03, "Bb3 D4 F4 Bb4 D5", 0.3, { much: 5 }), line("chime", S.paid + 0.02, 1, "D6", 0.42, { much: 7 }));
  under(bow("bass", "D2", [[44.6, 0], [46.4, 0.1], [54, 0.12], [55.2, 0]]));
  under(bow("bass", "Bb1", [[55.2, 0], [55.7, 0.22], [57.2, 0.12], [58, 0]]));
  // And from across the hall, whenever they are in the picture, they are heard as they are seen: a blow for every job that comes
  // under them, far off, and no louder than the line. (Their seconds: film/presses.py, BEATS. In the film's first seconds their own
  // recording is not here yet, nor need it be: from so far away a blow is a low knock, and a little iron.)
  for (let t = 5.375; t < 9.2; t += 1.1)
    add(thing("drum", t, 0.34, { pan: 0.5, far: true, rate: 1.5, much: 2, gap: ["far press", 0.4] }), thing("tooth2", t, 0.28, { pan: 0.5, far: true, rate: 0.6, much: 2 }));
  for (const [from, to, v, pan] of [[69.07, 71.4, 0.36, 0.2], [75.67, 80.2, 0.32, 0.5]])
    for (let t = from; t < to; t += 1.1) add(thing("press", t, v, { pan, far: true, rate: 0.94, much: 2, gap: ["far press", 0.4] }));
}

/* ---- nobody gets in touch: up the ramp, a note for each that falls, and it stops on the last but one --------------- */
export const RAMP = "D4 E4 F4 G4 A4 Bb4".split(" ").map(number);
{
  const grow = (from: number, v: number): Held["curve"] => [[from, 0], [60.2, 0.3 * v], [61.9, 0.8 * v], [62.42, v], [62.46, 0]];
  under(bow("trem", "D3", grow(57.8, 0.34), { drop: 0.03 }), bow("trem", "A3", grow(58.6, 0.3), { drop: 0.03 }), bow("trem", "G4", grow(59.6, 0.26), { drop: 0.03 }));
  under(bow("bass", "D2", grow(57.8, 0.34), { drop: 0.05 }));
  add(line("piano", S.edge, 1, "C#5", 0.62, { much: 7 }), line("pizz", S.edge, 1, "C#5", 0.5, { much: 5 }));
  // SAM'S FALLS: the note that should have gone up goes down, all the way.
  const [a, z] = S.fall;
  const fall: Partial<Held> = { drop: 0.04, bend: [[a, 0], [a + 0.25, -1], [z - 0.5, -13], [z, -26]] };
  under(bow("viola", "C#5", [[a - 0.12, 0], [a + 0.02, 0.4], [z - 0.6, 0.34], [z - 0.05, 0.18], [z, 0]], fall), bow("cello", "C#4", [[a - 0.05, 0], [a + 0.1, 0.26], [z - 0.4, 0.3], [z - 0.05, 0.2], [z, 0]], fall));
  add(thing("scrape", a, 0.3, { pan: 0.2, rate: 1.3 }));
  // (It comes down among the others, on its edge.)
  add(thing("stone1", z, 0.9, { pan: 0.15, rate: 0.8, much: 7 }), thing("china1", z, 0.62, { pan: 0.15, rate: 0.84, much: 7 }), thing("drum", z, 0.6, { on: "drum" }));
  for (let i = 0; i < 4; i++) add(thing(i % 2 ? `china${1 + (i % 7)}` : `stone${1 + (i % 6)}`, z + 0.1 + i * 0.085 + 0.03 * rnd(), 0.4 - i * 0.09, { pan: 0.2, rate: 0.9 + 0.3 * rnd(), much: 3 }));
  add(line("piano", z, 1, "D2", 0.44, { hold: 0.35, out: 0.5, much: 5 }));
  // (Then, alone, it tips back, and touches the one behind it: one dry tick, close by, on E, where Sam's four notes stop by night; and the ghost of another.)
  const [touch, again] = TIPS;
  add(thing("china4", touch, 0.2, { pan: 0.15, near: true, rate: 0.98, much: 8 }), thing("china4", again, 0.04, { pan: 0.15, near: true, rate: 0.98, much: 2 }));
}

/* ---- you: the wheel close by, a heart, and Sam's four notes on one low string ---------------------------------------- */
{
  const bar = (k: number) => FIRST + 4 * EIGHTH * (20 + k);
  turn(bar(0), "D2 A2 F3 E3", 0.6, 0.14);
  turn(bar(1), "C2 A2 E3 F3", 0.58, 0.14);
  turn(bar(2), "Bb1 A2 F3 D3", 0.6, 0.14);
  turn(bar(3), "A1 E2 A2 E3", 0.56, 0.12);
  add(line("piano", bar(4), 1, "D2", 0.5));
  for (let k = 0; k < 4; k++) add(line("pizz", bar(k), 1, ["D2", "C2", "Bb1", "A1"][k], 0.36, { much: 3 }));
  // A quarter of a turn for each note, and a breath between.
  const q = 2 * EIGHTH;
  const sung = (note: string, from: number, long: number, v: number) => under(bow("lone", note, [[from - 0.12, 0], [from + 0.3, 0.85 * v], [from + long * 0.6, v], [from + long - 0.08, 0.6 * v], [from + long + 0.12, 0]], { much: 8 }));
  sung("D3", bar(0) + q, q, 0.34);
  sung("F3", bar(1), q, 0.38);
  sung("A3", bar(1) + q, q, 0.44);
  sung("E3", bar(2), q, 0.42);
  sung("F3", bar(2) + q, q, 0.36);
  sung("E3", bar(3), q / 2, 0.36);
  sung("D3", bar(3) + q / 2, q / 2, 0.34);
  sung("C#3", bar(3) + q, q, 0.36);
  sung("D3", bar(4), q / 2 - 0.3, 0.3);
  for (let t = bar(0) + q; t < S.handsOff; t += q) add(thing("drum", t, 0.3, { on: "drum", rate: 1.3, hold: 0.1, out: 0.3, gap: ["heart", 0.4] }), thing("drum", t, 0.18, { on: "drum", rate: 1.2, hold: 0.08, out: 0.25, late: 0.2, gap: ["heart2", 0.4] }));
}

/* ---- the turn: the figure runs down with the wheel; a note for every lamp; nothing ------------------------------------- */
add(line("piano", S.handsOff + 0.02, 1, "E5", 0.5, { on: "far", much: 7 }));
{
  const w = (s: number) => S.handsOff + 3.6 * (1 - Math.cbrt(1 - (3 * s) / 3.6));
  const k = Math.ceil((S.handsOff - FIRST) / TOOTH);
  add(line("piano", w(FIRST + k * TOOTH - S.handsOff), 1, "A2", 0.4));
  add(line("piano", w(FIRST + (k + 2) * TOOTH - S.handsOff), 1, "F3", 0.4));
  const [a, z] = S.lampsOut;
  "A3 G3 F3 E3 D3 C3 Bb2 A2 G2 F2 E2 D2".split(" ").forEach((note, i) => {
    const t = a + Math.pow(i / 11, 0.9) * (z - a);
    add(thing(`switch${1 + (i % 4)}`, t, 0.72, { pan: i % 2 ? 0.5 : -0.5, rate: 0.86, much: 6 }), line("pizz", t, 1, note, 0.44, { hold: 0.3, out: 0.3, much: 5, gap: ["lamp", 0.05] }));
  });
  S.oneMore.forEach((t, i) => add(thing(`china${[5, 1, 6][i % 3]}`, t, i ? 0.55 : 0.8, { pan: -0.7, far: true, rate: 0.94 })));
}

/* ---- the storm: everything that fell lifts; the strings climb to the last note but one; and it holds its breath ------------ */
{
  // (For a moment only the hall is heard: then it is day.)
  const top = S.day - 0.19;
  const breath = S.day - 0.15;
  const lift = { stays: 0.5, drop: 0.03 };
  // (Each of them twice, one a little slower than the other, left and right: so the two never come round together.)
  for (const [pan, rate] of [[-0.55, 1], [0.55, 0.84]]) {
    under(goes("tremble", [[85.9, 0], [86.15, 0.2], [87, 0.37], [88.6, 0.27], [89.4, 0]], { pan, rate, stays: 0.35 }));
    under(goes("storm", [[87, 0], [88.4, 0.23], [90, 0.36], [top - 0.04, 0.46], [breath, 0.05], [91.3, 0.07], [92.8, 0.24], [94.5, 0.24], [97.6, 0]], { pan, rate, stays: 0.35 }));
  }
  // (The timpani, on A.)
  under(goes("roll", [[86.4, 0], [88, 0.1], [89.6, 0.26], [top, 0.5], [breath, 0]], { on: "drum", rate: 0.866, ...lift }));
  under(bow("bass", "A1", [[86.6, 0], [88, 0.16], [top, 0.34], [breath, 0]], lift));
  (
    [
      ["A3", 86.3, breath], ["D4", 86.9, 89.2], ["F4", 87.5, 89.2], ["A4", 88.1, breath], ["C#4", 89.1, breath], ["E4", 89.1, breath], ["C#5", 89.35, breath], ["E5", 89.7, breath], ["F#5", 90.1, breath], ["A5", 90.35, breath],
    ] as [string, number, number][]
  ).forEach(([note, a, z]) => under(bow("trem", note, z < 90 ? [[a, 0], [a + 0.5, 0.17], [z - 0.3, 0.2], [z + 0.1, 0]] : [[a, 0], [a + 0.4, 0.15], [90, 0.21], [top, 0.34], [breath, 0]], lift)));
  under(goes("wash", [[87.6, 0], [89, 0.08], [90, 0.22], [top, 0.52], [breath, 0]], { on: "chime", ...lift }));
  const run = (from: number, to: number, notes: string, v: number, [hold, out] = [0.3, 0.5]) => {
    const n = notes.split(" ").length;
    add(line("harp", from, (to - from) / n, notes, v, { hold, out, much: 3, gap: ["run", 0.03] }));
  };
  run(88.2, 88.8, "A3 D4 F4 A4 D5 F5", 0.3);
  run(89.2, 89.8, "A3 C#4 E4 A4 B4 C#5 E5", 0.34);
  // (Hands on the strings: they breathe, too.)
  run(90.12, breath, "A3 B3 D4 E4 F#4 A4 B4 D5 E5 F#5 B5", 0.42, [0.1, 0.16]);
}

/* ---- the new line: what happens in the picture, in the harmony of the moment ------------------------------------------------ */
/** On each of these notes a touch of china that rings with it, higher up: so it is heard, whatever the line is just playing. */
const ringing = (notes: Note[], over?: string) =>
  notes.flatMap((n, i) => {
    const [clip, rate] = china(over ? number(over.split(" ")[i]) : n.n! + (n.n! < 80 ? 24 : 12));
    return [n, thing(clip, n.t, 0.42 * n.v, { rate, pan: n.pan ?? -0.2, much: n.much })];
  });
/** A message: Sam's, or one of theirs, asks; ours answers. */
const asks = (t: number, v: number) => add(ringing(line("chime", t, 0.13, "D5 F#5", v, { hold: 0.55, out: 0.4, much: 7 })));
const answers = (t: number, v: number) => add(ringing(line("chime", t, 0.13, "A5- D6", v, { much: 7 })));
/** What was typed three times by night, plucked: the same four notes, by themselves, in a sixth of a second. */
const fills = (t: number) => add(line("pizz", t, 0.05, "D4 F#4 A4 E5", 0.27, { much: 7 }));
const tapped = (t: number, v = 0.26) => add(thing("tap", t, v, { on: "soft", much: 7 }));
// (The last tile lies down: three bells, down.)
add(line("chime", S.laid, 0.14, "D6! A5 D5", 0.32, { much: 7 }));
tapped(S.nTap, 0.32);
// (Off it goes: E, F#, A and B are at home over every chord of the day.)
add(line("harp", S.nSent, 0.045, "E4 F#4 A4 B4 E5 F#5 A5 B5 E6", 0.2, { much: 6 }));
answers(S.nReply, 0.36);
tapped(S.nPick);
asks(S.nAsk, 0.3);
answers(S.nAnswer, 0.28);
S.nFill.forEach(fills);
S.nStamp.forEach((t) => (tapped(t), add(thing("china3", t + 0.01, 0.2, { on: "soft", much: 6 }))));
answers(S.nStamp[2] + 0.02, 0.3);
asks(S.nReview, 0.32);
// (The china over them climbs as they do. Where it rang at their own pitch a long note of the strings could hide the second and the third.)
"D5 F#5 A5 D6 F#6".split(" ").forEach((n, i) => add(ringing(line("vibes", S.nStars[i], 1, n, 0.34 + 0.02 * i, { pan: 0.2, much: 7 }), ["A6", "D7", "F#7", "A7", "D8"][i])));
// (Through all that rings of the stars: so its first note is the stronger.)
add(ringing(line("chime", S.nThanks, 0.13, "A5! D6", 0.4, { much: 7 })));

/* ---- one hand, four times ---------------------------------------------------------------------------------------------------- */
/**
 * By night the whole body against a wheel; by day a hand is laid on something, and that is all. The same small sound each
 * time, close by: skin, and what lies under it. And what lies under it has a note of its own, which are Sam's four: the
 * card's china rings at D, the button's felt gives at F#, the lid falls to at A; and the lamp has the D that is home.
 */
{
  const { card, button, lid } = TOUCHES;
  const [ring, high] = china(number("D7"));
  const palm = (t: number, v: number, rate: number) => add(thing("tap", t, v, { on: "felt", rate, in: 0.006, much: 7 }));
  palm(card, 0.2, 0.62);
  add(thing(ring, card + 0.012, 0.12, { near: true, pan: 0, rate: high, much: 7 }));
  // (It gives; and as the finger goes it comes up again.)
  palm(button, 0.34, 0.8);
  add(thing("stone6", button + 0.006, 0.22, { on: "felt", rate: 0.985, in: 0.008, much: 7 }), thing("stone2", button + 0.27, 0.07, { on: "felt", in: 0.008, much: 6 }));
  palm(lid, 0.25, 0.52);
  add(thing("stone1", lid + 0.004, 0.12, { on: "felt", rate: 0.812, in: 0.008, much: 7 }));
}

/* ---- booked again: the ramp's own climb, and now its last note ----------------------------------------------------------------- */
{
  const [a, z] = [S.nRemind, S.nBooked];
  answers(a, 0.4);
  add(line("pizz", a, (z - a) / 7, "D4- E4- F#4- G4 A4 B4 C#5 D5!", 0.32, { much: 6, gap: ["scale", 0.05] }));
  add(line("harp", z, 0.04, "D4 A4 D5 F#5", 0.3, { much: 6 }));
  tapped(z);
}

/* ---- six o'clock: the last sun, the lamp, the door, the sea ------------------------------------------------------------------------ */
{
  const sun = (v: number): Held["curve"] => [[148.7, 0], [149.5, 0.4 * v], [150.3, v], [150.8, v], [152, 0.5 * v], [153.2, 0]];
  // (Fourths upon fourths: it rubs against none of the chords it may come over.)
  for (const [who, note, v] of [["horn", "D3", 0.27], ["cellos", "A3", 0.28], ["violas", "D4", 0.27], ["violas", "F#4", 0.3], ["violins", "B4", 0.25], ["violins", "E5", 0.25], ["violins", "A5", 0.15]] as [Inst, string, number][]) under(bow(who, note, sun(v), { stays: 1, drop: 0.5 }));
  add(thing("pull", S.nLamp, 0.5, { much: 8 }), line("chime", S.nLamp + 0.16, 1, "D6", 0.31, { much: 7 }));
  const [a, z] = S.nDoor;
  add(thing("door", a, 0.42, { much: 7 }), thing("drum", z, 0.25, { on: "drum" }), thing("stuck", z, 0.12, { rate: 0.6 }));
  under(goes("belt", [[a, 0], [a + 0.5, 0.12], [z - 0.3, 0.09], [z, 0]], { on: "hum", rate: 0.62 }));
  // (Nobody is there any more; and it answers. Two keys, and the last two of Sam's notes come after them by themselves: `homeward`.)
  add(line("piano", LATE[0], LATE[1] - LATE[0], "D5 F#5", 0.34, { on: "light", much: 8 }));
  under(goes("sea", [[a, 0], [a + 1, 0.07], [z, 0.4], [156, 0.54], [158, 0.56], [160, 0.46]], { pan: 0, stays: 1, drop: 0.6, waves: [7.3, 0.42] }));
}

/* ================================================================================================================
 * THE YEAR IN THE TREE, by its months (0: summer; 1: March; 2: June; 3: September; 4: December, and it is round).
 * ============================================================================================================== */
const year: Note[] = [];
{
  const season = (from: number, voices: [Inst, string, number][]) => {
    for (const [who, note, v] of voices) under(bow(who, note, [[from - 0.08, 0], [from + 0.22, 0.85 * v], [from + 0.8, 0.7 * v], [from + 1.1, 0]], { year: true, stays: 1, drop: 0.2 }));
  };
  // Summer: warm strings, over G. Autumn: cellos and violas, over E. Winter, in D minor again: the piano, alone; Sam's notes
  // by night, one to a month. Spring, over A: a flute, and the harp. And it is summer again, and home.
  season(0, [["cellos", "G2", 0.18], ["cellos", "D3", 0.15], ["violas", "D4", 0.14], ["violas", "G4", 0.13], ["violins", "B4", 0.13], ["violins", "F#5", 0.1]]);
  season(1, [["cellos", "E2", 0.2], ["cellos", "B2", 0.17], ["violas", "D4", 0.15], ["violas", "G4", 0.15]]);
  season(3, [["cellos", "A2", 0.18], ["violas", "D4", 0.14], ["violas", "G4", 0.14]]);
  year.push(...line("piano", 2, 1 / 3, "D5 F5 A5! E5", 0.6, { on: "far", hold: 0.42, out: 0.3, much: 7 }), ...line("piano", 2, 1, "D2+A2", 0.36, { much: 6, hold: 1.4, out: 0.8 }));
  under(bow("flute", "E5", [[2.98, 0], [3.1, 0.22], [3.3, 0.2], [3.38, 0]], { year: true, stays: 1, drop: 0.08 }), bow("flute", "G5", [[3.32, 0], [3.42, 0.24], [3.6, 0.22], [3.68, 0]], { year: true, stays: 1, drop: 0.08 }), bow("flute", "A5", [[3.62, 0], [3.74, 0.25], [3.98, 0.22], [4.2, 0]], { year: true, stays: 1, drop: 0.3 }));
  // (The riroriro: when it is heard it is time to plant. And a tui, for the flowers.)
  year.push(thing("riroriro", 3.2, 0.5, { pan: -0.45, much: 6 }), thing("tui", 3.72, 0.42, { pan: 0.5, much: 6 }));
  // (It is round.)
  year.push(...line("chime", 4, 1, "D6+F#6", 0.26, { much: 7 }), ...line("harp", 4, 0.03, "D3 A3 D4 F#4 A4 D5", 0.28, { much: 7 }), ...line("piano", 4, 1, "D2+A2", 0.32, { much: 6 }));
}
/** The line's other tiles come round with other names: a run of china, tuned, from the left to the right. */
export const NAMES = "D7 A6 E7 G6 D7 A6 B6 E7 A6 F#7 E7 D7 A6".split(" ").map(number);

/* ================================================================================================================
 * THE DAY'S MUSIC, by itself: a beat a second, two beats to a bar.
 * ============================================================================================================== */
export type Part = {
  name: string;
  /** From this second of film on. */
  from: number;
  /** Its bars; when they are over it goes on from the bar `again` (none: it stays silent). */
  bars: Note[][];
  again: number | null;
  /** It is not left before so many beats have gone, unless the film is past this second. */
  least?: [beats: number, second: number];
  /** It doesn't wait for a beat: the one before it lets go at once, in so many seconds. */
  now?: number;
};

/** A bowed or blown note from a beat on, so many beats long. */
const sings = (what: Inst, beat: number, notes: string, beats: number, v: number, way: Partial<Note> = {}): Note[] => line(what, beat, beats, notes, v, { hold: beats, out: 0.5, much: 5, swell: beats > 0.8 ? 0.14 : 0, ...way });
/** A tune goes up with more voice, and comes down with less (its middle: B4). */
const tune = (notes: Note[], middle = 71): Note[] => notes.map((n) => ({ ...n, v: n.v * Math.pow(2, (n.n! - middle) / 30) }));
/** On one bow: whatever goes straight on from the note before it comes out of that. */
const slurred = (notes: Note[]): Note[] => notes.map((n, i) => (i && Math.abs(notes[i - 1].t + notes[i - 1].hold! - n.t) < 0.01 ? { ...n, slur: n.n! - notes[i - 1].n! } : n));
/** An octave lower. */
const down = (note: string) => note.replace(/\d/, (d) => String(Number(d) - 1));
/** The low note of a bar: plucked, the octave under it, and the harp with it. */
const low = (note: string, v = 0.22): Note[] => [
  ...line("pluck", 0, 1, note, v, { much: 5 }),
  ...(number(note) >= 47 ? line("pluck", 0, 1, down(note), v * 0.6, { much: 3 }) : []),
  ...line("harp", 0, 1, note, v * 0.6, { much: 3 }),
];
/** What a bar over this low note has above it: its tenor (cellos); the line's own two notes (the second is one of two, turn about). Between them they have all seven notes of D major. */
const OVER: Record<string, readonly [tenor: string, figure: string]> = {
  D: ["A3", "A4 F#5 E5"],
  E: ["B3", "B4 F#5 E5"],
  "F#": ["C#4", "C#5 F#5 E5"],
  G: ["B3", "B4 F#5 D5"],
  A: ["C#4", "B4 E5 C#5"],
  B: ["B3", "B4 F#5 C#5"],
  "C#": ["A3", "A4 E5 C#5"],
};
const over = (low: string) => OVER[low.slice(0, -1)];
const tenor = (low: string, v = 0.2, beats = 2, who: Inst = "cellos"): Note[] => sings(who, 0, over(low)[0], beats, v, { out: 0.5, much: 4 });
/** A part as a whole louder, or softer. */
const loud = (by: number, bars: Note[][]): Note[][] => bars.map((b) => b.map((n) => ({ ...n, v: n.v * by })));
/** THE LINE'S OWN BEAT: a note a second, one over the bar's low note and one by itself; and between them nothing at all. */
const figure = (low: string, bar: number, v = 0.28): Note[] => {
  const [a, b, c] = over(low)[1].split(" ");
  return line("vibes", 0, 1, `${a} ${bar % 2 ? c : b}-`, v, { much: 4 });
};
/** A bar of a tune in half beats (a dot: the note before it goes on), for whoever has it. */
const bar = (song: string, play: (note: string, beat: number, beats: number) => Note[]): Note[] => {
  const slots = song ? song.split(" ") : [];
  return slots.flatMap((n, i) => {
    let long = 1;
    while (i + long < slots.length && slots[i + long] === ".") long++;
    return n === "." ? [] : play(n, i / 2, long / 2);
  });
};
/** BY DAY THE PIANO SPEAKS FOR THE BUSINESS: whatever is sung, it sings. Each key is let go as the next one goes down (the hall still has it). */
const keys = (song: string, v: number, way: Partial<Note> = {}): Note[] => tune(bar(song, (n, beat, beats) => line("piano", beat, 1, n, v, { on: "light", hold: beats + 0.06, out: 0.5, much: 7, ...way })), 78);
/** And whoever goes with it, like its shadow: they come in after the key, on one bow, and have nearly gone before the next. (At the piano's own pitch: whoever goes with a piano tunes to it.) */
const shadow = (who: Inst, song: string, v: number, middle: number): Note[] => slurred(tune(bar(song, (n, beat, beats) => sings(who, beat, n, beats, v, { out: 0.3, arc: [[0, 0.12], [0.5 * beats, 1], [beats, 0.45]] })), middle));

/** How the day's first chord opens. The light is there at a stroke; the bows come up out of it, are fullest as the raised fourth goes up into the fifth, and have nearly gone when the piano comes in. */
const OPENS = [[0, 0.2], [2, 1], [2.8, 0.88], [5.6, 0.12]] as const;
const opens = (what: Inst, notes: string, v: number): Note[] => sings(what, 0, notes, 5.6, v, { out: 1.4, much: 8, arc: OPENS });

const day: Part = {
  // DAY BREAKS: one stroke, and a chord that opens; then it empties, and Sam's notes come home on the piano, alone.
  name: "day",
  from: S.day,
  least: [11, S.nReply],
  again: 7,
  bars: [
    [
      thing("boom", 0, 1, { on: "drum", rate: 0.866, much: 9 }),
      thing("cymbal", 0, 0.6, { on: "chime", much: 7 }),
      ...line("bell", 0, 1, "D3", 0.6, { much: 8 }),
      ...line("piano", 0, 1, "D2!+A2!+F#4+A4", 0.52, { on: "light", much: 7 }),
      ...line("harp", 0, 0.05, "D3 A3 D4 F#4 A4 D5 F#5 D6", 0.5, { much: 6 }),
      ...sings("bass", 0, "D2+D1", 5.6, 0.42, { out: 1.6, much: 8, arc: [[0, 0.7], [2, 1], [5.6, 0.2]] }),
      ...opens("cellos", "D3", 0.7),
      ...opens("horn", "A3", 0.8),
      ...opens("violas", "D4+F#4", 0.7),
      ...opens("violins", "D5", 0.56),
      // (The raised fourth, which goes up.)
      ...sings("violins", 0, "G#5", 1.9, 0.68, { out: 0.2, much: 8, arc: [[0, 0.2], [1.9, 1]] }),
      ...sings("violins", 1.9, "A5", 3.7, 0.72, { out: 1.4, much: 8, slur: 1, arc: [[0, 1], [0.9, 0.9], [3.7, 0.12]] }),
    ],
    [],
    [],
    [...line("piano", 0, 1, "D5 F#5", 0.62, { on: "light", much: 8 }), ...line("piano", 0, 0.5, "D3 A3- B2 F#3-", 0.36, { on: "light", much: 6 })],
    [...line("piano", 0, 1, "A5! D6", 0.62, { on: "light", much: 8 }), ...line("piano", 0, 0.5, "G2 D3-", 0.38, { on: "light", much: 6 }), ...line("piano", 1, 1, "D2+A2+F#3", 0.34, { on: "light", much: 6 })],
    [],
    [...sings("violin", 0, "A5", 5, 0.1, { in: 1.2, out: 2 })],
    [...figure("D3", 0, 0.24), ...low("D3", 0.18), ...tenor("D3", 0.16, 4)],
    [...figure("G3", 1, 0.24)],
  ],
};

const web: Part = {
  // THE PAGE OPENS: the line runs, a note a second; under it the bass climbs, as by night it sank, and climbs again. Sam's four are the harp's, one to a bar.
  name: "web",
  from: 98,
  again: 4,
  bars: (
    [
      ["D3", "D5"], ["E3", "F#5"], ["F#3", "A5"], ["G3", "D6"],
      ["B2", ""], ["C#3", ""], ["D3", ""], ["E3", ""],
    ] as const
  ).map(([root, top], i) => [...low(root), ...figure(root, i), ...sings("cellos", 0, root, 2, 0.14, { out: 0.5 }), ...tenor(root, 0.2), ...(top ? line("harp", 0, 1, top, 0.3, { much: 6 }) : [])]),
};

const reply: Part = {
  // A REPLY IN ONE MINUTE: the first bar is the message's own. Then the piano, a line by itself over G, A, B and D, and one violin goes with it.
  name: "reply",
  from: 108,
  again: 1,
  bars: (
    [
      ["G2", "G2+D3", ""], ["A2", "A2+E3", "C#5 . E5 ."], ["B2", "B2+F#3", "D5 . F#5 ."], ["D3", "D3+A3", "A5 . . ."], ["G2", "G2+D3", "F#5 . E5 ."], ["G2", "G2+D3", "D5 . B4 ."],
    ] as const
  ).map(([root, pad, song]) => [
    ...low(root),
    ...sings("cello", 0, pad, 2, 0.24, { out: 0.8 }),
    ...sings("bass", 0, root.replace("D3", "D2"), 2, 0.14, { out: 0.6 }),
    ...(pad.endsWith(over(root)[0]) ? [] : tenor(root, 0.2, 2, "cello")),
    ...keys(song, 0.45),
    ...shadow("solo", song, 0.2, 76),
  ]),
};

const asleep: Part = {
  // 3:12 AM: the same music, asleep. Low notes of the piano far away, and a clock; then (somebody asks, and is answered) a bow
  // on the vibraphone, a finger round a glass. It goes on until a hand has been laid on the card, and taken off again.
  name: "asleep",
  from: S.nNight[0],
  now: 0.6,
  again: 0,
  bars: loud(0.62, [
    line("piano", 0, 1, "D2", 0.5, { on: "far" }),
    [...line("piano", 0, 1, "A2", 0.36, { on: "far" }), ...sings("bowed", 0, "D5", 4, 0.22, { in: 0.2, out: 1.6 })],
    [...line("piano", 0, 1, "G2", 0.44, { on: "far" }), ...sings("glass", 0, "F#5", 3.4, 0.15, { in: 0.8, out: 1.6 })],
    [...line("piano", 0, 1, "D3", 0.32, { on: "far" }), ...sings("bowed", 0, "A5", 3, 0.18, { in: 0.2, out: 1.6 })],
  ].map((b, i) => [...b, thing(`tick${1 + (i % 2)}`, 0, 0.14, { pan: -0.2 }), thing(`tick${2 - (i % 2)}`, 1, 0.12, { pan: -0.2 })])),
};

const platform: Part = {
  // ENTERED ONCE: the four typed notes have become the line's own, on the harp; over them the longest tune of the film, on the
  // piano, and the violas go with it. And the low notes, which by night sank by four and began again, go down the whole scale,
  // and come home.
  name: "platform",
  from: TOUCHES.card + 0.5,
  again: 0,
  bars: (
    [
      ["D3", ""], ["D3", ""],
      ["D3", "F#4 . . E4"], ["C#3", "G4 . F#4 E4"], ["B2", "A4 . . ."], ["A2", "F#4 . D4 ."],
      ["G2", "E4 . . D4"], ["F#2", "F#4 . B4 ."], ["E2", "A4 . G4 F#4"], ["A2", "E4 . . ."],
      ["D3", "D4 . . ."],
    ] as const
  ).map(([root, song], i) => [
    ...low(root),
    // (Sam's four, on whatever is under them; but over the C#, and over the last A, they make way for it.)
    ...line("harp", 0, 0.5, i === 3 || i === 9 ? "C#4! E4- A4 E5-" : "D4! F#4- A4 E5-", 0.18, { much: 4 }),
    ...keys(song.replace(/4/g, "5"), 0.42),
    ...shadow("violas", song, 0.24, 66),
    ...sings("cellos", 0, root, 2, 0.17, { out: 0.45 }),
    ...(i > 2 ? sings("bass", 0, root, 2, 0.14, { out: 0.5 }) : []),
    // (Over the A it is a D that hasn't come home yet; over the F#, a B.)
    ...(i === 5 || i === 7 ? sings("cellos", 0, i === 5 ? "A3" : "B3", 2, 0.16, { out: 0.5, much: 4 }) : tenor(root, 0.16)),
  ]),
};

const gold: Part = {
  // FIVE STARS: warm, and wide; and nothing in it but them.
  name: "gold",
  from: 131,
  again: 2,
  bars: [
    [...low("G2"), ...sings("bass", 0, "G2", 4, 0.18, { out: 1 }), ...sings("cellos", 0, "D3+B3", 4, 0.18, { out: 0.8 }), ...sings("violas", 0, "F#4", 4, 0.16, { out: 0.8 }), ...sings("violins", 0, "B4", 4, 0.13, { arc: [[0, 0.3], [1.6, 1], [4, 0.7]], out: 0.8 })],
    [],
    [...low("E3"), ...sings("cellos", 0, "B2+E3", 2, 0.16, { out: 0.5 }), ...sings("violas", 0, "G4", 2, 0.15, { out: 0.5 }), ...line("harp", 0.5, 0.5, "B3 E4 F#4", 0.17)],
    [...low("A2"), ...sings("cellos", 0, "A2+E3", 2, 0.16, { out: 0.5 }), ...sings("violas", 0, "D4+G4", 2, 0.13, { out: 0.5 }), ...line("harp", 0.5, 0.5, "A3 D4 E4", 0.17)],
  ],
};

/** The year has its own notes. */
const months: Part = { name: "year", from: 134.95, now: 0.5, again: null, bars: [[]] };

const again: Part = {
  // A YEAR ON: the line as it was.
  name: "again",
  from: 139.2,
  again: 0,
  bars: (["D3", "B2", "G2", "A2"] as const).map((root, i) => [...low(root), ...figure(root, i, 0.25), ...sings("cellos", 0, root, 2, 0.17, { out: 0.5 }), ...tenor(root, 0.17)]),
};

const home: Part = {
  // SIX O'CLOCK: strings, softly, four voices and a bass; and on top of them the piano has Sam's four notes, whole.
  name: "home",
  from: 143,
  again: 5,
  bars: [
    ...(
      [
        ["D2", "D3+A3", "F#4", "A4", "D5"], ["F#2", "C#3", "E4", "A4", "F#5"], ["G2", "D3+B3", "F#4", "B4", "A5"], ["A2", "E3+B3", "E4", "", ""], ["D2", "D3+A3", "F#4", "A4", "D6"],
      ] as const
    ).map(([b, c, t, a, top], i) => {
      const long = i === 4 ? 5 : 2;
      const way = { out: i === 4 ? 2.4 : 0.4 };
      return [
        ...sings("bass", 0, b, long, 0.27, way),
        ...sings("cellos", 0, c, long, 0.22, way),
        ...sings("violas", 0, t, long, 0.2, way),
        // (The fourth of the fifth chord, and its third: there the piano waits for them.)
        ...(a ? sings("violas", 0, a, long, 0.17, way) : slurred(sings("violins", 0, "D5 C#5", 1, 0.22, { out: 0.26 }))),
        ...(top ? [...tune(line("piano", 0, 1, top, 0.44, { on: "light", hold: long + 0.06, out: 0.6, much: 8 }), 81), ...tune(sings("violins", 0, top, long, 0.16, { ...way, arc: [[0, 0.12], [0.4 * long, 1], [long, 0.6]] }), 81)] : []),
      ];
    }),
    [],
    [],
    [...line("harp", 0, 0.5, "D3 A3 F#4 A4", 0.18)],
    [...line("harp", 0, 0.5, "G2 D3 B3 A4", 0.18)],
  ],
};

/** The lamp is out, the door goes back, and nothing plays: there is the light, and the sea, and two keys (`LATE`). */
const evening: Part = { name: "evening", from: 150.4, now: 1.8, again: null, bars: [[]] };

const homeward: Part = {
  // The other two of Sam's notes, over the sea. However quickly somebody goes to the end: the last of them is the one the whole film has waited for.
  name: "homeward",
  from: LATE[1] + 0.15,
  now: 0.6,
  least: [4, 999],
  again: null,
  bars: [
    [...line("piano", 1, 1, "A5", 0.5, { on: "light", much: 7 }), ...line("piano", 1, 1, "G2+D3", 0.28, { on: "light" })],
    [...line("piano", 1, 1, "D6", 0.46, { on: "light", much: 7 }), ...line("piano", 1, 1, "D2+A2", 0.3, { on: "light" }), ...sings("glass", 1, "D6", 4, 0.08, { in: 1.5, out: 2.5 })],
  ],
};

const end: Part = { name: "end", from: S.end + 1, again: null, bars: [[]], least: [0, 0] };

export const DAY: Part[] = [day, ...[web, reply, asleep, platform, gold, months, again, home, evening, homeward, end].map((p) => ({ ...p, bars: loud(LIFT, p.bars) }))];

const sorted = (n: Note[]) => [...n].sort((a, b) => a.t - b.t).map((x, i) => ({ ...x, k: x.k ?? i + 1 }));
/** Everything that stands at a second of film, and everything that stands at a month of the year, in order. */
export const FILM = sorted(film).map((n) => ({ ...n, v: n.v * fader(n.t) }));
export const YEAR = sorted(year).map((n) => ({ ...n, v: 0.68 * n.v }));
export const HELD = held;
