// The story's score, played into a file and listened to (needs no site build: the modules are taken from the
// project as they are, and the recordings from public/story/sound/). The film runs, and the score plays to it as it
// does on the page, into an OfflineAudioContext. How it runs (--how):
//   pace    from its way in to its end, a second to a second (this is the one that is checked note by note)
//   played  as it plays by itself: the same, and its holds
//   fast    as fast as it can be scrolled (timeline.ts, capAt)
//   stops   at its own pace, and five seconds' stop at every composed frame
//   back    through the three presses, back again, and on; and back out of the day into the night
//   jumps   here and there, and the sound off and on again
// Then, by how it ran:
//   every event that has a sound of its own is heard, there and then, over what else is playing
//   by night it falls still where the film stands; by day it plays on
//   the turn is silent: nothing at all between the wheel's last tooth and the first tile that trembles
//   every recording was asked for well before the film gets to its first note
//   never too many voices at once; none that hangs on; no click where one is let go
//   it never clips, and it is neither lost nor a shout beside other sites' films
//   and what holds it together at its loudest (the compressor, the rounding off) takes little off it, and not for long
// usage: node tools/qa/film-sound.mjs [--how pace] [--wav file.wav] [--notes file.json] [--from s] [--to s] [--bare] [--other]
//        [--film public/story/film.json]
//        [--only "n !== null && n <= 45"] [--seed 7]
//        (--bare: before any recording has come: plain voices in their place)
//        (--other: in a browser that hasn't what only some have, see tools/sound/page.mjs)
//        (--only: some of it alone. What a note is, is known by: what, its clip; n, its number, or null; on, its seat; T, the second)
//        (--seed: what is left to chance falls otherwise. On the page it is never the same twice: so more than one is tried)
//        (exit code 1 on a failure; the WAV and the notes are what tools/sound/roll.py draws)
import fs from "node:fs";
import { countsOf, fetched, open, wav } from "../sound/page.mjs";

const arg = (name, or) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : or);
const HOW = arg("--how", "pace");
const BARE = process.argv.includes("--bare");
const ONLY = arg("--only", "");
const SEED = +arg("--seed", 7);
const [FROM, TO] = [+arg("--from", -4), +arg("--to", 160)];
const RATE = 48000;

/* ---- playing it ---------------------------------------------------------------------------------- */
const counts = countsOf(arg("--film"));
const { page, errs, close } = await open([], 0, process.argv.includes("--other"));
let left, right, told;
try {
  const took = Date.now();
  told = await page.evaluate(
    async (HOW, FROM, TO, RATE, BARE, ONLY, SEED, counts) => {
      const [{ Score, ROAD }, tallyM, script, tl] = await Promise.all(["audio", "tally", "script"].map((n) => import(`/m/components/story/film/${n}.js`)).concat(import("/m/components/story/timeline.js")));
      const { FILM_LEN, RESTS, capAt, dwellAt } = tl;
      // (The same every time, unless another is asked for.)
      let seed = SEED;
      Math.random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
      tallyM.follow(counts);
      const DT = 1 / 60;
      /** The second of film at a point of the scroll. */
      const second = (P) => ROAD.at(P);

      /* ---- how it runs: a point of the scroll for every frame (below nought: seconds of the way in) ---- */
      const run = [];
      const way = () => {
        for (let k = 0; k < 4 / DT - 0.5; k++) run.push({ way: -4 + k * DT });
      };
      /** The film follows the page with some weight, and no faster than it may. */
      const s = { x: 0, v: 0, cap: capAt(0) };
      const follow = (P) => {
        const x0 = s.x;
        const d = s.x - P;
        const c = s.v + 4.2 * d;
        const e = Math.exp(-4.2 * DT);
        s.x = P + (d + c * DT) * e;
        s.v = (s.v - 4.2 * c * DT) * e;
        s.cap += (capAt(x0) - s.cap) * Math.min(1, DT * 5);
        if (Math.abs(s.x - x0) > s.cap * DT) {
          const sg = Math.sign(s.x - x0);
          s.x = x0 + sg * s.cap * DT;
          s.v = sg * s.cap;
        }
        run.push({ P: s.x });
      };
      const stand = (P, seconds) => {
        for (let k = 0; k < seconds / DT; k++) follow(P);
      };
      const put = (P) => ((s.x = P), (s.v = 0));
      /** By itself it goes in its own time, a second of film in a second (clock.ts, ride.ts); here also so many times as fast, or back. */
      const { Ride } = ["played", "stops", "back"].includes(HOW) ? await import("/m/components/story/film/ride.js") : {};
      const travel = (a, b, by = tl.paceFrom(a), ...ends) => {
        const ride = new Ride(second(a), second(b), by, ...ends);
        for (let k = 1; k * DT * 1000 < ride.ms; k++) run.push({ P: ROAD.back(ride.at(k * DT * 1000)) });
        put(b);
      };
      if (HOW === "pace") {
        for (let k = 0; k * DT < TO - FROM - 0.02; k++) {
          const t = FROM + k * DT;
          run.push(t < 0 ? { way: t } : { P: ROAD.back(t) });
        }
      } else if (HOW === "played" || HOW === "stops") {
        // (The film goes on from the way in as if nothing had happened: clock.ts, roll.)
        way();
        run.push({ P: 0 });
        travel(0, RESTS[1], 1, 0);
        for (let i = 1; i < RESTS.length; i++) {
          stand(RESTS[i], HOW === "stops" ? 5 : dwellAt(RESTS[i]));
          if (i < RESTS.length - 1) travel(RESTS[i], RESTS[i + 1]);
        }
        stand(FILM_LEN, 14);
      } else if (HOW === "fast") {
        way();
        for (let P = 0; P < FILM_LEN; P += capAt(P) * DT) run.push({ P });
        put(FILM_LEN);
        stand(FILM_LEN, 14);
      } else if (HOW === "back") {
        const [a, b, c, d] = [44.5, 57, 86.5, 97].map(script.at);
        travel(a, b, 1.3);
        stand(b, 1);
        travel(b, a, -1.3);
        stand(a, 1);
        travel(a, b, 1.3);
        travel(c, d, 1.3);
        stand(d, 1);
        travel(d, c, -1.3);
        stand(c, 2);
        travel(c, d, 1.3);
        stand(d, 4);
      } else if (HOW === "jumps") {
        for (const [t, seconds] of [[3, 3], [115, 4], [46, 3], [92, 3], [137, 2], [84, 1.5], [150.2, 3], [20.3, 4], [160, 4]]) {
          put(script.at(t));
          const to = Math.min(FILM_LEN, script.at(Math.min(160, t + seconds)));
          for (let k = 0; k < seconds / DT; k++) follow(to);
        }
        for (let k = 0; k < 3 / DT; k++) run.push({ P: script.at(100), off: k < 2 / DT });
        put(script.at(100));
        stand(script.at(104), 5);
      }
      const length = run.length * DT;
      const ctx = new OfflineAudioContext(4, Math.ceil(length * RATE), RATE);
      const score = new Score();
      const tally = new tallyM.Tally();
      score.attach(ctx);
      await score.ready(!BARE);
      // (On two channels more: what it is before the compressor gets it.)
      const [two, four] = [ctx.createChannelSplitter(2), ctx.createChannelMerger(4)];
      score.master.connect(two);
      two.connect(four, 0, 2);
      two.connect(four, 1, 3);
      four.connect(ctx.destination);
      const { HELD, NAMES, TIPS, MORNING, TOUCHES, LATE } = await import("/m/components/story/film/music.js");
      const notes = [];
      /** What is held: how strong it is, ten times a second. */
      const lines = {};
      let k = 0;
      let T = 0;
      const drops = [];
      score.band.heard = (e) => notes.push([+e.at.toFixed(4), e.what, e.note, +e.v.toFixed(4), +e.hold.toFixed(3), e.on, +T.toFixed(3), +e.rate.toFixed(5), Math.round(e.top), +e.out.toFixed(3)]);
      score.band.dropped = (e) => e.v > 0.003 && drops.push([+e.at.toFixed(3), +e.from.toFixed(3), e.what, +e.v.toFixed(4), e.seconds, +T.toFixed(3)]);
      if (ONLY) {
        const wanted = new Function("what", "n", "on", "T", `return ${ONLY}`);
        const { play, hold } = score.band;
        score.band.play = function (clip, when, v, way = {}, n = null, inst) {
          return wanted(clip, n, way.on ?? inst ?? "", T) ? play.call(this, clip, when, v, way, n, inst) : null;
        };
        score.band.hold = function (clip, way = {}, inst, n = null) {
          return wanted(clip, n, way.on ?? inst ?? "", T) ? hold.call(this, clip, way, inst, n) : null;
        };
      }
      score.setOn(true);
      const times = [];
      /** When the sound was turned off, and on again (real seconds). */
      const offs = [];
      let [most, mostAt, worstAt, crowded] = [0, 0, 0, 0];
      let spent = 0;
      let worst = 0;
      const step = () => {
        const f = run[k];
        const t0 = performance.now();
        if (f.way !== undefined) {
          tally.t = 0;
          T = f.way;
          // (The way in: how long it has been going, and how long it still has.)
          score.before(f.way + 4, f.way);
          score.update(0, tally, DT);
        } else {
          tally.t = T = second(f.P);
          tally.update(f.P, DT);
          if (f.off && score.on) offs.push(k * DT), score.setOn(false);
          if (!f.off && !score.on) offs.push(k * DT), score.setOn(true);
          score.update(f.P, tally, DT);
        }
        const ms = performance.now() - t0;
        spent += ms;
        times.push(+T.toFixed(4));
        const sounding = score.band.voices.filter((v) => v.from <= ctx.currentTime && v.until > ctx.currentTime).length;
        if (sounding > most) [most, mostAt] = [sounding, T];
        if (sounding > 40) crowded += DT;
        if (ms > worst) [worst, worstAt] = [ms, T];
        if (k % 6 === 0)
          for (const [key, { level }] of score.going) {
            const h = /^h\d+$/.test(key) ? HELD[+key.slice(1)] : { what: key, n: null };
            (lines[key] ??= { what: h.what, n: h.n, bend: h.bend, at: [] }).at.push([+(k * DT).toFixed(2), +level.toFixed(4)]);
          }
        k++;
      };
      const next = () => {
        if (k >= run.length) return;
        void ctx.suspend(k * DT).then(() => {
          step();
          next();
          void ctx.resume();
        });
      };
      step();
      next();
      const buf = await ctx.startRendering();
      window.sound = [0, 1, 2, 3].map((c) => buf.getChannelData(c));
      // How strong it is after the compressor for how strong it was before it, fifty times a second (dB).
      // (The compressor hears six thousandths of a second ahead: what goes in comes out that much later.)
      const N = RATE / 50;
      const by = [];
      for (let a = 0; a + 2 * N <= buf.length; a += N) {
        const e = window.sound.map((d, c) => {
          let s = 0;
          for (let i = a, z = a + N, o = c < 2 ? 0.006 * RATE : 0; i < z; i++) s += d[i + o] * d[i + o];
          return s;
        });
        const [after, before] = [e[0] + e[1], e[2] + e[3]].map((v) => 10 * Math.log10(v / N / 2 + 1e-12));
        by.push(before > -50 ? [before, after - before] : null);
      }
      // (Where it is soft nothing is taken off: that is what the rest is measured against.)
      const easy = by.filter((v) => v && v[0] < -20).map((v) => v[1]).sort((a, b) => a - b);
      const taken = by.map((v) => (v && easy.length ? easy[easy.length >> 1] - v[1] : 0));
      const { SECONDS, COUNTS, LAMPS_ON, BOARD_WAKES } = script;
      // How long before it is first needed each recording is asked for (seconds of film; the first two packs are for the way in itself).
      const [{ CLIPS }, { Band, FETCHED }] = await Promise.all(["bank", "band"].map((n) => import(`/m/components/story/film/${n}.js`)));
      const ahead = {};
      const needs = (clip, T) => T > 1 && CLIPS[clip]?.[0] > 1 && (ahead[clip] = Math.min(ahead[clip] ?? 999, +(T - FETCHED[CLIPS[clip][0]]).toFixed(1)));
      for (const [, what, , , , , T] of notes) needs(what, T);
      for (const h of HELD) if (!h.year) needs(h.n === null ? h.what : Band.pick(h.what, h.n)[0], h.curve[0][0]);
      return {
        length: buf.length, times, offs, notes, drops, taken: taken.map((v) => +v.toFixed(2)), ahead, lines: Object.values(lines), most, mostAt, crowded, spent: spent / run.length, worst, worstAt, voices: score.band.voices.map((v) => [v.from, v.until]),
        SECONDS, COUNTS: { ...COUNTS, ...counts }, LAMPS_ON, BOARD_WAKES, RESTS: RESTS.map(second), NAMES, TIPS, MORNING, TOUCHES, LATE,
      };
    },
    HOW,
    FROM,
    TO,
    RATE,
    BARE,
    ONLY,
    SEED,
    counts
  );
  [left, right] = await fetched(page, told.length);
  console.log(`${HOW}: ${(told.length / RATE).toFixed(0)} s, played in ${((Date.now() - took) / 1000).toFixed(0)} s; ${told.notes.length} notes and things, ${told.most} voices at once at most (at ${told.mostAt.toFixed(1)} s); ${told.spent.toFixed(2)} ms a frame, ${told.worst.toFixed(0)} at worst (at ${told.worstAt.toFixed(1)} s)`);
} finally {
  await close();
}

/* ---- listening ---------------------------------------------------------------------------------- */
let bad = 0;
const ok = (yes, what) => {
  console.log(`${yes ? "PASS" : "FAIL"} ${what}`);
  if (!yes) bad++;
};
if (arg("--wav")) wav(arg("--wav"), [left, right], RATE);
if (arg("--notes")) fs.writeFileSync(arg("--notes"), JSON.stringify({ how: HOW, dt: 1 / 60, times: told.times, notes: told.notes, drops: told.drops, lines: told.lines, rests: told.RESTS, taken: told.taken }));

const db = (v) => 20 * Math.log10(Math.max(1e-9, v));
/** The real second at which the film first gets to a second of its own. */
const when = (t) => {
  const i = told.times.findIndex((x) => x >= t - 1e-6);
  if (i < 1) return i < 0 ? Infinity : 0;
  const [a, b] = [told.times[i - 1], told.times[i]];
  return (i - 1 + (b > a ? (t - a) / (b - a) : 1)) / 60;
};
const rms = (a, z) => {
  let s = 0;
  const [i0, i1] = [Math.max(0, Math.round(a * RATE)), Math.min(left.length, Math.round(z * RATE))];
  for (let i = i0; i < i1; i++) s += left[i] * left[i] + right[i] * right[i];
  return Math.sqrt(s / Math.max(1, (i1 - i0) * 2));
};
/** How loud it is in a band round `f`, in steps of 5 ms from `a` to `z` (real seconds; a band-pass, twice over, then the strength of what is left). */
function band(f, q, a, z, on = [left, right]) {
  const w = (2 * Math.PI * f) / RATE;
  const al = Math.sin(w) / (2 * q);
  const [b0, a1, a2] = [al / (1 + al), (-2 * Math.cos(w)) / (1 + al), (1 - al) / (1 + al)];
  const n = RATE / 200;
  const at = (t) => Math.round(t * RATE);
  const out = [];
  for (const d of on) {
    let [x1, x2, y1, y2, z1, z2, s, k] = [0, 0, 0, 0, 0, 0, 0, 0];
    let j = 0;
    for (let i = Math.max(2, at(a - 0.1)); i < Math.min(d.length, at(z)); i++) {
      const y = b0 * d[i] - b0 * x2 - a1 * y1 - a2 * y2;
      const v = b0 * y - b0 * y2 - a1 * z1 - a2 * z2;
      [x2, x1, y2, y1, z2, z1] = [x1, d[i], y1, y, z1, v];
      if (i < at(a)) continue;
      s += v * v;
      if (++k < n) continue;
      out[j] = (out[j] ?? 0) + s / n;
      [s, k] = [0, 0];
      j++;
    }
  }
  return out.map(Math.sqrt);
}
const mean = (f, q, a, z) => db(Math.sqrt(band(f, q, a, z).reduce((s, v, _, e) => s + (v * v) / e.length, 0)));
/**
 * Is something struck at second `t` of the film? In each of the bands it lives in: how much louder the 80 ms after it are
 * (at their loudest) than the 60 ms before (dB). If it takes its time to get there: than before `from`, where it began; or
 * than just before its blow, if what it comes out of has died down since. The band that says it most clearly counts, if it
 * is one that can be heard at all beside the others; and when, after `t`, it is at its loudest there.
 */
function struck(t, bands, long = 0.11, at = when(t), from = at) {
  const all = db(rms(at, at + long));
  let best = { up: -99, late: 0, f: 0 };
  for (const f of [bands].flat()) {
    const there = (w) => Math.max(...band(f, 1.6, w - 0.06, w - 0.005), 1e-6);
    const before = Math.min(there(from), from < at ? there(at - 0.015) : 1);
    const after = band(f, 1.6, at, at + long);
    const top = Math.max(...after);
    const up = db(top) - db(before);
    if (up > best.up && db(top) > all - 34) best = { up, late: after.indexOf(top) * 5, f };
  }
  return best;
}
const { SECONDS: S, COUNTS: C, LAMPS_ON: L, BOARD_WAKES: W } = told;
const heard = told.times.length / 60;
const has = (t) => {
  const w = when(t);
  return w > 0.2 && w < heard - 0.2;
};

if (HOW === "back" && !BARE) {
  // Through the three presses, back again, and on once more: the same notes from the last to the first, and softer.
  const tuned = told.notes.filter(([, , n, , , , T]) => n !== null && T > 44 && T < 57.2);
  const turn = [];
  for (let i = 1, dir = 1; i < told.times.length && turn.length < 2; i++) {
    const d = told.times[i] - told.times[i - 1];
    if (Math.abs(d) > 0.004 && Math.sign(d) !== dir) turn.push(i / 60), (dir = -dir);
  }
  const seen = (a, z) => tuned.filter(([t]) => t > a && t < z).map(([, , n, v]) => [n, v]);
  const [on, off] = [seen(0, turn[0]), seen(turn[0], turn[1]).reverse()];
  // (The longest run of notes the two have in common, in order; notes struck together may change places.)
  let row = new Array(off.length + 1).fill(0);
  for (const [n] of on) row = off.reduce((r, [m], j) => (r.push(m === n ? row[j] + 1 : Math.max(row[j + 1], r[j])), r), [0]);
  const same = row[off.length] / Math.max(1, on.length);
  ok(on.length > 30 && same > 0.75, `backwards through the presses: ${off.length} notes for ${on.length}, ${(100 * same).toFixed(0)}% of them in the same order from the end`);
  const m = (l) => l.reduce((s, [, v]) => s + v, 0) / l.length;
  ok(m(off) < 0.65 * m(on), `and ${(-db(m(off) / m(on))).toFixed(0)} dB softer`);
}
if (HOW === "jumps") {
  const [a, z] = told.offs;
  ok(db(rms(z - 0.5, z)) < -70, `turned off it is silent: ${db(rms(z - 0.5, z)).toFixed(0)} dB`);
  ok(db(rms(z + 1.5, z + 3)) > -45, `and on again it goes on: ${db(rms(z + 1.5, z + 3)).toFixed(0)} dB (${db(rms(a - 1, a)).toFixed(0)} before)`);
}

const undone = told.notes.filter(([, what]) => what === "unpress");
const blow = (i) => (undone[i] ? undone[i][0] + 0.51 / undone[i][7] : 0);

if ((HOW === "pace" || HOW === "played") && !BARE) {
  /** What is struck, and where in the spectrum it sounds (the recordings themselves were looked at for that). */
  const [CLICK, TAP, CHINA, TICK] = [[3150, 8000, 12000], [2000, 5000, 8000], [2000, 5000, 8000], [1250, 3150]];
  const [D5, FS5, A5, D6] = [[587, 2350, 3150], [740, 1480, 2960, 3700], [880, 1310, 1760, 2600], [1175, 2350]];
  const EVENTS = [
    ...Array.from({ length: L.count }, (_, i) => [`lamp ${i + 1} goes on`, L.from - 4 + (i / (L.count - 1)) * (L.to - L.from), CLICK]),
    ["the title's flaps", C.board[0], [5000, 8000], 0.3],
    ["the finger on the button", S.tap, TAP],
    ...[1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => [`the page says ${n}`, C.page[n], TICK]),
    ["the shutter sticks", S.stuck, [315, 500, 2000, 3150]],
    ["the shutter goes up", S.open, [2000, 5000, 8000]],
    ["and is up", S.up, [180, 315, 800, 2000, 3150]],
    ["Sam's tile lands in the tray", S.land, CHINA],
    ["a first email on top of it", C.mail[0], CHINA],
    ["they slide off the pile", S.slide, [800, 2000, 5000], 0.4],
    ["the spreadsheet", S.stamp[0], [125, 800, 3150]],
    ["the quote", S.stamp[1], [125, 800, 3150]],
    ["the invoice", S.stamp[2], [125, 800, 3150]],
    ["Paid", S.paid, D6],
    ...C.followup.slice(0, 6).map((t, i) => [`one off the ramp, ${i + 1}`, t, [294, 330, 349, 392, 440, 466][i]]),
    ["the last note but one", S.edge, [554, 1108]],
    ["it lands on the heap", S.fall[1], CHINA],
    ["it tips back, and touches another", told.TIPS[0], [2650, 5300]],
    ["the hand is off the wheel", S.handsOff, [659, 1318]],
    ...Array.from({ length: 12 }, (_, i) => [`lamp ${i + 1} goes out`, S.lampsOut[0] + Math.pow(i / 11, 0.9) * (S.lampsOut[1] - S.lampsOut[0]), CLICK]),
    ...S.oneMore.map((t, i) => [`one more email, ${i + 1}`, t, [1250, 2000, 3150, 5000]]),
    // (A blow backwards: it ends where the blow was, 0.51 s into the recording. How fast that is played goes by the film.)
    ...C.undo.map((t, i) => [`a mark comes off again, ${i + 1}`, t, [180, 500, 1250, 3150], 0.16, blow(i)]),
    ["day breaks", S.day, [60, 1175, 5000]],
    ["the last tile lies", S.laid, D6],
    ["a tap on the button", S.nTap, TAP],
    ["it is sent", S.nSent, [330, 659, 988]],
    ["the reply", S.nReply, A5],
    ["the time is picked", S.nPick, TAP],
    ["the question", S.nAsk, D5],
    ["the answer", S.nAnswer, A5],
    ["a hand on the card", told.TOUCHES.card, [1175, 2350, 4700]],
    ["the booking fills itself in", S.nFill[0], [294, 1000, 2000]],
    ["the quote fills itself in", S.nFill[1], [294, 1000, 2000]],
    ["the invoice fills itself in", S.nFill[2], [294, 1000, 2000]],
    ["it is booked", S.nStamp[0], TAP],
    ["a finger on the round button", told.TOUCHES.button, [180, 370, 560]],
    ["it is accepted", S.nStamp[1], TAP],
    ["it is paid", S.nStamp[2], TAP],
    ["the review", S.nReview, D5],
    ...S.nStars.map((t, i) => [`star ${i + 1}`, t, [D5, FS5, A5, D6, [1480, 2960]][i]]),
    ["a thank-you", S.nThanks, A5],
    ["the year is round", C.year[4], [1175, 1480]],
    ["the reminder", S.nRemind, A5],
    ["booked again", S.nBooked, TAP],
    ["the laptop is shut", told.TOUCHES.lid, [110, 220, 440, 940]],
    ["the lamp is put out", S.nLamp, CLICK],
    ["an evening's enquiry is answered", told.LATE[0], [587, 1175]],
    ["and its second key", told.LATE[1], [740, 1480]],
  ].filter(([, t]) => has(t));
  let worst = Infinity;
  for (const [what, t, f, long, at] of EVENTS) {
    const h = struck(t, f, long, at, at && when(t));
    worst = Math.min(worst, h.up);
    if (h.up < 3) ok(false, `${what} at ${t.toFixed(2)} s: ${h.up.toFixed(1)} dB over what was there before`);
    else console.log(`  ${what.padEnd(32)} ${t.toFixed(2).padStart(7)} s  +${h.up.toFixed(0).padStart(2)} dB at ${String(h.f).padStart(5)} Hz, loudest ${String(h.late).padStart(3)} ms after`);
  }
  if (EVENTS.length) ok(worst >= 3, `${EVENTS.length} events are heard as they happen (the faintest ${worst.toFixed(1)} dB over what it comes out of)`);

  {
    // One hand, by day: never louder than the line's own beat. (What a touch, or a beat, adds by itself: octave by octave, where any loudspeaker has them, the 90 ms from it on less what was there just before.)
    const there = (f, a, z) => band(f, 1.4, a, z).reduce((s, v, _, e) => s + (v * v) / e.length, 0);
    const adds = (w) => db(Math.sqrt([250, 500, 1000, 2000, 4000].reduce((s, f) => s + Math.max(0, there(f, w, w + 0.09) - there(f, w - 0.1, w - 0.01)), 0)));
    const beats = told.notes.filter(([, , , , , on, T]) => on === "pluck" && T > 98).map(([w]) => adds(w)).sort((a, b) => a - b);
    const hand = Object.values(told.TOUCHES).filter(has).map((t) => adds(when(t)));
    const beat = beats[beats.length >> 1];
    if (beats.length > 4 && hand.length) ok(Math.max(...hand) < beat, `a hand by day is softer than the line's own beat: ${hand.map((v) => (beat - v).toFixed(0)).join(", ")} dB under it`);
  }

  if (has(-W.from - 0.2) && has(0.2)) {
    // The wave over the empty board: from the left to the right, and quiet after it.
    const all = (...a) => Math.sqrt(band(...a).reduce((s, v) => s + v * v, 0));
    const side = (a, z) => db(all(4200, 0.8, when(a), when(z), [right])) - db(all(4200, 0.8, when(a), when(z), [left]));
    const [a, b, c] = [side(-W.from + 0.05, -W.from + 0.4), side(-1.25, -0.85), side(-W.to - 0.45, -W.to - 0.05)];
    const during = band(4200, 0.8, when(-W.from + 0.2), when(-W.to - 0.2)).reduce((s, v) => s + v, 0) / ((W.from - W.to - 0.4) * 200);
    const after = band(4200, 0.8, when(-0.12), when(0.18)).reduce((s, v) => s + v, 0) / 60;
    ok(a < b && b < c && a < -2 && c > 2, `the board wakes from its left to its right (${a.toFixed(1)}, ${b.toFixed(1)}, ${c.toFixed(1)} dB to the right)`);
    ok(db(during) - db(after) > 6, `and is quiet again before its title comes (${(db(during) - db(after)).toFixed(0)} dB)`);
  }
  if (has(130) && has(142)) {
    // The year: each part of it is heard where the picture has it, over what the others have there.
    // (Counted as the bubble does: 1 is March, 2 June, 3 September, 4 December.)
    const y = C.year;
    const at = (n) => when(y[Math.floor(n)] + (n % 1) * (y[Math.floor(n) + 1] - y[Math.floor(n)]));
    const over = (f, q, a, z) => mean(f, q, at(a), at(z));
    const [flowers, green, winter, gold, bare] = [[0.2, 0.6], [1.35, 1.65], [2.15, 2.5], [2.85, 3.15], [3.25, 3.6]];
    for (const [what, [f, q], here, ...others] of [
      // (Where each of the recordings is strongest beside the others.)
      ["the cicadas over the flowers", [8500, 1.5], flowers, winter, green],
      ["the wind in the green", [3300, 2], green, flowers],
      ["the winter's rain", [2500, 2], winter, flowers, green],
      ["the winter's wind", [250, 3], winter, flowers, green, gold],
      ["the gold blown over the floor", [11000, 2], gold, green, winter],
      ["a bird on the bare branches", [3300, 5], bare, winter, green],
    ]) {
      const by = over(f, q, ...here) - Math.max(...others.map((o) => over(f, q, ...o)));
      ok(by > 3, `${what}: ${by.toFixed(0)} dB over the rest of the year (at ${f} Hz)`);
    }
    // And everyone else's: a run of china down the line, one touch for each tile that comes round, each at a pitch of its own.
    const by = C.names.map((t, i) => struck(t, 440 * 2 ** ((told.NAMES[i % told.NAMES.length] - 69) / 12)).up).sort((a, b) => a - b);
    const half = by[by.length >> 1];
    ok(half > 3 && half < 16, `${C.names.length} tiles come round with other names, half of them ${half.toFixed(0)} dB or more over the moment before, at their own pitch: there, and soft`);
  }
  if (has(146) && has(151)) {
    // The last sun goes up over the person: the chord swells with it, and never in one stroke. (Nothing under 250 Hz is counted.)
    const m = (f, a, z) => mean(f, 0.6, when(a), when(z));
    // (Wide enough that it doesn't matter which chord it comes over.)
    const low = m(420, 149.9, 150.7) - m(420, 147.2, 148.5);
    const high = m(900, 149.9, 150.7) - m(900, 147.2, 148.5);
    const swell = Array.from({ length: 20 }, (_, i) => mean(420, 0.6, when(148) + i * 0.1, when(148) + 0.1 + i * 0.1));
    const step = Math.max(...swell.slice(1).map((v, i) => v - swell[i]));
    ok(low > 1 && high > 1 && low < 16 && step < 5, `the last sun: a chord swells as the light goes up, by ${low.toFixed(0)} dB round 420 Hz and ${high.toFixed(0)} dB round 900 Hz, never more than ${step.toFixed(1)} dB in a tenth of a second`);
  }
  if (has(146) && has(157)) {
    // The petals over the floor: heard, and no more than that (the year's leaves are stronger).
    const m = (a, z) => mean(6200, 2, when(a), when(z));
    const [no, yes] = [m(146.4, 147.9), m(154.4, 155.6)];
    ok(yes - no > 3, `the petals blow over the floor: ${(yes - no).toFixed(0)} dB over the evening before them (at 6200 Hz)`);
    if (has(130)) {
      const gold = m(C.year[2] + 0.85 * (C.year[3] - C.year[2]), C.year[3] + 0.15 * (C.year[4] - C.year[3]));
      ok(gold - yes > 6, `and more softly than the year's leaves (${(gold - yes).toFixed(0)} dB)`);
    }
  }
}

if (HOW === "stops" || HOW === "played") {
  // Where the film stands: by night the music does too; by day it goes on.
  const stands = [];
  for (let i = 1, from = -1; i < told.times.length; i++) {
    const still = Math.abs(told.times[i] - told.times[i - 1]) < 0.0012;
    if (still && from < 0) from = i;
    if ((!still || i === told.times.length - 1) && from >= 0) {
      if ((i - from) / 60 > 1.9 && told.times[from] < 159) stands.push([told.times[from], from / 60, i / 60]);
      from = -1;
    }
  }
  const struckIn = (a, z) => told.notes.filter(([t, what, n]) => t > a && t < z && n !== null && !/^(flap|tick)/.test(what)).length;
  for (const [T, a, z] of stands) {
    const night = T < S.still + 0.5;
    if (night) {
      const [l0, l1] = [db(rms(a, a + 0.6)), db(rms(z - 0.4, z))];
      // (The film comes to rest gently: what it passes in the first half second still sounds. And the hall's own breath stays.)
      const more = struckIn(a + 0.6, z);
      const need = Math.min(12, 3.2 * (z - a));
      if (T > 1) ok(!more && (l0 - l1 > need || l1 < -38), `it stands at ${T.toFixed(1)} s for ${(z - a).toFixed(1)} s, and falls still: ${l0.toFixed(0)} to ${l1.toFixed(0)} dB${more ? `, but ${more} notes are struck` : ""}`);
    } else if (T > S.day) {
      // (New notes; or the last ones are still held, as the day's first chord is.)
      const more = struckIn(a + 0.2, z);
      const still = db(rms(z - 0.4, z));
      ok(more >= Math.floor((z - a) / 2.2) || still > -36 || T > S.nLamp, `it stands at ${T.toFixed(1)} s for ${(z - a).toFixed(1)} s, and plays on (${more} notes; ${still.toFixed(0)} dB as it goes on)`);
    }
  }
  if (!BARE) {
    // Over the presses it is morning outside, and a little of it comes in: nothing else is heard in the middle while the film stands.
    const [comes, day, dusk, gone] = told.MORNING;
    const still = (a, z) => stands.filter(([T]) => T > a && T < z).map(([, , end]) => mean(700, 1.4, end - 0.6, end));
    const [open, shut] = [still(day - 0.3, dusk), [...still(S.up, comes), ...still(gone, S.handsOff)]];
    if (open.length && shut.length) {
      const by = Math.min(...open) - Math.max(...shut);
      ok(by > 3 && Math.max(...open) < -40, `over the presses there is a little of the morning outside: ${by.toFixed(0)} dB more round 700 Hz where the film stands than by night (${Math.max(...open).toFixed(0)} dB at most)`);
    }
  }
}

if (HOW !== "back" && HOW !== "jumps" && has(S.still + 0.4) && has(S.tremble - 0.05)) {
  // (From half a second after the last lamp to the first tile that trembles, as long as that is; the film may be quick there.)
  const [a, z] = [Math.min(when(S.still) + 0.35, when(S.tremble) - 0.08), when(S.tremble) - 0.03];
  ok(db(rms(a, z)) < -66, `the turn is silent: ${db(rms(a, z)).toFixed(0)} dB for ${(z - a).toFixed(1)} s, up to second ${S.tremble}`);
}
if (HOW === "pace" && !BARE && !ONLY) {
  const soon = Object.entries(told.ahead).sort((a, b) => a[1] - b[1]);
  ok(soon[0][1] >= 8, `every recording is asked for at least ${soon[0][1]} s of film before its first note (${soon.slice(0, 3).map(([k, v]) => `${k} ${v}`).join(", ")})`);
}
// (By itself it never needs more than the forty it is allowed; hurried, some are still on their way out.)
const MOST = /^(pace|played|stops)$/.test(HOW) ? 42 : 60;
ok(told.most <= MOST && told.crowded < 4, `never more than ${told.most} voices at once, and more than 40 for ${told.crowded.toFixed(1)} s in all`);
if (HOW !== "pace" && HOW !== "back" && HOW !== "jumps") {
  const tail = db(rms(heard - 0.5, heard));
  ok(tail < -60, `after the end it goes: ${tail.toFixed(0)} dB, 14 s after it`);
}
let top = 0;
for (const d of [left, right]) for (const v of d) top = Math.max(top, Math.abs(v));
ok(top < 0.89, `it never clips: at most ${db(top).toFixed(1)} dB`);
{
  const most = Math.max(...told.taken);
  const at = told.taken.indexOf(most) / 50;
  const long = told.taken.filter((v) => v > 3).length / 50;
  ok(most < 9 && long < 3, `what holds it together takes ${most.toFixed(1)} dB off at most (at ${(told.times[Math.min(told.times.length - 1, Math.round(at * 60))] ?? 0).toFixed(1)} s), and more than 3 dB for ${long.toFixed(1)} s in all`);
}
const loud = db(rms(Math.max(0, when(Math.max(0, FROM))), heard));
ok(loud > -34 && loud < -14, `it is as loud as other films on the web, or a little quieter: ${loud.toFixed(0)} dB on average`);
ok(!errs.length, `no errors${errs.length ? `: ${errs[0]}` : ""}`);
process.exit(bad ? 1 : 0);
