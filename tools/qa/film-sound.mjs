// The story's score, played into a file and listened to (needs no site build: the modules are taken from the
// project as they are). The film runs from its way in to its end, a second to a second, and the score plays to
// it as it does on the page, into an OfflineAudioContext. Then:
//   every event that has a sound of its own is heard, there and then, over what else is playing
//   the turn is silent: nothing at all between the wheel's last tooth and the first tile that trembles
//   it never clips, and it is neither lost nor a shout beside other sites' films
// usage: node tools/qa/film-sound.mjs [--wav file.wav] [--from s] [--to s] [--film public/story/film.json]
//        (exit code 1 on a failure; a WAV can be laid under a recording of the film)
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import puppeteer from "puppeteer-core";

const require = createRequire(import.meta.url);
const ts = require("typescript");
const ROOT = path.resolve(import.meta.dirname, "../..");
const arg = (name, or) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : or);
const [FROM, TO] = [+arg("--from", -4), +arg("--to", 160)];
const RATE = 48000;

/* ---- the modules, straight from their TypeScript ------------------------------------------------ */
const server = http.createServer((q, r) => {
  const p = decodeURIComponent(new URL(q.url, "http://x").pathname);
  if (p === "/") return r.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>score</title>");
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
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium"), headless: true, protocolTimeout: 600000, args: ["--no-sandbox"] });
const errs = [];
let left, right, told;
try {
  const page = await browser.newPage();
  page.on("pageerror", (e) => errs.push(String(e)));
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  const took = Date.now();
  told = await page.evaluate(
    async (FROM, TO, RATE, counts) => {
      const [{ Score }, tallyM, script, { FILM_LEN }] = await Promise.all(["audio", "tally", "script"].map((n) => import(`/m/components/story/film/${n}.js`)).concat(import("/m/components/story/timeline.js")));
      // (The same every time.)
      let seed = 7;
      Math.random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
      tallyM.follow(counts);
      const ctx = new OfflineAudioContext(2, Math.ceil((TO - FROM) * RATE), RATE);
      const score = new Score();
      const tally = new tallyM.Tally();
      score.attach(ctx);
      score.setOn(true);
      const DT = 1 / 60;
      const step = (k) => {
        const t = FROM + k * DT;
        if (t < 0) {
          tally.t = 0;
          // (The way in: how long it has been going, and how long it still has.)
          score.before(t + 4, t);
          score.update(0, tally, DT);
        } else {
          const P = Math.min(FILM_LEN, script.at(t));
          tally.t = t;
          tally.update(P, DT);
          score.update(P, tally, DT);
        }
      };
      const next = (k) => {
        const at = k * DT;
        if (at >= TO - FROM - 0.02) return;
        void ctx.suspend(at).then(() => {
          step(k);
          next(k + 1);
          void ctx.resume();
        });
      };
      step(0);
      next(1);
      const buf = await ctx.startRendering();
      window.sound = [buf.getChannelData(0), buf.getChannelData(1)];
      const { SECONDS, COUNTS, LAMPS_ON, BOARD_WAKES } = script;
      return { length: buf.length, SECONDS, COUNTS: { ...COUNTS, ...counts }, LAMPS_ON, BOARD_WAKES };
    },
    FROM,
    TO,
    RATE,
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
  console.log(`${(told.length / RATE).toFixed(0)} s of film played in ${((Date.now() - took) / 1000).toFixed(0)} s`);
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
  const b = Buffer.alloc(44 + n * 4);
  b.write("RIFF", 0);
  b.writeUInt32LE(36 + n * 4, 4);
  b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(2, 22);
  b.writeUInt32LE(RATE, 24);
  b.writeUInt32LE(RATE * 4, 28);
  b.writeUInt16LE(4, 32);
  b.writeUInt16LE(16, 34);
  b.write("data", 36);
  b.writeUInt32LE(n * 4, 40);
  const s16 = (v) => Math.round(Math.max(-1, Math.min(1, v)) * 32767);
  for (let i = 0; i < n; i++) {
    b.writeInt16LE(s16(left[i]), 44 + i * 4);
    b.writeInt16LE(s16(right[i]), 46 + i * 4);
  }
  fs.writeFileSync(wav, b);
}
const db = (v) => 20 * Math.log10(Math.max(1e-9, v));
const at = (t) => Math.round((t - FROM) * RATE);
const rms = (a, z) => {
  let s = 0;
  for (let i = Math.max(0, at(a)); i < Math.min(left.length, at(z)); i++) s += left[i] * left[i] + right[i] * right[i];
  return Math.sqrt(s / Math.max(1, (z - a) * RATE * 2));
};
/** How loud it is in a band round `f`, in steps of 5 ms from `a` to `z` (a band-pass, twice over, then the strength of what is left). */
function band(f, q, a, z, on = [left, right]) {
  const w = (2 * Math.PI * f) / RATE;
  const al = Math.sin(w) / (2 * q);
  const [b0, a1, a2] = [al / (1 + al), (-2 * Math.cos(w)) / (1 + al), (1 - al) / (1 + al)];
  const n = RATE / 200;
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
/**
 * Is something struck at `t`? In the band it lives in, how much louder the 60 ms after it are (at their loudest) than the
 * 60 ms before (dB); and when, after `t`, it is at its loudest.
 */
function struck(t, f, q = 1.2) {
  const e = band(f, q, t - 0.06, t + 0.09);
  const before = Math.max(...e.slice(0, 11), 1e-6);
  const after = e.slice(12, 28);
  const top = Math.max(...after);
  return { up: db(top) - db(before), late: (after.indexOf(top) * 5) };
}

const { SECONDS: S, COUNTS: C, LAMPS_ON: L, BOARD_WAKES: W } = told;
/** What is struck, and where in the spectrum to listen for it. */
const EVENTS = [
  ["the first lamp's switch", L.from - 4, 1900],
  ["the last lamp's switch", L.to - 4, 1900],
  ["the title's flaps", C.board[0], 3600],
  ["the page says 1", C.page[1], 2700],
  ["the page says 3", C.page[3], 2100],
  ["the shutter sticks", S.stuck, 580],
  ["the shutter goes up", S.open, 700],
  ["and is up", S.up, 330],
  ["Sam's tile lands in the tray", S.land, 1500],
  ["a first email on top of it", C.mail[0], 1250],
  ["the spreadsheet", S.stamp[0], 1300],
  ["the quote", S.stamp[1], 1300],
  ["the invoice", S.stamp[2], 1300],
  ["Paid", S.paid, 420],
  ["Sam's tile goes over the edge", S.fall[0], 500],
  ["it lands on the heap", S.fall[1], 2000],
  ["the first lamp goes out", S.lampsOut[0], 2100],
  ["one more email", S.oneMore[1], 1160],
  ["...and the last", S.oneMore[5], 1270],
  ["the last lamp goes out", S.lampsOut[1], 2100],
  ["day breaks", S.day, 60],
  ["a tap on the button", S.nTap, 1800],
  ["the reply", S.nReply, 880],
  ["the time is picked", S.nPick, 1800],
  ["the question", S.nAsk, 660],
  ["it is booked", S.nStamp[0], 1800],
  ["it is accepted", S.nStamp[1], 1800],
  ["it is paid", S.nStamp[2], 988],
  ["the first star", S.nStars[0], 523],
  ["the last star", S.nStars[4], 1047],
  ["the year is round", C.year[4], 1397],
  ["the lamp is put out", S.nLamp, 2700],
].filter(([, t]) => t > FROM + 0.2 && t < TO - 0.2);
let worst = Infinity;
for (const [what, t, f] of EVENTS) {
  const h = struck(t, f);
  worst = Math.min(worst, h.up);
  if (h.up < 3) ok(false, `${what} at ${t.toFixed(2)} s: ${h.up.toFixed(1)} dB over what was there before (at ${f} Hz)`);
  else console.log(`  ${what.padEnd(32)} ${t.toFixed(2).padStart(7)} s  +${h.up.toFixed(0).padStart(2)} dB, loudest ${String(h.late).padStart(2)} ms after`);
}
ok(worst >= 3, `${EVENTS.length} events are heard as they happen (the faintest ${worst.toFixed(1)} dB over what it comes out of)`);

if (FROM <= -W.from) {
  // The wave over the empty board: from the left to the right, and quiet after it.
  const all = (...a) => Math.sqrt(band(...a).reduce((s, v) => s + v * v, 0));
  const side = (a, z) => db(all(3800, 0.8, a, z, [right])) - db(all(3800, 0.8, a, z, [left]));
  const [a, b, c] = [side(-W.from + 0.05, -W.from + 0.45), side(-1.25, -0.85), side(-W.to - 0.5, -W.to - 0.1)];
  const during = band(3800, 0.8, -W.from + 0.2, -W.to - 0.2).reduce((s, v) => s + v, 0) / ((W.from - W.to - 0.4) * 200);
  const after = band(3800, 0.8, -0.25, 0.15).reduce((s, v) => s + v, 0) / 80;
  ok(a < b && b < c && a < -2 && c > 2, `the board wakes from its left to its right (${a.toFixed(1)}, ${b.toFixed(1)}, ${c.toFixed(1)} dB to the right)`);
  ok(db(during) - db(after) > 6, `and is quiet again before its title comes (${(db(during) - db(after)).toFixed(0)} dB)`);
}
if (FROM < 130 && TO > 142) {
  // The year: each part of it is heard where the picture has it, over what the others have there.
  // (Counted as the bubble does: 1 is March, 2 June, 3 September, 4 December.)
  const y = C.year;
  const at = (n) => y[Math.floor(n)] + (n % 1) * (y[Math.floor(n) + 1] - y[Math.floor(n)]);
  const mean = (f, q, a, z) => db(Math.sqrt(band(f, q, at(a), at(z)).reduce((s, v, _, e) => s + (v * v) / e.length, 0)));
  const [flowers, green, winter, gold, bare] = [[0.2, 0.6], [1.35, 1.65], [2.15, 2.5], [2.85, 3.15], [3.25, 3.6]];
  for (const [what, [f, q], here, ...others] of [
    ["the cicadas over the flowers", [5200, 1.5], flowers, winter, green],
    // (Against the year's first breath, before its first bell.)
    ["the wind in the green", [680, 3], green, [0.03, 0.3]],
    ["the winter's rain", [2000, 1.5], winter, flowers, green],
    ["the winter's wind", [640, 6], winter, flowers],
    ["the gold blown over the floor", [6200, 2], gold, green, winter],
    ["a bird on the bare branches", [4400, 4], bare, winter, green],
  ]) {
    const by = mean(f, q, ...here) - Math.max(...others.map((o) => mean(f, q, ...o)));
    ok(by > 3, `${what}: ${by.toFixed(0)} dB over the rest of the year (at ${f} Hz)`);
  }
  // And everyone else's: a run of china down the line, one touch for each tile that comes round.
  const run = (a, z) => db(Math.sqrt(C.names.flatMap((t) => [...band(1700, 1.2, t + a, t + z)]).reduce((s, v, _, e) => s + (v * v) / e.length, 0)));
  const by = run(0.005, 0.035) - run(-0.04, -0.01);
  ok(by > 2.5 && by < 12, `${C.names.length} tiles come round with other names, ${by.toFixed(0)} dB over the moment before each (at 1700 Hz): there, and soft`);
}
if (FROM < 146 && TO > 151) {
  // The last sun goes up over the person: a chord goes up with it. A swell, never a stroke. (On a laptop's loudspeakers too: nothing under 250 Hz is counted.)
  const mean = (f, q, a, z) => db(Math.sqrt(band(f, q, a, z).reduce((s, v, _, e) => s + (v * v) / e.length, 0)));
  const low = mean(330, 1.4, 149.9, 150.7) - mean(330, 1.4, 147.2, 148.6);
  const high = mean(620, 1.4, 149.9, 150.7) - mean(620, 1.4, 147.2, 148.6);
  const swell = Array.from({ length: 24 }, (_, i) => mean(330, 0.8, 147.6 + i * 0.1, 147.7 + i * 0.1));
  const step = Math.max(...swell.slice(1).map((v, i) => v - swell[i]));
  ok(low > 3 && high > 3 && low < 14 && step < 4, `the last sun: a chord swells as the light goes up, by ${low.toFixed(0)} dB at 330 Hz and ${high.toFixed(0)} dB at 620 Hz, never more than ${step.toFixed(1)} dB in a tenth of a second`);
}
if (FROM < 146 && TO > 157) {
  // The petals over the floor: heard, and no more than that (the year's leaves are three times as strong).
  const mean = (f, q, a, z) => db(Math.sqrt(band(f, q, a, z).reduce((s, v, _, e) => s + (v * v) / e.length, 0)));
  const [no, yes] = [mean(6200, 2, 146.4, 147.9), mean(6200, 2, 154.4, 155.6)];
  ok(yes - no > 3, `the petals blow over the floor: ${(yes - no).toFixed(0)} dB over the evening before them (at 6200 Hz)`);
  if (FROM < 130) {
    const gold = mean(6200, 2, C.year[2] + 0.85 * (C.year[3] - C.year[2]), C.year[3] + 0.15 * (C.year[4] - C.year[3]));
    ok(gold - yes > 6, `and more softly than the year's leaves (${(gold - yes).toFixed(0)} dB)`);
  }
}
if (FROM < 84 && TO > 86) ok(db(rms(S.still + 0.5, S.tremble - 0.05)) < -66, `the turn is silent: ${db(rms(S.still + 0.5, S.tremble - 0.05)).toFixed(0)} dB from ${(S.still + 0.5).toFixed(1)} to ${S.tremble} s`);
let top = 0;
for (const d of [left, right]) for (const v of d) top = Math.max(top, Math.abs(v));
ok(top < 0.9, `it never clips: at most ${db(top).toFixed(1)} dB`);
const loud = db(rms(Math.max(0, FROM), TO));
ok(loud > -34 && loud < -14, `it is as loud as other films on the web, or a little quieter: ${loud.toFixed(0)} dB on average`);
ok(!errs.length, `no errors${errs.length ? `: ${errs[0]}` : ""}`);
process.exit(bad ? 1 : 0);
