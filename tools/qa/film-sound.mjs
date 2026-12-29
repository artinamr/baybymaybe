// The story's score, played into a file and listened to (needs no site build: the modules are taken from the
// project as they are, and the recordings from public/story/sound/). The film runs, and the score plays to it as it
// does on the page, into an OfflineAudioContext. How it runs (--how):
//   pace    from its way in to its end, a second to a second (this is the one that is checked note by note)
//   played  as it plays by itself: its own pace, and its holds
//   fast    as fast as it can be scrolled (timeline.ts, capAt)
//   stops   at its own pace, and five seconds' stop at every composed frame
//   back    through the three presses, back again, and on; and back out of the day into the night
//   jumps   here and there, and the sound off and on again
// Then, by how it ran:
//   every event that has a sound of its own is heard, there and then, over what else is playing
//   by night it falls still where the film stands; by day it plays on
//   the turn is silent: nothing at all between the wheel's last tooth and the first tile that trembles
//   never too many voices at once; none that hangs on; no click where one is let go
//   it never clips, and it is neither lost nor a shout beside other sites' films
// usage: node tools/qa/film-sound.mjs [--how pace] [--wav file.wav] [--notes file.json] [--from s] [--to s] [--bare]
//        [--film public/story/film.json]
//        (--bare: before any recording has come: plain voices in their place)
//        (exit code 1 on a failure; the WAV and the notes are what tools/sound/roll.py draws)
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import puppeteer from "puppeteer-core";

const require = createRequire(import.meta.url);
const ts = require("typescript");
const ROOT = path.resolve(import.meta.dirname, "../..");
const arg = (name, or) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : or);
const HOW = arg("--how", "pace");
const BARE = process.argv.includes("--bare");
const [FROM, TO] = [+arg("--from", -4), +arg("--to", 160)];
const RATE = 48000;

/* ---- the modules, straight from their TypeScript; and the recordings ----------------------------- */
const server = http.createServer((q, r) => {
  const p = decodeURIComponent(new URL(q.url, "http://x").pathname);
  if (p === "/") return r.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>score</title>");
  if (p === "/favicon.ico") return r.writeHead(204).end();
  if (/^\/story\/sound\/[\w.]+\.mp3$/.test(p)) {
    const f = path.join(ROOT, "public", p);
    if (!fs.existsSync(f)) return r.writeHead(404).end();
    return r.writeHead(200, { "content-type": "audio/mpeg" }).end(fs.readFileSync(f));
  }
  const f = path.join(ROOT, p.replace(/^\/m\//, "").replace(/\.js$/, ".ts"));
  if (!p.startsWith("/m/") || !f.startsWith(ROOT) || !fs.existsSync(f)) return r.writeHead(404).end();
  const js = ts
    .transpileModule(fs.readFileSync(f, "utf8"), { compilerOptions: { target: "ES2022", module: "ESNext" } })
    .outputText.replace(/from "(\.[^"]*)"/g, 'from "$1.js"')
    .replace(/from "@\/([^"]*)"/g, 'from "/m/$1.js"');
  r.writeHead(200, { "content-type": "text/javascript" }).end(js);
});
await new Promise((done) => server.listen(0, "127.0.0.1", done));

const film = arg("--film", path.join(ROOT, "public/story/film.json"));
const counts = fs.existsSync(film) ? JSON.parse(fs.readFileSync(film, "utf8")).counts : undefined;
const win = process.platform === "win32";
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium"), headless: true, protocolTimeout: 900000, args: ["--no-sandbox"] });
const errs = [];
let left, right, told;
try {
  const page = await browser.newPage();
  page.on("pageerror", (e) => errs.push(String(e)));
  page.on("console", (m) => ["error", "warn"].includes(m.type()) && errs.push(m.text()));
  await page.evaluateOnNewDocument(() => (window.process = { env: {} }));
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  const took = Date.now();
  told = await page.evaluate(
    async (HOW, FROM, TO, RATE, BARE, counts) => {
      const [{ Score }, tallyM, script, tl] = await Promise.all(["audio", "tally", "script"].map((n) => import(`/m/components/story/film/${n}.js`)).concat(import("/m/components/story/timeline.js")));
      const { FILM_LEN, RESTS, SPANS, capAt, dwellAt, journey, travelDuration } = tl;
      // (The same every time.)
      let seed = 7;
      Math.random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
      tallyM.follow(counts);
      const DT = 1 / 60;
      /** The second of film at a point of the scroll. */
      const second = (P) => {
        let [a, z] = [0, 160];
        for (let i = 0; i < 44; i++) ((a + z) / 2 >= 160 || script.at((a + z) / 2) >= P ? (z = (a + z) / 2) : (a = (a + z) / 2));
        return z;
      };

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
      const travel = (a, b, by = 1) => {
        const ms = travelDuration(Math.min(a, b), Math.max(a, b)) / by;
        for (let k = 1; k <= ms / 1000 / DT; k++) follow(a + (b - a) * journey((k * DT * 1000) / ms, ms));
      };
      const put = (P) => ((s.x = P), (s.v = 0));
      if (HOW === "pace") {
        for (let k = 0; k * DT < TO - FROM - 0.02; k++) {
          const t = FROM + k * DT;
          run.push(t < 0 ? { way: t } : { P: Math.min(FILM_LEN, script.at(t)) });
        }
      } else if (HOW === "played" || HOW === "stops") {
        way();
        // (The scroll takes the film over from the way in, in its stride: clock.ts, roll.)
        const v = script.at(1);
        const from = Math.min(RESTS[1] * 0.5, (2 * v) / 4.2);
        const dur = Math.min(12, Math.max(1, (1.1 * (RESTS[1] - from)) / v));
        const by = (v * dur) / (RESTS[1] - from);
        s.v = v;
        for (let k = 1; k <= dur / DT; k++) {
          const t = (k * DT) / dur;
          follow(from + (RESTS[1] - from) * (by * t * (1 - t) * (1 - t) + t * t * (3 - 2 * t)));
        }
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
        put(a);
        travel(a, b, 1.3);
        stand(b, 1);
        travel(b, a, 1.3);
        stand(a, 1);
        travel(a, b, 1.3);
        put(c);
        travel(c, d, 1.3);
        stand(d, 1);
        travel(d, c, 1.3);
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
      const ctx = new OfflineAudioContext(2, Math.ceil(length * RATE), RATE);
      const score = new Score();
      const tally = new tallyM.Tally();
      score.attach(ctx);
      if (!BARE) await score.ready();
      const { HELD } = await import("/m/components/story/film/music.js");
      const notes = [];
      /** What is held: how strong it is, ten times a second. */
      const lines = {};
      let k = 0;
      let T = 0;
      score.band.heard = (e) => notes.push([+e.at.toFixed(4), e.what, e.note, +e.v.toFixed(4), +e.hold.toFixed(3), e.on, +T.toFixed(3)]);
      score.setOn(true);
      const times = [];
      let [most, mostAt, worstAt] = [0, 0, 0];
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
          if (f.off && score.on) score.setOn(false);
          if (!f.off && !score.on) score.setOn(true);
          score.update(f.P, tally, DT);
        }
        const ms = performance.now() - t0;
        spent += ms;
        times.push(+T.toFixed(4));
        const sounding = score.band.voices.filter((v) => v.from <= ctx.currentTime && v.until > ctx.currentTime).length;
        if (sounding > most) [most, mostAt] = [sounding, T];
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
      window.sound = [buf.getChannelData(0), buf.getChannelData(1)];
      const { SECONDS, COUNTS, LAMPS_ON, BOARD_WAKES } = script;
      return {
        length: buf.length, times, notes, lines: Object.values(lines), most, mostAt, spent: spent / run.length, worst, worstAt, voices: score.band.voices.map((v) => [v.from, v.until]),
        SECONDS, COUNTS: { ...COUNTS, ...counts }, LAMPS_ON, BOARD_WAKES, RESTS: RESTS.map(second),
      };
    },
    HOW,
    FROM,
    TO,
    RATE,
    BARE,
    counts
  );
  // (Handed over in pieces: a message to the browser has its limits.)
  const channel = async (c) => {
    const out = new Float32Array(told.length);
    for (let a = 0; a < told.length; a += 1 << 20) {
      const s = await page.evaluate(
        (c, a, z) => {
          const u = new Uint8Array(window.sound[c].slice(a, z).buffer);
          let t = "";
          for (let i = 0; i < u.length; i += 32768) t += String.fromCharCode(...u.subarray(i, i + 32768));
          return btoa(t);
        },
        c,
        a,
        Math.min(told.length, a + (1 << 20))
      );
      const b = Buffer.from(s, "base64");
      out.set(new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), a);
    }
    return out;
  };
  left = await channel(0);
  right = await channel(1);
  console.log(`${HOW}: ${(told.length / RATE).toFixed(0)} s, played in ${((Date.now() - took) / 1000).toFixed(0)} s; ${told.notes.length} notes and things, ${told.most} voices at once at most (at ${told.mostAt.toFixed(1)} s); ${told.spent.toFixed(2)} ms a frame, ${told.worst.toFixed(0)} at worst (at ${told.worstAt.toFixed(1)} s)`);
} finally {
  await browser.close();
  server.close();
}

/* ---- listening ---------------------------------------------------------------------------------- */
let bad = 0;
const ok = (yes, what) => {
  console.log(`${yes ? "PASS" : "FAIL"} ${what}`);
  if (!yes) bad++;
};
const wav = arg("--wav");
if (wav) {
  const n = left.length;
  const b = Buffer.alloc(44 + n * 6);
  b.write("RIFF", 0);
  b.writeUInt32LE(36 + n * 6, 4);
  b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(2, 22);
  b.writeUInt32LE(RATE, 24);
  b.writeUInt32LE(RATE * 6, 28);
  b.writeUInt16LE(6, 32);
  b.writeUInt16LE(24, 34);
  b.write("data", 36);
  b.writeUInt32LE(n * 6, 40);
  const s24 = (v) => Math.round(Math.max(-1, Math.min(1, v)) * 8388607);
  for (let i = 0; i < n; i++) {
    b.writeIntLE(s24(left[i]), 44 + i * 6, 3);
    b.writeIntLE(s24(right[i]), 47 + i * 6, 3);
  }
  fs.writeFileSync(wav, b);
}
if (arg("--notes")) fs.writeFileSync(arg("--notes"), JSON.stringify({ how: HOW, dt: 1 / 60, times: told.times, notes: told.notes, lines: told.lines, rests: told.RESTS }));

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
 * (at their loudest) than the 60 ms before (dB). The band that says it most clearly counts, if it is one that can be heard
 * at all beside the others; and when, after `t`, it is at its loudest there.
 */
function struck(t, bands, long = 0.11) {
  const at = when(t);
  const all = db(rms(at, at + long));
  let best = { up: -99, late: 0, f: 0 };
  for (const f of [bands].flat()) {
    const e = band(f, 1.6, at - 0.06, at + long);
    const before = Math.max(...e.slice(0, 11), 1e-6);
    const after = e.slice(12);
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

if (HOW === "pace" || HOW === "played") {
  /** What is struck, and where in the spectrum it sounds (the recordings themselves were looked at for that). */
  const [CLICK, TAP, CHINA, TICK] = [[3150, 8000, 12000], [2000, 5000, 8000], [2000, 5000, 8000], [1250, 3150]];
  const [D5, FS5, A5, D6] = [[587, 3150], [740, 1480, 3700], [880, 1310, 2600], [1175, 2350]];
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
    ["the hand is off the wheel", S.handsOff, [659, 1318]],
    ...Array.from({ length: 12 }, (_, i) => [`lamp ${i + 1} goes out`, S.lampsOut[0] + Math.pow(i / 11, 0.9) * (S.lampsOut[1] - S.lampsOut[0]), CLICK]),
    ...S.oneMore.map((t, i) => [`one more email, ${i + 1}`, t, [1250, 2000, 3150, 5000]]),
    ...C.undo.map((t, i) => [`a mark comes off again, ${i + 1}`, t + 0.27, [500, 1250, 3150, 5000], 0.2]),
    ["day breaks", S.day, [60, 1175, 5000]],
    ["the last tile lies", S.laid, D6],
    ["a tap on the button", S.nTap, TAP],
    ["it is sent", S.nSent, [294, 587]],
    ["the reply", S.nReply, A5],
    ["the time is picked", S.nPick, TAP],
    ["the question", S.nAsk, D5],
    ["the answer", S.nAnswer, A5],
    ["the booking fills itself in", S.nFill[0], [294, 1000, 2000]],
    ["the quote fills itself in", S.nFill[1], [294, 1000, 2000]],
    ["the invoice fills itself in", S.nFill[2], [294, 1000, 2000]],
    ["it is booked", S.nStamp[0], TAP],
    ["it is accepted", S.nStamp[1], TAP],
    ["it is paid", S.nStamp[2], TAP],
    ["the review", S.nReview, D5],
    ...S.nStars.map((t, i) => [`star ${i + 1}`, t, [D5, FS5, A5, D6, [1480, 2960]][i]]),
    ["a thank-you", S.nThanks, A5],
    ["the year is round", C.year[4], [1175, 1480]],
    ["the reminder", S.nRemind, A5],
    ["booked again", S.nBooked, TAP],
    ["the lamp is put out", S.nLamp, CLICK],
  ].filter(([, t]) => has(t));
  let worst = Infinity;
  for (const [what, t, f, long] of EVENTS) {
    const h = struck(t, f, long);
    worst = Math.min(worst, h.up);
    if (h.up < 3) ok(false, `${what} at ${t.toFixed(2)} s: ${h.up.toFixed(1)} dB over what was there before`);
    else console.log(`  ${what.padEnd(32)} ${t.toFixed(2).padStart(7)} s  +${h.up.toFixed(0).padStart(2)} dB at ${String(h.f).padStart(5)} Hz, loudest ${String(h.late).padStart(3)} ms after`);
  }
  if (EVENTS.length) ok(worst >= 3, `${EVENTS.length} events are heard as they happen (the faintest ${worst.toFixed(1)} dB over what it comes out of)`);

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
      ["the winter's wind", [160, 2], winter, flowers, green, gold],
      ["the gold blown over the floor", [11000, 2], gold, green, winter],
      ["a bird on the bare branches", [3300, 5], bare, winter, green],
    ]) {
      const by = over(f, q, ...here) - Math.max(...others.map((o) => over(f, q, ...o)));
      ok(by > 3, `${what}: ${by.toFixed(0)} dB over the rest of the year (at ${f} Hz)`);
    }
    // And everyone else's: a run of china down the line, one touch for each tile that comes round.
    const run = (a, z) => db(Math.sqrt(C.names.flatMap((t) => [...band(2400, 1, when(t) + a, when(t) + z)]).reduce((s, v, _, e) => s + (v * v) / e.length, 0)));
    const by = run(0.02, 0.05) - run(-0.025, 0.005);
    ok(by > 2 && by < 16, `${C.names.length} tiles come round with other names, ${by.toFixed(0)} dB over the moment before each (at 2400 Hz): there, and soft`);
  }
  if (has(146) && has(151)) {
    // The last sun goes up over the person: the chord swells with it, and never in one stroke. (Nothing under 250 Hz is counted.)
    const m = (f, a, z) => mean(f, 1.4, when(a), when(z));
    const low = m(330, 149.9, 150.7) - m(330, 147.2, 148.5);
    const high = m(620, 149.9, 150.7) - m(620, 147.2, 148.5);
    const swell = Array.from({ length: 20 }, (_, i) => mean(330, 0.8, when(148) + i * 0.1, when(148) + 0.1 + i * 0.1));
    const step = Math.max(...swell.slice(1).map((v, i) => v - swell[i]));
    ok(low > 1 && high > 1 && low < 16 && step < 5, `the last sun: a chord swells as the light goes up, by ${low.toFixed(0)} dB at 330 Hz and ${high.toFixed(0)} dB at 620 Hz, never more than ${step.toFixed(1)} dB in a tenth of a second`);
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
      const more = struckIn(a + 0.15, z);
      const need = Math.min(12, 3.2 * (z - a));
      if (T > 1) ok(!more && (l0 - l1 > need || l1 < -50), `it stands at ${T.toFixed(1)} s for ${(z - a).toFixed(1)} s, and falls still: ${l0.toFixed(0)} to ${l1.toFixed(0)} dB${more ? `, but ${more} notes are struck` : ""}`);
    } else if (T > S.day) {
      const more = struckIn(a + 0.2, z);
      ok(more >= Math.floor((z - a) / 2.2) || T > S.nLamp, `it stands at ${T.toFixed(1)} s for ${(z - a).toFixed(1)} s, and plays on (${more} notes)`);
    }
  }
}

if (has(S.still + 0.4) && has(S.tremble - 0.05)) {
  // (From half a second after the last lamp to the first tile that trembles, as long as that is; the film may be quick there.)
  const [a, z] = [Math.min(when(S.still) + 0.35, when(S.tremble) - 0.08), when(S.tremble) - 0.03];
  ok(db(rms(a, z)) < -66, `the turn is silent: ${db(rms(a, z)).toFixed(0)} dB for ${(z - a).toFixed(1)} s, up to second ${S.tremble}`);
}
ok(told.most <= 48, `never more than ${told.most} voices at once`);
if (HOW !== "pace" && HOW !== "back" && HOW !== "jumps") {
  const tail = db(rms(heard - 0.5, heard));
  ok(tail < -60, `after the end it goes: ${tail.toFixed(0)} dB, 14 s after it`);
}
let top = 0;
for (const d of [left, right]) for (const v of d) top = Math.max(top, Math.abs(v));
ok(top < 0.89, `it never clips: at most ${db(top).toFixed(1)} dB`);
const loud = db(rms(Math.max(0, when(Math.max(0, FROM))), heard));
ok(loud > -34 && loud < -14, `it is as loud as other films on the web, or a little quieter: ${loud.toFixed(0)} dB on average`);
ok(!errs.length, `no errors${errs.length ? `: ${errs[0]}` : ""}`);
process.exit(bad ? 1 : 0);
