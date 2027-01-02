// The story's film, played: does the right picture show at the right moment? It runs on any film
// that carries the frame's number as a row of squares (tools/film/standin.py draws them, and says
// how), which are read back off the screen; without them the player's own word is taken.
//
// usage: node tools/qa/film-player.mjs <base> [part,...]      (serve a plain build of out/ first)
//   door    the start screen: what comes in which order, when the lamp first answers, does it swing and does the way in
//           play without a hitch (also with the processor four times as slow), is the scroll held, is there a seam
//   opens   nobody touches it: does it open by itself as far as its first composed frame, and say then what moves it
//   rests   at every rest the frame on the screen is the frame wanted, within one
//   scroll  the wheel thrown as fast as it goes, on and back: frames on time, gaps, how old the oldest was
//   jumps   40 leaps anywhere, once the film is here: how long until the right picture
//   alive   at rest the film breathes by day, as far as each place bears (by night it stands): its value and its speed are
//           continuous, and so is leaving it
//   letgo   "Let go of the wheel.": by night it stands when the reader stops (twenty seconds, one picture); there it goes on by
//           itself, softly; a turn of the wheel takes it over, and letting go gives it back
//   holds   ...and what keeps it: a pause of the reader's own, a label being read, less motion asked for
//   touch   one stroke of a finger, however short, up or down, by night and by day: on to the next composed frame that way,
//           never back to the one it left (a phone, and a laptop with a touch screen); and a finger on a control is no hand on
//           the film: Pause pauses, the sound's button leaves it playing, a chapter's point leads there
//   ends    ...and that it comes to the end by itself, and stops there (FULL=1: all the way from the open hands, 2.5 minutes)
//   still   on a large screen, a laptop's and a phone's: the sharp still of a rest comes, costs nothing, and is gone before the picture moves
//   quiet   what the page lays over the film (dust, the lean, grain; the lamp in the hand) stays under what is noticed at first sight
//   shimmer the camera goes by, the hand stands still: what the lamp adds does not jump about on lattices, spokes and heaps
//   black   never an empty picture: the window given other sizes, leaps, the shutter of every frame checked
//   first   a first visit at 20 Mbit/s: the door, the first picture, the first scroll
//   lean    which of the film's two sizes: by the window (and one that grows), by the line at the door, by a line that dies midway
//   fall    what is left when the browser has less: the video alone, no graphics, reduced motion
// Without a part all of them run, one after another. PASS or FAIL for each; exits 1 on a FAIL.
// (The film's small sums, the living rest's curve and the counters: tools/qa/film-units.mjs.)
// How busy the machine already was is said before each part: its numbers are only fair on a quiet one.
// env: CODEC=av1|hevc|h264|tape, SET=full|light (default: what the player picks) · HUD=1 (words and controls on the picture too)
//      SOUND=1 (the score plays along, to nobody: headless Chrome is mute)
//      W, H, DPR · SEED · MBIT=20 · CPU=4 (door: only with the processor so many times slower) · WHO= (opens: nobody, the wheel or Play) · CHROME=<path>
import { cpus } from "node:os";
import puppeteer from "puppeteer-core";

const [, , base = "http://127.0.0.1:3140", want = "door,opens,rests,scroll,jumps,alive,letgo,holds,ends,still,quiet,shimmer,black,first,lean,fall"] = process.argv;
const parts = want.split(",");
const env = process.env;
const W = +(env.W || 1920);
const H = +(env.H || 1080);
const DPR = +(env.DPR || 1);
const win = process.platform === "win32";
const CHROME = env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium");
const GL = win ? ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
if (env.SOUND) GL.push("--autoplay-policy=no-user-gesture-required");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
/** The door's two buttons, by their place: with sound, in silence. */
const START = env.SOUND ? 0 : 1;
let fails = 0;
const ok = (c, m) => {
  if (!c) fails++;
  console.log(c ? "PASS" : "FAIL", m);
  return c;
};
const q = (a, p) => (a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(p * a.length))] : NaN);
const spread = (a, d = 0) => `median ${q(a, 0.5).toFixed(d)}, p95 ${q(a, 0.95).toFixed(d)}, worst ${q(a, 1).toFixed(d)}`;

/** How much of the processor others are using, before we begin. */
async function busy() {
  const sum = () => cpus().reduce(([i, t], c) => [i + c.times.idle, t + Object.values(c.times).reduce((a, b) => a + b, 0)], [0, 0]);
  const [i0, t0] = sum();
  await sleep(700);
  const [i1, t1] = sum();
  return 1 - (i1 - i0) / Math.max(1, t1 - t0);
}

async function open(args = GL, size = [W, H, DPR]) {
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, protocolTimeout: 600000, args: ["--no-sandbox", ...args, `--window-size=${size[0]},${size[1]}`], defaultViewport: { width: size[0], height: size[1], deviceScaleFactor: size[2] } });
  const page = await browser.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 200)));
  return { browser, page, errs };
}

/** The film, running in silence from P (nothing but the player at work: `data-st-clean` hides the words, unless HUD). */
async function film(page, P = 0.32, more = "") {
  await page.goto(`${base}/story/?at=${P}${env.HUD ? "" : "&hud=0"}${env.CODEC ? `&codec=${env.CODEC}` : ""}${env.SET ? `&set=${env.SET}` : ""}${more}`, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => window.__story?.frames() > 5, { timeout: 60000, polling: 100 });
  await page.evaluate(() => {
    const S = window.__story;
    const p = S.player;
    window.__sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    window.__raf = () => new Promise((r) => requestAnimationFrame(r));
    // The number on the screen: the squares, read from what was just drawn (-1: no squares to read).
    window.__number = () => {
      const [W, H] = S.reel.doc.size;
      const at = (i) => {
        const [x, y] = p.place((656 + 40 * i) / W, 44 / H);
        const c = p.context;
        const px = new Uint8Array(4);
        const cv = c.canvas;
        c.readPixels(Math.round(x), cv.height - 1 - Math.round(y), 1, 1, c.RGBA, c.UNSIGNED_BYTE, px);
        return (px[0] + px[1] + px[2]) / 3;
      };
      const lit = at(0);
      const dark = at(15);
      if (lit < 110 || lit - dark < 70) return -1;
      const mid = (lit + dark) / 2;
      let n = 0;
      let b = 0;
      for (let i = 1; i < 15; i++) {
        b ^= at(i) > mid ? 1 : 0;
        n = (n << 1) | b;
      }
      return n;
    };
    // Read inside the frame it was drawn in (afterwards the canvas has been handed over and is empty).
    window.__seen = () =>
      new Promise((r) => {
        p.probe = () => {
          p.probe = null;
          // (In a film without numbers a picture can look like one by chance.)
          r(S.numbered === false ? -1 : window.__number());
        };
      });
    // Nothing in the picture? A numbered film says so by its numbers; in any other, somewhere along five lines
    // across it there is something brighter than black.
    window.__blank = () => {
      if (S.numbered) return window.__number() < 0;
      const c = p.context;
      const [w, h] = [c.canvas.width, c.canvas.height];
      const px = new Uint8Array(w * 4);
      let top = 0;
      for (let i = 1; i < 6 && top < 16; i++) {
        c.readPixels(0, Math.round((h * i) / 6), w, 1, c.RGBA, c.UNSIGNED_BYTE, px);
        for (let k = 0; k < px.length; k += 28) top = Math.max(top, px[k], px[k + 1], px[k + 2]);
      }
      return top < 16;
    };
  });
  await page.waitForFunction(() => /^(film|tape)$/.test(window.__story.state().kind) && !window.__story.state().fading, { timeout: 60000, polling: 50 });
  await page.evaluate(async () => (window.__story.numbered = (await window.__seen()) >= 0));
  if (env.SOUND) {
    await page.evaluate(() => document.querySelector(".st-sound").click());
    await page.waitForFunction(() => window.__story.state().sound, { timeout: 5000, polling: 50 });
    await sleep(2500);
  }
}
/** Where the film says "Let go of the wheel.", and from where on it goes by itself (timeline.ts). */
const LET_GO = 15.38;
/** The film as a reader has it: through the door, the way in over, every frame written down (`__log`). */
async function through(calm = false) {
  const o = await open(GL, [1440, 810, 1]);
  const { page } = o;
  if (calm) await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  await page.goto(`${base}/story/${env.CODEC ? `?codec=${env.CODEC}` : ""}`, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => window.__story?.state().ready, { timeout: 60000, polling: 60 });
  await sleep(500);
  await page.evaluate((START) => {
    window.__log = [];
    const f = (now) => {
      requestAnimationFrame(f);
      const s = window.__story.state();
      window.__log.push({ now, P: s.P, Ps: s.Ps, t: s.t, shown: s.shown, playing: s.playing });
      if (window.__log.length > 20000) window.__log.splice(0, 1000);
    };
    requestAnimationFrame(f);
    document.querySelectorAll(".st-door .st-btn")[START]?.click();
  }, START);
  await page.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
  await sleep(300);
  return o;
}
// (All of the film here, which the player itself would only fetch as it goes.)
const all = async (page, s = 90) => {
  await page.evaluate(() => (window.__story.player.ahead = 1e9));
  await page.waitForFunction(
    () => {
      const st = window.__story.state();
      const d = window.__story.reel.doc.streams.find((x) => x.name === st.codec);
      return !d || st.memory.film >= d.bytes * 0.999 || st.memory.film > 1.5e8;
    },
    { timeout: s * 1000, polling: 200 }
  );
};
const what = (s) => `${s.codec}${s.hard ? " (card)" : ""}, canvas ${s.canvas.join("x")}, a frame costs the card ${s.cost.toFixed(1)} ms at 1080p, decodes ${s.fps.toFixed(0)} a second`;

/* ---------------------------------------------------------------------------------------------- */

const run = {
  async door() {
    for (const cpu of process.env.CPU ? [Number(process.env.CPU)] : [1, 4]) {
      const { browser, page, errs } = await open(GL, [1440, 810, 1]);
      const cdp = await page.createCDPSession();
      if (cpu > 1) await cdp.send("Emulation.setCPUThrottlingRate", { rate: cpu });
      const asked = [];
      page.on("request", (r) => /\/story\/(film|door)/.test(r.url()) && asked.push(r.url().split("/story/")[1].replace(/-[0-9a-f]{10}/, "")));
      await page.evaluateOnNewDocument(() => {
        const M = (window.__mark = { shift: 0 });
        new PerformanceObserver((l) => l.getEntries().forEach((e) => (M.words = e.startTime))).observe({ type: "largest-contentful-paint", buffered: true });
        new PerformanceObserver((l) => l.getEntries().forEach((e) => (M.shift += e.value))).observe({ type: "layout-shift", buffered: true });
        const see = () => {
          const d = window.__story?.state().door;
          if (document.documentElement?.hasAttribute("data-st-lit")) M.lit ??= performance.now();
          if (d?.level) M.lamp ??= performance.now();
          if (d?.full) M.all ??= performance.now();
          if (!M.all) requestAnimationFrame(see);
        };
        requestAnimationFrame(see);
      });
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => window.__story, { timeout: 60000, polling: 50 });
      if (!(await page.evaluate(() => !!window.__story.reel.doc.door))) {
        console.log("  this film has no start screen of its own: skipped");
        return void (await browser.close());
      }
      await page.waitForFunction(() => window.__mark.all, { timeout: 60000, polling: 50 });
      const m = await page.evaluate(() => window.__mark);
      const order = asked.filter((u, i) => asked.indexOf(u) === i);
      const at = (k) => order.findIndex((u) => u.includes(k));
      console.log(`  processor at ${cpu === 1 ? "full speed" : `a ${cpu}th`}; asked for in this order: ${order.slice(0, 14).join(", ")}`);
      const first = order.findIndex((u) => /-0+\.bin$/.test(u));
      ok(at("door/") === 0 && first > 0 && first < at("film/door-"), "the still first, then the film's beginning, then the lamp's pictures");
      ok(m.lamp < 3500 * cpu ** 0.5 && m.shift < 0.02, `words after ${(m.words / 1000).toFixed(2)} s, the way in open after ${(m.lit / 1000).toFixed(2)}, the lamp answers after ${(m.lamp / 1000).toFixed(2)}, all its pictures after ${(m.all / 1000).toFixed(2)}; nothing on the page moved (${m.shift.toFixed(3)})`);
      await sleep(900);
      await page.evaluate(() => {
        const log = (window.__log = []);
        let last = 0;
        const f = (now) => {
          requestAnimationFrame(f);
          const s = window.__story.state();
          if (last) log.push([now, now - last, s.door?.angle ?? null, s.kind, s.t, s.shown, s.wanted, scrollY, s.P]);
          last = now;
        };
        requestAnimationFrame(f);
      });
      const cut = () => page.evaluate(() => window.__log.splice(0));
      const late = (L) => `${L.length} frames, gaps (ms) ${spread(L.map((l) => l[1]), 1)}, ${L.filter((l) => l[1] > 25).length} late`;
      const swing = (L) => `${Math.min(...L.map((l) => l[2])).toFixed(1)} to ${Math.max(...L.map((l) => l[2])).toFixed(1)} degrees`;
      await sleep(4000);
      const alone = await cut();
      ok(q(alone.map((l) => l[1]), 0.95) < 25, `left alone it swings ${swing(alone)}: ${late(alone)}`);
      const t0 = Date.now();
      while (Date.now() - t0 < 6000) {
        await page.mouse.move(720 + 560 * Math.sin((Date.now() - t0) / 520), 420);
        await sleep(12);
      }
      const hand = await cut();
      const far = Math.max(...hand.map((l) => Math.abs(l[2])));
      ok(q(hand.map((l) => l[1]), 0.95) < 25 && far > 5 && far <= 16, `a hand to and fro swings it ${swing(hand)}: ${late(hand)}`);
      // In: the lamp hangs straight, the way in plays by itself, and the wheel does nothing until the film has begun.
      const [before, fps] = await page.evaluate(() => [window.__story.reel.before, window.__story.reel.doc.fps]);
      await page.evaluate((START) => document.querySelectorAll(".st-door .st-btn")[START]?.click(), START);
      const go = Date.now();
      while (Date.now() - go < before * 1000 - 500) {
        await page.mouse.wheel({ deltaY: 240 });
        await sleep(60);
      }
      await page.waitForFunction(() => window.__story.state().t > 0.6, { timeout: 15000, polling: 30 }).catch(() => {});
      const over = (await cut()).filter((l) => l[2] === null);
      const way = over.filter((l) => l[4] < 0);
      const took = way.length ? (way[way.length - 1][0] - way[0][0]) / 1000 : 0;
      ok(way.length > 0 && way.every((l) => l[7] === 0 && l[8] === 0), "the wheel, turned all the while, moves nothing until the film has begun");
      ok(Math.abs(took - before) < 0.25 * cpu, `the way in takes ${took.toFixed(2)} s for its ${before.toFixed(2)}: ${late(way)}`);
      // Across the join: each picture the next one or nearly; never back, never a stand-in.
      const steps = over.slice(1).map((l, i) => l[6] - over[i][6]);
      const lag = over.map((l) => Math.abs(l[5] - l[6]));
      ok(over.every((l) => l[3] === "film") && Math.min(...steps) >= -0.001 && q(steps, 1) < 0.12 * fps && q(lag, 0.98) < 1, `from the way in to the film without a seam: only its own pictures, ${((lag.filter((d) => d < 1).length / lag.length) * 100).toFixed(1)}% on time, never back, the longest step ${q(steps, 1).toFixed(1)} of them`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
    // Who asked for less motion: the lamp hangs still, and the film begins with a cut.
    const { browser, page, errs } = await open(GL, [1440, 810, 1]);
    await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
    await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") && window.__story, { timeout: 60000, polling: 50 });
    const r = await page.evaluate(async () => {
      const S = window.__story;
      const raf = () => new Promise((q) => requestAnimationFrame(q));
      const a = [];
      for (let i = 0; i < 60; i++) {
        await raf();
        a.push(S.state().door?.angle ?? 0);
      }
      [...document.querySelectorAll(".st-btn")].pop()?.click();
      const t = [];
      for (let i = 0; i < 40; i++) {
        await raf();
        t.push(S.state().t);
      }
      return [Math.max(...a.map(Math.abs)), Math.min(...t.slice(2)), t[t.length - 1], S.reel.t(S.state().rests[1])];
    });
    ok(r[0] === 0 && r[1] >= -0.001 && Math.abs(r[2] - r[3]) < 0.05 && !errs.length, "less motion asked for: the lamp hangs still, and the film begins with a cut to its first composed picture");
    await browser.close();
  },

  async still() {
    for (const [name, size, phone, places] of [["a large screen", [1440, 810, 2], false, [0.1, 0.35, 0.6, 0.9]], ["a laptop", [1536, 730, 1.25], false, [0.2, 0.75]], ["a phone", [412, 839, 2.625], true, [0.25, 0.7]]])
      if (!(await this.stills(name, size, phone, places))) return void console.log("  this film has no stills: skipped");
  },
  async stills(name, size, phone, places) {
    const { browser, page, errs } = await open(GL, size);
    if (phone) await page.setViewport({ width: size[0], height: size[1], deviceScaleFactor: size[2], isMobile: true, hasTouch: true });
    console.log(`  ${name}, ${size[0]} by ${size[1]} at ${size[2]}:`);
    await film(page, 1.44);
    const some = await page.evaluate((places) => {
      const S = window.__story;
      const items = S.reel.doc.rest?.items ?? [];
      const own = S.state().rests.filter((P) => items.some((i) => Math.abs(i[0] - S.reel.frame(S.reel.t(P))) <= 1.5));
      return own.length ? places.map((k) => own[Math.round(k * (own.length - 1))]) : [];
    }, places);
    if (!some.length) {
      await browser.close();
      return false;
    }
    await page.evaluate(() => {
      const log = (window.__log = []);
      let last = 0;
      const f = (now) => {
        requestAnimationFrame(f);
        const s = window.__story.state();
        if (last) log.push([now, now - last, s.wanted, s.shown, s.still?.clear ?? 0, s.still?.px ?? 0, Math.hypot(...s.lean)]);
        last = now;
      };
      requestAnimationFrame(f);
    });
    if (!phone) await page.mouse.move(700, 400);
    for (const P of some) {
      const t0 = await page.evaluate((P) => (window.__log.splice(0), window.__story.jump(P), performance.now()), P);
      await page.waitForFunction(() => window.__story.state().still?.clear >= 1, { timeout: 8000, polling: 30 }).catch(() => {});
      await sleep(2600);
      const [L, own] = await page.evaluate(() => [window.__log.splice(0), window.__story.reel.doc.rest.items.map((i) => i[0])]);
      const from = L.find((l) => l[4] > 0), whole = L.find((l) => l[4] >= 1), end = L[L.length - 1];
      const stood = L.filter((l) => whole && l[0] > whole[0] + 300);
      ok(whole && own.includes(end[3]) && Math.abs(end[2] - end[3]) < 0.02 && q(stood.map((l) => l[1]), 0.95) < 25, `P ${P}: its still begins ${from ? (from[0] - t0).toFixed(0) : "-"} ms after the leap, is whole after ${whole ? (whole[0] - t0).toFixed(0) : "-"}, on its own picture; standing, gaps (ms) ${spread(stood.map((l) => l[1]), 1)}; the picture leans by ${Math.max(...stood.map((l) => l[6]), 0).toFixed(2)} of what the hand does`);
      // Off again: what is still seen of it when the film has moved?
      await page.mouse.wheel({ deltaY: 240 });
      await sleep(900);
      const G = await page.evaluate(() => window.__log.splice(0));
      const seen = G.filter((l) => l[4] > 0);
      const px = Math.max(...G.map((l) => l[5]), 0);
      const moved = Math.max(...seen.map((l) => Math.abs(l[2] - G[0][2]) * px * l[4]), 0);
      ok(G[G.length - 1][4] === 0 && moved < 2, `   off again: gone after ${seen.length ? (seen[seen.length - 1][0] - G[0][0]).toFixed(0) : 0} ms, while the film had moved by at most ${moved.toFixed(1)} px under what was left of it`);
    }
    const s = await page.evaluate(() => window.__story.state());
    const full = await page.evaluate(() => window.__story.player.pic.across > 2200);
    const [w, h] = full && !phone ? [2880, 1620] : [1920, 1080];
    ok(s.still.memory <= 3 * w * h * 1.5 + 1, `never more than three, ${w} by ${h}: ${(s.still.memory / 1e6).toFixed(0)} MB on the card, ${(s.still.fetched / 1e6).toFixed(1)} MB fetched`);
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
    return true;
  },

  /** After the start, with nobody at the wheel: a second time with somebody. */
  async opens() {
    for (const who of ["nobody", "no hand", "the wheel", "Play"].filter((w) => !process.env.WHO || w === process.env.WHO)) {
      const { browser, page, errs } = await open(GL, [1440, 810, 1]);
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") && window.__story, { timeout: 60000, polling: 50 });
      await sleep(600);
      const to = await page.evaluate((START) => {
        const log = (window.__log = []);
        const hint = document.querySelector(".st-hint");
        const f = (now) => {
          requestAnimationFrame(f);
          const s = window.__story.state();
          log.push([now, s.Ps, +getComputedStyle(hint).opacity, s.playing, s.P]);
        };
        document.querySelectorAll(".st-door .st-btn")[START]?.click();
        requestAnimationFrame(f);
        return window.__story.state().rests[1];
      }, START);
      const log = () => page.evaluate(() => window.__log);
      const until = (fn, s = 20) => page.waitForFunction(fn, { timeout: s * 1000, polling: 50 }, to).then(() => true, () => false);
      if (who === "nobody") {
        const there = await until((to) => Math.abs(window.__story.state().Ps - to) < 0.002, 30);
        const said = there && (await until(() => +getComputedStyle(document.querySelector(".st-hint")).opacity > 0.95, 5));
        const L = await log();
        const run = L.filter((l) => l[1] > 0.02 && l[1] < to - 0.01);
        // (Its speed over a tenth of a second: how much it changes from one to the next, against its most.)
        const v = [];
        for (let i = 6; i < run.length; i += 6) v.push((run[i][1] - run[i - 6][1]) / ((run[i][0] - run[i - 6][0]) / 1000));
        const jerk = Math.max(...v.slice(1).map((x, i) => Math.abs(x - v[i]))) / Math.max(...v);
        const came = L.find((l) => l[2] > 0.02)?.[0];
        const stood = L.find((l) => l[1] > to - 0.002)?.[0];
        ok(there && Math.min(...v) >= 0 && jerk < 0.25, `left alone it opens by itself to ${to} in ${((stood - run[0][0]) / 1000).toFixed(1)} s, never back, its speed ${Math.min(...v).toFixed(2)} to ${Math.max(...v).toFixed(2)} screens a second (at most ${(jerk * 100).toFixed(0)}% of it from one tenth of a second to the next)`);
        const [a, b] = await page.evaluate(() => [".st-hint", ".st-hud"].map((s) => (({ top, bottom }) => [top, bottom])(document.querySelector(s).getBoundingClientRect())));
        ok(said && came - stood > 500 && came - stood < 2500 && a[1] < b[0], `it stands, and ${((came - stood) / 1000).toFixed(1)} s later says what moves it, clear of the bar (${Math.round(b[0] - a[1])} px over it)`);
        await page.mouse.move(720, 400);
        await page.mouse.wheel({ deltaY: 120 });
        await sleep(500);
        const gone = await page.evaluate(() => +getComputedStyle(document.querySelector(".st-hint")).opacity);
        await sleep(4000);
        const later = await page.evaluate(() => [+getComputedStyle(document.querySelector(".st-hint")).opacity, window.__story.state().Ps]);
        ok(gone < 0.02 && later[0] < 0.02 && later[1] > to + 0.2, `one turn of the wheel and it is gone, for good (now at ${later[1].toFixed(2)})`);
      } else if (who === "no hand") {
        // (The page moved by something it can't see: a voice, a switch, a screen reader.)
        const said = await until(() => +getComputedStyle(document.querySelector(".st-hint")).opacity > 0.95, 30);
        await page.evaluate(() => window.scrollTo(0, window.__story.state().rests[2] * innerHeight));
        await sleep(4500);
        const [seen, Ps, to2, card] = await page.evaluate(() => [+getComputedStyle(document.querySelector(".st-hint")).opacity, window.__story.state().Ps, window.__story.state().rests[2], document.querySelector(".st-card[data-on]")?.dataset.card]);
        ok(said && seen < 0.02 && Math.abs(Ps - to2) < 0.01 && card, `moved on without a hand, to ${Ps.toFixed(2)}: what moves it isn't said any more (${card} stands there)`);
      } else {
        await until(() => window.__story.state().Ps > 0.3);
        if (who === "Play") await page.click(".st-play");
        else for (let i = 0; i < 12; i++) await page.mouse.wheel({ deltaY: 160 }), await sleep(60);
        const far = await until((to) => window.__story.state().Ps > to + 0.3, 20);
        const L = await log();
        const back = Math.min(...L.slice(1).map((l, i) => l[1] - L[i][1]));
        const seen = Math.max(...L.map((l) => l[2]));
        ok(far && back > -0.0005 && seen < 0.02, `${who} takes it over as it opens: on it goes, never back, and nothing is said`);
        if (who === "Play") {
          // On its way between two composed frames, pause: by the button, and by the space bar.
          // (The two longest ways there are in the old half: a busy machine clicks late.)
          const ways = await page.evaluate(() => window.__story.state().rests.map((r, i, a) => [r, a[i + 1]]).filter(([r, to]) => r > 2 && to < 15).sort((a, b) => b[1] - b[0] - a[1] + a[0]).slice(0, 2));
          for (const how of ["the button", "the space bar"]) {
            const from = ways[how === "the button" ? 0 : 1];
            if (await page.evaluate(() => window.__story.state().playing)) await page.keyboard.press("k");
            await page.evaluate((P) => (document.activeElement?.blur(), window.__story.jump(P)), from[0]);
            await page.keyboard.press("k");
            const mid = from[0] + (from[1] - from[0]) * 0.3;
            await page.waitForFunction((m) => window.__story.state().Ps > m, { timeout: 15000, polling: 30 }, mid);
            if (how === "the button") await page.click(".st-play");
            else await page.keyboard.press("Space");
            await sleep(1300);
            const a = await page.evaluate(() => window.__story.state());
            await sleep(3500);
            const b = await page.evaluate(() => window.__story.state());
            ok(!b.playing && Math.abs(b.t - a.t) < 0.02 && b.Ps < from[1] - 0.05, `paused with ${how} between two composed frames it stands on that very picture (P ${a.Ps.toFixed(3)}, and ${b.Ps.toFixed(3)} three seconds later; the next frame is at ${from[1]})`);
          }
        }
      }
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
  },

  async rests() {
    const { browser, page, errs } = await open();
    await film(page);
    await all(page);
    const r = await page.evaluate(async () => {
      const S = window.__story;
      const out = [];
      for (const P of S.state().rests.filter((P) => P < 29.4)) {
        S.jump(P);
        const t0 = performance.now();
        let s;
        do {
          await window.__raf();
          s = S.state();
        } while (!(s.kind === "film" && Math.abs(s.shown - s.wanted) < 1 && !s.fading) && performance.now() - t0 < 4000);
        const ms = performance.now() - t0;
        await window.__sleep(250);
        const n = await window.__seen();
        s = S.state();
        out.push({ P, ms, n, wanted: s.wanted, shown: s.shown, kind: s.kind });
      }
      return [out, S.state()];
    });
    const [list, s] = r;
    const numbered = await page.evaluate(() => window.__story.numbered);
    const off = list.map((x) => Math.abs((numbered ? x.n : x.shown) - x.wanted));
    console.log(`  ${what(s)}`);
    if (numbered) ok(list.every((x) => x.n >= 0), `its number can be read at every rest${list.every((x) => x.n >= 0) ? "" : ` (not at ${list.filter((x) => x.n < 0).map((x) => x.P).join(", ")})`}`);
    else console.log("  (no numbers in this film: which picture is up is taken at the player's word)");
    ok(off.every((d) => d <= 1.01) && list.every((x) => x.kind === "film"), `${list.length} rests: on the screen within one frame of the wanted one (worst ${q(off, 1).toFixed(2)}; ${list.filter((_, i) => off[i] > 1.01).map((x) => `P ${x.P}: ${x.n} for ${x.wanted.toFixed(1)}`).join(", ") || "none off"})`);
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  async scroll() {
    const { browser, page, errs } = await open();
    await film(page, 5.2);
    await all(page);
    await page.mouse.move(8, H - 8);
    await page.evaluate(() => {
      const S = window.__story;
      const log = (window.__log = []);
      let last = 0;
      const f = (now) => {
        requestAnimationFrame(f);
        const s = S.state();
        log.push([now, last ? now - last : 0, s.Ps, s.wanted, s.shown, s.kind, s.wait, s.ready]);
        last = now;
      };
      requestAnimationFrame(f);
    });
    const fps = await page.evaluate(() => window.__story.reel.doc.fps);
    for (const [name, sign, secs] of [
      ["on", 1, 20],
      ["back", -1, 20],
    ]) {
      await page.evaluate(() => (window.__log.length = 0));
      const t0 = Date.now();
      while (Date.now() - t0 < secs * 1000) {
        await page.mouse.wheel({ deltaY: 260 * sign });
        await sleep(30);
      }
      const log = await page.evaluate(() => window.__log.slice());
      // (The first second is the wheel getting up to speed.)
      const L = log.filter((l) => l[0] > log[0][0] + 1000);
      const time = (L[L.length - 1][0] - L[0][0]) / 1000;
      const on = L.filter((l) => l[5] === "film" && Math.abs(l[3] - l[4]) < 1).length / L.length;
      const old = L.map((l) => (l[5] === "poster" ? 0 : (Math.abs(l[3] - l[4]) / fps) * 1000));
      const film = Math.abs(L[L.length - 1][3] - L[0][3]) / fps / time;
      const small = L.filter((l) => l[5] === "poster").length / L.length;
      const gaps = L.map((l) => l[1]);
      let worst = 0;
      let run = 0;
      for (const l of L) {
        run = l[5] === "film" && Math.abs(l[3] - l[4]) < 1 ? 0 : run + l[1];
        worst = Math.max(worst, run);
      }
      const held = L.reduce((s, l) => s + l[6], 0) / L.length;
      console.log(`  ${name}: ${time.toFixed(1)} s, ${L.length} frames, P ${L[0][2].toFixed(2)} to ${L[L.length - 1][2].toFixed(2)}, ${film.toFixed(2)} s of film a second (${(film * fps).toFixed(0)} frames)`);
      console.log(`    gaps between frames (ms): ${spread(gaps, 1)}; over 34 ms: ${gaps.filter((g) => g > 34).length}`);
      console.log(`    ready ahead: ${spread(L.map((l) => -l[7])).replace(/-/g, "")} frames; the clock held back ${(held * 100).toFixed(1)}% on average, most ${(Math.max(...L.map((l) => l[6])) * 100).toFixed(0)}%`);
      ok(on > 0.95, `${name}: ${(on * 100).toFixed(1)}% of the frames shown on time; stand-ins ${(small * 100).toFixed(1)}%`);
      ok(q(old, 1) < 120 && worst < 300, `${name}: the oldest picture was ${q(old, 1).toFixed(0)} ms of film behind; longest without the exact one ${worst.toFixed(0)} ms`);
    }
    console.log(`  ${what(await page.evaluate(() => window.__story.state()))}`);
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  async jumps() {
    const { browser, page, errs } = await open();
    await film(page);
    await all(page);
    const r = await page.evaluate(async (seed) => {
      const S = window.__story;
      const p = S.player;
      const out = [];
      let s = seed;
      const rnd = () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296);
      for (let i = 0; i < 40; i++) {
        const P = 0.2 + rnd() * 28.6;
        const from = S.state().Ps;
        if (Math.abs(P - from) < 0.4) continue;
        const kinds = [];
        let blank = 0;
        const t0 = performance.now();
        S.jump(P);
        let land = 0;
        p.probe = () => {
          if (window.__blank()) blank++;
        };
        for (;;) {
          await window.__raf();
          const st = S.state();
          if (st.kind !== kinds[kinds.length - 1]) kinds.push(st.kind);
          const there = st.kind === "film" && Math.abs(st.shown - st.wanted) < 1;
          if (there && !land) land = performance.now() - t0;
          if ((there && !st.fading) || performance.now() - t0 > 4000) break;
        }
        const full = performance.now() - t0;
        p.probe = null;
        await window.__sleep(300);
        const n = await window.__seen();
        const { shown, wanted } = S.state();
        out.push({ P, land: land || 4000, full, kinds, blank, off: Math.abs((n < 0 ? shown : n) - wanted) });
      }
      return [out, S.state()];
    }, +(env.SEED || 7));
    const [list, s] = r;
    const land = list.map((x) => x.land);
    console.log(`  ${what(s)}`);
    ok(q(land, 0.95) < 250, `${list.length} leaps, the film at hand: the right picture after (ms) ${spread(land)}; dissolved into it after ${spread(list.map((x) => x.full))}`);
    ok(list.every((x) => x.off <= 1.01), `each on its frame (worst ${q(list.map((x) => x.off), 1).toFixed(2)})`);
    ok(list.every((x) => !x.blank), `nothing empty on the way (${list.reduce((a, x) => a + x.blank, 0)} frames)`);
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  async alive() {
    const { browser, page, errs } = await open();
    await film(page, 8.34);
    await sleep(1500);
    const r = await page.evaluate(async () => {
      const S = window.__story;
      const { fps } = S.reel.doc;
      const watch = async (ms, log = []) => {
        const t0 = performance.now();
        let now;
        do {
          now = await window.__raf();
          const s = S.state();
          log.push([now, s.wanted / fps, s.shown / fps, s.kind, s.drift]);
        } while (now - t0 < ms);
        return log;
      };
      const out = [];
      const { rests } = S.state();
      // (Two that stand, the first by night, and two that drift, if there are any. Where there is a sharp still or the lamp's light it stands too.)
      const own = [...(S.player.stills ? S.reel.doc.rest.items : []), ...(S.player.lamps ? S.reel.doc.lamps.items : [])].map((i) => i[0]);
      const far = (P) => (P < 15.2 || own.some((i) => Math.abs(i - S.reel.frame(S.reel.t(P))) <= 1.5) ? 0 : S.reel.creep(S.reel.t(P)));
      const free = rests.filter((P) => P > 0 && P < 29 && far(P) > 0.5);
      const fixed = rests.filter((P) => P > 0 && P < 29 && far(P) < 0.01);
      for (const P of [fixed[Math.floor(fixed.length / 2)], fixed[fixed.length - 1], free[Math.floor(free.length / 3)], free[free.length - 1]].filter((P) => P !== undefined)) {
        S.jump(P);
        out.push([P, await watch(8500), 1 / fps, far(P)]);
      }
      // Leaving it: the reader scrolls while the film is adrift.
      const go = watch(2500);
      for (let i = 0; i < 6; i++) {
        window.dispatchEvent(new WheelEvent("wheel", { deltaY: 120, bubbles: true, cancelable: true }));
        window.scrollBy(0, -90);
        await window.__sleep(60);
      }
      out.push(["leaving", await go]);
      return out;
    });
    for (const [P, log, one, far] of r) {
      const L = log.filter((l) => l[0] > log[0][0] + (P === "leaving" ? 0 : 400));
      const v = L.slice(1).map((l, i) => (l[1] - L[i][1]) / Math.max(1, l[0] - L[i][0]) * 1000);
      // (Speeds over a few frames: the screen's own clock jitters.)
      const mv = v.map((_, i) => v.slice(Math.max(0, i - 4), i + 5).reduce((a, b) => a + b, 0) / v.slice(Math.max(0, i - 4), i + 5).length);
      const jerk = Math.max(...mv.slice(1).map((x, i) => Math.abs(x - mv[i])));
      const t = L.map((l) => l[1]);
      const exact = L.filter((l) => l[3] === "film" && Math.abs(l[1] - l[2]) < one).length / L.length;
      if (P === "leaving") {
        ok(jerk < 0.35, `leaving a rest: no jump (speed changes by at most ${jerk.toFixed(3)} s/s from one frame to the next)`);
        continue;
      }
      const range = [Math.min(...t) - t[0], Math.max(...t) - t[0]];
      if (far < 0.01) {
        ok(range[1] - range[0] < 0.02 && exact > 0.99, `at rest at ${P}, ${P < 15.2 ? "by night" : "where the camera is quick"}: it stands (within ${(range[1] - range[0]).toFixed(3)} s)`);
        continue;
      }
      ok(range[1] - range[0] > 0.3 * far && range[1] - range[0] < 1.1 * far && Math.max(...mv.map(Math.abs)) < 0.35 && jerk < 0.02 && exact > 0.99,
        `at rest at ${P}: it drifts ${range.map((x) => x.toFixed(2)).join(" to ")} s, at most ${Math.max(...mv.map(Math.abs)).toFixed(2)} s a second, changing speed by at most ${jerk.toFixed(4)} a frame; exact ${(exact * 100).toFixed(1)}%`);
    }
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  /** "It only runs while you do." Then: "Let go of the wheel." */
  async letgo() {
    const { browser, page, errs } = await through();
    const { rests } = await page.evaluate(() => window.__story.state());
    const [night, at, next] = [rests[rests.indexOf(LET_GO) - 1], LET_GO, rests[rests.indexOf(LET_GO) + 1]];
    const go = async (P) => {
      await page.evaluate((P) => window.__story.jump(P), P);
      await sleep(700);
      await page.evaluate(() => window.__log.splice(0));
    };
    const log = () => page.evaluate(() => window.__log.slice());
    const until = (fn, arg, s) => page.waitForFunction(fn, { timeout: s * 1000, polling: 40 }, arg).then(() => true, () => false);

    // By night, nobody at the wheel.
    await go(night);
    await sleep(1000 * +(env.NIGHT || 20));
    let L = await log();
    ok(L.every((l) => !l.playing && Math.abs(l.Ps - L[0].Ps) < 0.002) && new Set(L.map((l) => l.shown)).size === 1, `by night, at ${night}, nobody at the wheel for ${((L[L.length - 1].now - L[0].now) / 1000).toFixed(0)} s: it stands, on one and the same picture (${new Set(L.map((l) => l.shown)).size})`);

    // On to the open hands, as a reader comes there; and let go.
    await page.mouse.move(700, 400);
    for (let i = 0; i < 60 && (await page.evaluate(() => window.__story.state().P)) < at - 0.12; i++) {
      await page.mouse.wheel({ deltaY: 120 });
      await sleep(90);
    }
    const off = await page.evaluate(() => performance.now());
    const went = await until(() => window.__story.state().playing, 0, 9);
    L = await log();
    const start = L.findIndex((l) => l.playing);
    // (Counted from when it came to stay where it set off from: the last turn of the wheel may have gone a little past that,
    // and a hundredth of a screen beside the frame is on it.)
    const stood = L.slice(0, Math.max(0, start)).findLastIndex((l) => Math.abs(l.Ps - L[start].Ps) >= 0.003) + 1;
    const s = went ? (L[start].now - off) / 1000 : NaN;
    const stands = went ? (L[start].now - L[stood].now) / 1000 : NaN;
    ok(went && Math.abs(L[start].Ps - at) < 0.01 && s > 2.2 && s < 3.7 && stands > 0.5, `it comes to rest at ${at} and goes on by itself ${s.toFixed(2)} s after the hands went off the wheel, having stood ${stands.toFixed(2)}; the bar says "${await page.evaluate(() => document.querySelector(".st-play")?.textContent?.trim())}"`);
    await sleep(2600);
    L = (await log()).slice(start - 40);
    const v = L.slice(1).map((l, i) => ((l.t - L[i].t) / (l.now - L[i].now)) * 1000);
    const mv = v.map((_, i) => v.slice(Math.max(0, i - 3), i + 4)).map((a) => a.reduce((x, y) => x + y, 0) / a.length);
    const jerk = Math.max(...mv.slice(1).map((x, i) => Math.abs(x - mv[i])));
    const top = Math.max(...mv);
    const half = L[1 + mv.findIndex((x) => x > top / 2)].now - L[40].now;
    const gaps = L.slice(1).map((l, i) => l.now - L[i].now);
    ok(Math.min(...mv) > -0.12 && jerk < 0.09 && half > 350 && half < 1400, `out of standing still it starts softly: half its speed after ${(half / 1000).toFixed(2)} s, at most ${jerk.toFixed(3)} s of film a second more from one frame to the next, never back (${Math.min(...mv).toFixed(3)}); gaps ${spread(gaps, 1)} ms`);

    // The wheel takes it over; and letting go gives it back.
    await page.mouse.wheel({ deltaY: 200 });
    await sleep(120);
    const mine = await page.evaluate(() => !window.__story.state().playing);
    const again = await until(() => window.__story.state().playing, 0, 14);
    L = await log();
    const k = L.map((l) => l.playing).lastIndexOf(false);
    const on = L[k + 1]?.Ps;
    const rest = rests.find((r) => Math.abs(r - on) < 0.01);
    const from = L.findIndex((l, i) => i > start && !l.playing && Math.abs(l.Ps - rest) < 0.003);
    ok(mine && again && rest >= next, `a turn of the wheel and it is the reader's; let go again, it settles at ${rest}, holds ${((L[k].now - L[from]?.now) / 1000).toFixed(1)} s and goes on`);

    // Back into the night: it stands.
    await page.evaluate(() => window.scrollBy(0, 0));
    for (let i = 0; i < 80 && (await page.evaluate(() => window.__story.state().P)) > at - 0.3; i++) {
      await page.mouse.wheel({ deltaY: -160 });
      await sleep(80);
    }
    await sleep(6000);
    await page.evaluate(() => window.__log.splice(0));
    await sleep(6000);
    L = await log();
    ok(L.every((l) => !l.playing) && new Set(L.map((l) => l.shown)).size === 1 && L[0].Ps < at - 0.1, `scrolled back into the night (${L[0].Ps.toFixed(2)}) it stands again${L.some((l) => l.playing) ? ": no, it plays" : ""} (${new Set(L.map((l) => l.shown)).size} picture)`);
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  async holds() {
    const { browser, page, errs } = await through();
    const { rests } = await page.evaluate(() => window.__story.state());
    const until = (fn, s) => page.waitForFunction(fn, { timeout: s * 1000, polling: 40 }).then(() => true, () => false);
    const day = rests.find((r) => r > 18);
    // A label being read (found with the pointer, as a reader would): it waits until that is gone, and a second more.
    await page.evaluate((P) => window.__story.jump(P), day);
    await sleep(500);
    const spot = await page.evaluate(() => {
      const S = window.__story;
      const { reel, player } = S;
      const t = reel.t(S.state().Ps);
      // (In the middle of the largest part there is: the picture leans and drifts a little while it is read.)
      const parts = {};
      for (let y = 0.2; y < 0.85; y += 0.02)
        for (let x = 0.4; x < 0.95; x += 0.02) {
          const id = reel.spot(t, x, y);
          if (id) (parts[id] ??= []).push([x, y]);
        }
      const [id, on] = Object.entries(parts).sort((a, b) => b[1].length - a[1].length)[0] ?? [];
      if (!id) return null;
      const mid = [0, 1].map((i) => on.reduce((a, p) => a + p[i], 0) / on.length);
      const [x, y] = on.sort((a, b) => Math.hypot(a[0] - mid[0], a[1] - mid[1]) - Math.hypot(b[0] - mid[0], b[1] - mid[1]))[0];
      const k = document.querySelector("canvas").getBoundingClientRect().width / S.state().canvas[0];
      return [...player.place(x, y).map((v) => v * k), id];
    });
    if (!spot) console.log(`  no part of the picture has a label at ${day}: not tried`);
    else {
      await page.mouse.move(spot[0] - 3, spot[1]);
      await page.mouse.move(spot[0], spot[1]);
      const open = await until(() => document.querySelector(".st-tip")?.hasAttribute("data-on"), 2);
      await sleep(9000);
      const [still, up] = await page.evaluate(() => [!window.__story.state().playing, document.querySelector(".st-tip").hasAttribute("data-on")]);
      const t0 = Date.now();
      await page.mouse.move(30, 500);
      const went = await until(() => window.__story.state().playing, 6);
      const s = (Date.now() - t0) / 1000;
      ok(open && up && still && went && s > 0.9 && s < 1.9, `the label "${spot[2]}" is ${open ? (up ? "open" : "gone by itself") : "not there"}: ${still ? "it waits" : "it went on all the same"}; ${s.toFixed(1)} s after the pointer leaves it goes on`);
    }
    // A pause of the reader's own.
    if (!(await page.evaluate(() => window.__story.state().playing))) await until(() => window.__story.state().playing, 9);
    await sleep(700);
    await page.keyboard.press("Space");
    await sleep(2500);
    const a = await page.evaluate(() => window.__story.state());
    await sleep(1000 * +(env.PAUSE || 20));
    const b = await page.evaluate(() => window.__story.state());
    ok(!a.playing && !b.playing && Math.abs(a.Ps - b.Ps) < 0.002 && a.shown === b.shown, `paused at ${a.Ps.toFixed(2)}: ${env.PAUSE || 20} s later it stands there still (${b.Ps.toFixed(2)})`);
    // Moved on by hand after that: it settles, and stays.
    await page.mouse.wheel({ deltaY: 240 });
    await sleep(9500);
    const c = await page.evaluate(() => window.__story.state());
    ok(!c.playing && c.Ps > b.Ps, `...and moved on by hand after a pause it stays where it settles (${c.Ps.toFixed(2)})`);
    await page.keyboard.press("k");
    ok(await until(() => window.__story.state().playing, 3), "...until Play is pressed");
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
    // Less motion asked for: never.
    const calm = await through(true);
    await calm.page.evaluate((P) => window.__story.jump(P), LET_GO);
    await sleep(8000);
    const d = await calm.page.evaluate(() => window.__story.state());
    ok(!d.playing && Math.abs(d.Ps - LET_GO) < 0.001, "less motion asked for: it stands there too");
    await calm.browser.close();
  },

  async touch() {
    for (const [name, w, h, dpr, isMobile, from] of [["phone", 390, 844, 2, true, [11.6, 20.27, 22.82]], ["laptop", 1440, 900, 1, false, [5.34, 18.45]]]) {
      if (env.WHO && env.WHO !== name) continue;
      const { browser, page, errs } = await open(GL, [w, h, dpr]);
      await page.setViewport({ width: w, height: h, deviceScaleFactor: dpr, isMobile, hasTouch: true });
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => window.__story?.state().ready, { timeout: 60000, polling: 60 });
      await sleep(600);
      await page.evaluate((START) => document.querySelectorAll(".st-door .st-btn")[START]?.click(), START);
      await page.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
      const cdp = await page.createCDPSession();
      const { rests } = await page.evaluate(() => window.__story.state());
      const rows = [];
      for (const P of from)
        for (const points of [60, -60, -160, -340]) {
          await page.evaluate((P) => window.__story.jump(P), P);
          await sleep(450);
          await page.evaluate(() => {
            window.__at = null;
            let n = 0, was = -1;
            const f = () => {
              const { Ps, rests } = window.__story.state();
              n = Math.abs(Ps - was) < 1e-4 ? n + 1 : 0;
              was = Ps;
              const at = rests.find((r) => Math.abs(r - Ps) < 0.012);
              if (n > 12 && at !== undefined) window.__at = at;
              else requestAnimationFrame(f);
            };
            // (Once the finger is down.)
            window.addEventListener("touchmove", () => requestAnimationFrame(f), { once: true, passive: true });
          });
          // (A finger that goes up the screen takes the page down.)
          const y0 = h * (points > 0 ? 0.7 : 0.3);
          const n = Math.max(6, Math.round(Math.abs(points) / 22));
          const finger = (type, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: y === undefined ? [] : [{ x: w / 2, y, id: 1 }] });
          await finger("touchStart", y0);
          for (let i = 1; i <= n; i++) {
            await sleep(14);
            await finger("touchMove", y0 - (points * i) / n);
          }
          await finger("touchEnd");
          const at = await page.waitForFunction(() => window.__at !== null && window.__at, { timeout: 9000, polling: 40 }).then((v) => v.jsonValue(), () => null);
          const d = at === null ? 0 : (rests.indexOf(at) - rests.indexOf(P)) * Math.sign(points);
          rows.push([`${points > 0 ? "up" : "down"} ${Math.abs(points)}`, P, at, d >= 1 && (d === 1 || Math.abs(points) > 300)]);
        }
      ok(rows.every((r) => r[3]), `${name}, a finger that goes so many points: ${rows.map((r) => `${r[0]} from ${r[1]} to ${r[2] ?? "nowhere"}${r[3] ? "" : " (NO)"}`).join(", ")}`);

      // The controls, each pressed by a finger as one does: down, and up again a moment later.
      const st = () => page.evaluate(() => (({ Ps, playing, sound, hover }) => ({ Ps, playing, sound, hover }))(window.__story.state()));
      const press = async (sel) => {
        const [x, y] = await page.evaluate((sel) => {
          const e = [...document.querySelectorAll(sel)].find((e) => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }));
          const r = e.getBoundingClientRect();
          return [r.x + r.width / 2, r.y + r.height / 2];
        }, sel);
        await page.touchscreen.touchStart(x, y);
        await sleep(70);
        await page.touchscreen.touchEnd();
        await sleep(350);
        return st();
      };
      await page.evaluate(() => window.__story.jump(5.34));
      await sleep(900);
      const says = [];
      for (let i = 0; i < 6; i++) {
        const on = await press(".st-play");
        const off = await press(".st-play");
        await sleep(700);
        says.push([on.playing, off.playing, Math.abs((await st()).Ps - off.Ps) < 0.01]);
      }
      ok(says.every(([on, off, stands]) => on && !off && stands), `${name}, a finger on Play plays and on Pause pauses, and it stands there (${says.filter(([on, off, stands]) => on && !off && stands).length} of ${says.length})`);
      await press(".st-play");
      const heard = [await press(".st-sound"), await press(".st-sound")];
      ok(heard[0].sound !== heard[1].sound && heard.every((s) => s.playing) && heard[1].Ps > heard[0].Ps, `${name}, a finger on the sound's button turns it ${heard.map((s) => (s.sound ? "on" : "off")).join(" and ")}, and the film plays on (${heard.map((s) => s.playing).join(", ")})`);
      const led = await press(".st-ticks li:nth-child(7) button");
      const entry = await page.waitForFunction(() => { const s = window.__story.state(); return !s.scrub && s.rests.some((r) => Math.abs(r - s.Ps) < 0.012) && s.Ps; }, { timeout: 6000, polling: 40 }).then((v) => v.jsonValue(), () => null);
      ok(entry !== null && entry > 14 && entry < 17, `${name}, a finger on a chapter's point leads there (${led.Ps.toFixed(2)}, and stands at ${entry?.toFixed(2)})`);
      // On the picture it takes the film over, and nothing pops up under it: labels are for a pointer that rests.
      await page.evaluate(() => window.__story.jump(5.34));
      await sleep(700);
      await press(".st-play");
      const spot = await page.evaluate(() => {
        const S = window.__story;
        for (let y = 0.25; y < 0.8; y += 0.03) for (let x = 0.3; x < 0.95; x += 0.02) if (S.player.under({ cx: x * innerWidth, cy: y * innerHeight, has: true })) return [x * innerWidth, y * innerHeight];
        return [innerWidth * 0.7, innerHeight * 0.4];
      });
      await page.touchscreen.touchStart(...spot);
      await sleep(900);
      const held = [await st(), await page.$eval(".st-tip", (e) => e.hasAttribute("data-on"))];
      await page.touchscreen.touchEnd();
      ok(!held[0].playing && !held[1], `${name}, a finger on the picture stops it (${!held[0].playing}), and no label opens under it (${!held[1]})`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
  },

  async ends() {
    const { browser, page, errs } = await through();
    const { rests } = await page.evaluate(() => window.__story.state());
    const from = env.FULL ? LET_GO : rests[rests.length - 4];
    await page.evaluate((P) => window.__story.jump(P), from);
    const t0 = Date.now();
    const there = await page.waitForFunction((end) => window.__story.state().Ps > end - 0.02 && !window.__story.state().playing, { timeout: (env.FULL ? 190 : 60) * 1000, polling: 60 }, rests[rests.length - 1]).then(() => true, () => false);
    const s = (Date.now() - t0) / 1000;
    const L = await page.evaluate(() => window.__log.slice());
    await sleep(6000);
    const e = await page.evaluate(() => [window.__story.state(), document.documentElement.scrollTop]);
    await sleep(1000);
    const f = await page.evaluate(() => [window.__story.state(), document.documentElement.scrollTop]);
    const P = L.filter((l) => l.playing).map((l) => l.Ps);
    // (The page stands on whole points of the screen, the film between them: a hair of that isn't going back.)
    const back = Math.max(0, ...P.map((x, i) => (i ? P[i - 1] - x : 0)));
    ok(there && back < 0.0008, `let go at ${from} it goes on by itself, never back (${back ? back.toFixed(5) : "0"} of a screen at most), and is at the end after ${s.toFixed(0)} s`);
    ok(!e[0].playing && !f[0].playing && e[1] === f[1], "it stops there");
    const gaps = L.slice(1).map((l, i) => l.now - L[i].now);
    const long = gaps.map((g, i) => [g, L[i].Ps]).filter((g) => g[0] > 40).sort((a, b) => b[0] - a[0]).slice(0, 6);
    console.log(`  frames on the way: gaps ${spread(gaps, 1)} ms, ${gaps.filter((g) => g > 25).length} of ${gaps.length} over 25${long.length ? `; the longest: ${long.map(([g, P]) => `${g.toFixed(0)} at P ${P.toFixed(2)}`).join(", ")}` : ""}`);
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  async black() {
    const { browser, page, errs } = await open(GL, [1280, 720, 1]);
    // A canvas given a size is emptied: unless it is drawn on before the page is next shown, it shows black.
    await page.evaluateOnNewDocument(() => {
      window.__empty = 0;
      window.__sizes = 0;
      let bare = false;
      for (const k of ["width", "height"]) {
        const d = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, k);
        Object.defineProperty(HTMLCanvasElement.prototype, k, { ...d, set(v) { if (this.isConnected) (bare = true), window.__sizes++; d.set.call(this, v); } });
      }
      const draw = WebGL2RenderingContext.prototype.drawArrays;
      WebGL2RenderingContext.prototype.drawArrays = function (...a) {
        draw.apply(this, a);
        if (this.canvas.isConnected && !this.getParameter(this.DRAW_FRAMEBUFFER_BINDING)) bare = false;
      };
      const tick = () => {
        requestAnimationFrame(tick);
        if (bare) window.__empty++;
        bare = false;
      };
      requestAnimationFrame(tick);
    });
    await film(page, 3.5);
    await page.evaluate(() => {
      window.__n = [0, 0];
      window.__empty = 0;
      window.__story.player.probe = () => {
        window.__n[0]++;
        if (window.__blank()) window.__n[1]++;
      };
    });
    for (let i = 0; i < 14; i++) {
      await page.setViewport({ width: 1280 - i * 26, height: 720 - (i % 4) * 34, deviceScaleFactor: i % 5 === 4 ? 1.5 : 1 });
      await page.mouse.wheel({ deltaY: 150 });
      await sleep(330);
    }
    const a = await page.evaluate(() => [window.__n, window.__empty, window.__sizes]);
    ok(a[1] === 0 && a[2] > 10, `the window given ${a[2] >> 1} sizes: shown empty after ${a[1]} of them`);
    ok(a[0][1] === 0, `${a[0][0]} frames drawn meanwhile, ${a[0][1]} with nothing in them`);
    await page.setViewport({ width: 1280, height: 720, deviceScaleFactor: 1 });
    // Leaps while the film is still on its way (stand-ins, dissolves).
    await film(page, 1.7);
    await page.evaluate(() => {
      window.__n = [0, 0];
      window.__empty = 0; // (Before its first picture the canvas is not seen.)
      window.__kinds = new Set();
      window.__story.player.probe = () => {
        window.__n[0]++;
        window.__kinds.add(window.__story.state().kind);
        if (window.__blank()) window.__n[1]++;
      };
    });
    const cdp = await page.createCDPSession();
    await cdp.send("Network.enable");
    await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 60, downloadThroughput: 6e6 / 8, uploadThroughput: 1e6 / 8 });
    for (const P of [24.3, 12.5, 20.5, 6.5, 27.7, 9.6]) {
      await page.evaluate((P) => window.__story.jump(P), P);
      await sleep(1500);
    }
    const b = await page.evaluate(() => [window.__n, [...window.__kinds], window.__empty]);
    ok(b[0][1] === 0 && b[2] === 0, `leaps on a slow line (6 Mbit/s): ${b[0][0]} frames drawn (${b[1].join(", ")}), ${b[0][1]} with nothing in them`);
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  async first() {
    const mbit = +(env.MBIT || 20);
    for (let i = 0; i < 3; i++) {
      const { browser, page, errs } = await open();
      const cdp = await page.createCDPSession();
      await cdp.send("Network.enable");
      await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
      await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 40, downloadThroughput: (mbit * 1e6) / 8, uploadThroughput: 5e6 / 8 });
      await page.evaluateOnNewDocument(() => {
        const see = () => {
          if (document.documentElement?.hasAttribute("data-st-lit")) window.__lit = performance.now();
          else requestAnimationFrame(see);
        };
        requestAnimationFrame(see);
      });
      await page.goto(`${base}/story/${env.CODEC ? `?codec=${env.CODEC}` : ""}`, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => window.__lit && window.__story, { timeout: 60000, polling: 50 });
      const lit = await page.evaluate(() => window.__lit);
      const paint = await page.evaluate(() => performance.getEntriesByName("first-contentful-paint")[0]?.startTime ?? 0);
      await page.evaluate(() => {
        window.__log = [];
        const f = (now) => {
          requestAnimationFrame(f);
          const s = window.__story.state();
          window.__log.push([now, s.Ps, s.kind, Math.abs(s.wanted - s.shown), s.wait]);
        };
        requestAnimationFrame(f);
      });
      // Straight in, and off down the page as fast as the wheel goes.
      const go = Date.now();
      await page.evaluate((START) => document.querySelectorAll(".st-door .st-btn")[START]?.click(), START);
      await sleep(400);
      while (Date.now() - go < 9000) {
        await page.mouse.wheel({ deltaY: 200 });
        await sleep(40);
      }
      const log = await page.evaluate(() => window.__log);
      const s = await page.evaluate(() => window.__story.state());
      const L = log.filter((l) => l[1] > 0.02);
      const on = L.filter((l) => l[2] === "film" && l[3] < 1).length / L.length;
      const held = L.reduce((a, l) => a + l[4], 0) / L.length;
      ok(lit < 4000, `visit ${i + 1} at ${mbit} Mbit/s: words after ${(paint / 1000).toFixed(2)} s, the film ready after ${(lit / 1000).toFixed(2)} s (${s.codec}); then nine seconds of hard scrolling to P ${s.Ps.toFixed(2)}: ${(on * 100).toFixed(1)}% exact, the clock held back ${(held * 100).toFixed(1)}%, ${(s.fetched / 1e6).toFixed(1)} MB fetched`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
  },

  async quiet() {
    const { browser, page, errs } = await open(GL, [1440, 810, 1]);
    await film(page, 4.36);
    await page.evaluate(() => {
      const { reel, player } = window.__story;
      const own = Object.fromEntries(["dust", "lamp", "give"].map((k) => [k, reel[k].bind(reel)]));
      // (The film itself stands for this, by day too: else it were two moments of it that differ.)
      reel.creep = () => 0;
      window.__only = (...those) => { for (const k in own) reel[k] = those.includes(k) ? own[k] : () => 0; };
      window.__shots = {};
      window.__shot = (name) => { window.__shots[name] = player.read(0, 0, innerWidth, innerHeight); };
      // How far two are apart, as the eye weighs colours: in the mean, over the worst square of 24, at the worst point.
      window.__apart = (one, two) => {
        const [a, b, w, h, n] = [window.__shots[one], window.__shots[two], innerWidth, innerHeight, 24];
        const [W, H] = [Math.floor(w / n), Math.floor(h / n)];
        const box = new Float64Array(W * H);
        let point = 0;
        for (let y = 0; y < H * n; y++) for (let x = 0; x < W * n; x++) {
          const i = (y * w + x) * 4;
          const d = Math.abs(a[i] - b[i]) * 0.3 + Math.abs(a[i + 1] - b[i + 1]) * 0.59 + Math.abs(a[i + 2] - b[i + 2]) * 0.11;
          box[Math.floor(y / n) * W + Math.floor(x / n)] += d / (n * n);
          point = Math.max(point, d);
        }
        return [box.reduce((s, v) => s + v, 0) / box.length, Math.max(...box), point];
      };
    });
    const say = (v) => `${v[0].toFixed(1)} in the mean, a square ${v[1].toFixed(0)}, a point ${v[2].toFixed(0)}`;
    for (const P of [4.36, 8.48, 14.03, 17.98, 26.68]) {
      await page.evaluate((P) => {
        document.dispatchEvent(new PointerEvent("pointerleave")); // (the hand leaves the window)
        window.__only();
        window.__story.jump(P);
      }, P);
      await page.waitForFunction(() => { const s = window.__story.state(); return s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 0.6; }, { timeout: 15000, polling: 60 });
      await sleep(2400);
      await page.evaluate(() => { window.__shot("film"); window.__only("dust"); });
      await sleep(1200);
      await page.evaluate(() => { window.__shot("dust"); window.__only("dust", "lamp"); });
      await sleep(2400);
      // (That it leans by itself is a movement, not a light: it is measured in points, of the nearest thing there is.)
      const lean = await page.evaluate(async () => {
        window.__shot("page");
        const { reel, player } = window.__story;
        window.__only("dust", "lamp", "give");
        let most = 0;
        for (const t0 = performance.now(); performance.now() - t0 < 2400; await window.__raf()) {
          const [x, y] = window.__story.state().lean;
          most = Math.max(most, Math.hypot(x, y) * reel.give(player.t) * 0.0055 * innerWidth); // (picture.ts QUIET.give)
        }
        return most;
      });
      await page.mouse.move(1000, 300);
      await page.mouse.move(1036, 292, { steps: 4 });
      await sleep(2400);
      const [mote, by, hand, lamp] = await page.evaluate(() => { window.__shot("hand"); return [window.__apart("film", "dust")[2], window.__apart("film", "page"), window.__apart("film", "hand"), window.__story.state().lamp?.truth ?? 0]; });
      // (By night the light in the reader's hand is their own part in the film: to be felt at once, and without glare. By day there is none: only the room gives a little under the hand.)
      const night = lamp > 0.5;
      ok(by[1] < 10 && mote < 34 && lean < 4 && (night ? hand[1] > 30 && hand[1] < 62 : hand[1] < 24), `P ${P}: what the page adds by itself: ${say(by)} (of 255; the brightest mote ${mote.toFixed(0)}), and it leans by ${lean.toFixed(1)} px at most; with a hand on it${night ? " and its light" : ""}: ${say(hand)}`);
    }
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  async shimmer() {
    const { browser, page, errs } = await open(GL, [1440, 810, 1]);
    await film(page, 2, "&freeze=1");
    await page.mouse.move(840, 360);
    await page.mouse.move(864, 364, { steps: 3 });
    for (const [t0, t1] of [[20, 20.3], [31.3, 31.6], [66, 66.3], [75, 75.3]]) {
      const [over, most, edges, worst] = await page.evaluate(async (t0, t1) => {
        const S = window.__story;
        const { reel, player } = S;
        const [w, h] = [innerWidth, innerHeight];
        const own = (reel.__lamp ??= reel.lamp.bind(reel));
        reel.dust = reel.give = reel.creep = () => 0;
        const grab = async (lamp) => {
          reel.lamp = lamp ? own : () => 0;
          for (let i = 0; i < 3; i++) await window.__raf();
          const a = player.read(0, 0, w, h);
          return Float32Array.from({ length: w * h }, (_, i) => a[i * 4] * 0.3 + a[i * 4 + 1] * 0.59 + a[i * 4 + 2] * 0.11);
        };
        let was = null;
        const jumps = [];
        let edges = 0;
        let steps = 0;
        for (let t = t0; t < t1 + 1e-6; t += 1 / reel.doc.fps, steps++) {
          S.jump(reel.P(t));
          for (let i = 0; i < 300; i++) {
            await window.__raf();
            const s = S.state();
            if (i > 2 && s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 0.05) break;
          }
          const film = await grab(false);
          const add = (await grab(true)).map((v, i) => v - film[i]);
          if (was) {
            // (The film's own edges, where it changes by itself there or beside it, are another matter.)
            const its = new Uint8Array(w * h);
            for (let y = 2; y < h - 2; y++) for (let x = 2; x < w - 2; x++) if (Math.abs(film[y * w + x] - was.film[y * w + x]) > 5) for (let k = -2; k < 3; k++) its.fill(1, (y + k) * w + x - 2, (y + k) * w + x + 3);
            for (let i = 0; i < w * h; i++) if (its[i]) edges++; else if (i % 7 === 0 || Math.abs(add[i] - was.add[i]) > 6) jumps.push([Math.abs(add[i] - was.add[i]), i % 7 === 0]);
          }
          was = { film, add };
        }
        const all = jumps.filter((j) => j[1]).map((j) => j[0]).sort((a, b) => a - b);
        return [jumps.filter((j) => j[0] > 6).length / (all.length * 7), all[Math.floor(all.length * 0.999)], edges / ((steps - 1) * w * h), jumps.reduce((m, j) => Math.max(m, j[0]), 0)];
      }, t0, t1);
      ok(over < 2e-4 && most < 4, `${t0} to ${t1} s, the camera moving and the lamp still: from one picture to the next what it adds changes by at most ${most.toFixed(1)} of 255 (99.9% of the points; the worst ${worst.toFixed(1)}; the film's own moving edges, ${(edges * 100).toFixed(0)}%, left out)`);
    }
    ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
    await browser.close();
  },

  async lean() {
    const line = async (page, mbit) => {
      const cdp = await page.createCDPSession();
      await cdp.send("Network.enable");
      await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
      const at = (m) => cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 40, downloadThroughput: (m * 1e6) / 8, uploadThroughput: 5e6 / 8 });
      await at(mbit);
      return at;
    };
    const wide = (page) => page.evaluate(() => [window.__story.state().codec, window.__story.reel.doc.streams.find((s) => s.name === window.__story.state().codec)?.size[0], window.__story.reel.doc.streams.map((s) => s.size[0])]);
    // By the window.
    for (const [w, h, d, full] of [[1366, 768, 1, false], [1920, 1080, 1, true], [1536, 730, 1.25, true]]) {
      const { browser, page, errs } = await open(GL, [w, h, d]);
      await film(page, 2.9);
      const [name, size, sizes] = await wide(page);
      if (new Set(sizes).size < 2) {
        await browser.close();
        return ok(true, "this film has the one size");
      }
      ok(size === (full ? Math.max(...sizes) : Math.min(...sizes)), `a window of ${w}x${h} at ${d}: ${name}, ${size} wide`);
      if (!full) {
        // It grows: the whole film takes over, and nobody sees how.
        await page.evaluate(() => {
          window.__kinds = {};
          const f = () => {
            requestAnimationFrame(f);
            const { kind } = window.__story.state();
            window.__kinds[kind] = (window.__kinds[kind] ?? 0) + 1;
          };
          requestAnimationFrame(f);
        });
        const t0 = Date.now();
        await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
        while (Date.now() - t0 < 12000 && (await wide(page))[1] !== Math.max(...sizes)) await sleep(100);
        const took = (Date.now() - t0) / 1000;
        await sleep(1500);
        for (let i = 0; i < 25; i++) {
          await page.mouse.wheel({ deltaY: 160 });
          await sleep(60);
        }
        const [now, big] = await wide(page);
        const { kinds, mem, off } = await page.evaluate(() => {
          const s = window.__story.state();
          return { kinds: window.__kinds, mem: s.memory.textures, off: Math.abs(s.wanted - s.shown) };
        });
        ok(big === Math.max(...sizes) && !kinds.none && mem < 2.6e8, `the window grows to 1920x1080: ${now} after ${took.toFixed(1)} s, ${Object.entries(kinds).map(([k, n]) => `${k} ${n}`).join(", ")}, ${(mem / 1e6).toFixed(0)} MB of textures, ${off.toFixed(2)} of a frame off`);
      }
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
    // By the line: slow from the start; and one that is quick, then slow.
    {
      const { browser, page, errs } = await open();
      await line(page, 5);
      const t0 = Date.now();
      await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => window.__story, { timeout: 90000, polling: 50 });
      const [name, size, sizes] = await wide(page);
      // (A preview may be so light that the whole of it fits.)
      const needs = await page.evaluate(() => { const d = window.__story.reel.doc, one = d.streams.find((x) => x.name === window.__story.state().codec); return (one.bytes * 8) / (d.frames / d.fps) / 1e6; });
      ok(size === Math.min(...sizes) || needs < 3.5, `5 Mbit/s: ${name} (${needs.toFixed(1)} Mbit/s), ready after ${((Date.now() - t0) / 1000).toFixed(1)} s`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
    {
      const { browser, page, errs } = await open();
      const at = await line(page, 30);
      await film(page, 2.9);
      const was = await wide(page);
      await at(4);
      await page.evaluate(() => {
        window.__log = [];
        const f = (now) => {
          requestAnimationFrame(f);
          const s = window.__story.state();
          window.__log.push([now, s.kind, s.codec, s.t]);
        };
        requestAnimationFrame(f);
      });
      const on = async (seconds, until) => {
        const t0 = Date.now();
        while (Date.now() - t0 < seconds * 1000 && !(until && until(await wide(page)))) {
          await page.mouse.wheel({ deltaY: 160 });
          await sleep(60);
        }
        return (Date.now() - t0) / 1000;
      };
      const after = await on(20, (w) => w[0] !== was[0]);
      const now = await wide(page);
      await on(5);
      const log = await page.evaluate(() => window.__log);
      ok(was[1] === Math.max(...was[2]) && now[1] === Math.min(...now[2]), `30 Mbit/s, then 4, scrolling on: ${was[0]}, then ${now[0]} after ${after.toFixed(1)} s`);
      ok(log.every((l) => l[1] !== "none"), `never nothing: ${[...new Set(log.map((l) => l[1]))].map((k) => `${k} ${((log.filter((l) => l[1] === k).length / log.length) * 100).toFixed(0)}%`).join(", ")}`);
      // How long it as good as stood (under a fifth of its own pace, a second at a time) though the reader went on.
      let stood = 0;
      let from = null;
      for (let i = 0, k = 0; i < log.length; i++) {
        while (log[i][0] - log[k][0] > 1000) k++;
        if (log[i][0] - log[0][0] < 1000) continue;
        if (log[i][3] - log[k][3] < 0.2) from ??= log[k][0];
        else from = null;
        if (from !== null) stood = Math.max(stood, (log[i][0] - from) / 1000);
      }
      ok(stood < 3, `it stood for ${stood.toFixed(1)} s at the longest`);
      await at(60);
      const back = await on(45, (w) => w[1] === Math.max(...w[2]));
      ok((await wide(page))[1] === Math.max(...was[2]), `the line gets better: the whole film again after ${back.toFixed(0)} s`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
  },

  async fall() {
    // The video through the card.
    {
      const { browser, page, errs } = await open();
      await film(page, 2.9, "&codec=tape");
      await sleep(1500);
      const out = [];
      // (It goes on to the next resting place from there, back a little at the last: a video can only be sought that way.)
      for (const P of [4.28, 9.58, 21.36]) {
        await page.evaluate((P) => window.__story.jump(P), P);
        await sleep(4200);
        // (The stand-in has its number written on it. The real film hasn't: there it is what the player says.)
        out.push(await page.evaluate(async () => {
          const n = await window.__seen();
          const { shown, wanted } = window.__story.state();
          return [n < 0 ? +shown.toFixed(1) : n, wanted];
        }));
      }
      const off = out.map(([n, w]) => Math.abs(n - w));
      ok(Math.max(...off) <= 3, `the video alone: within ${Math.max(...off).toFixed(1)} frames after a leap (${out.map(([n, w]) => `${n} for ${w.toFixed(0)}`).join(", ")})`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
    // A browser that decodes, but whose card won't take the pictures: a stream whose pictures can be copied over; and
    // where nothing can be copied either, the video through the card.
    for (const none of [false, true]) {
      const { browser, page, errs } = await open();
      await page.evaluateOnNewDocument((none) => {
        const was = WebGL2RenderingContext.prototype.texImage2D;
        WebGL2RenderingContext.prototype.texImage2D = function (...a) {
          if (a.some((x) => x instanceof VideoFrame)) throw new TypeError("no VideoFrame here");
          return was.apply(this, a);
        };
        if (none) VideoFrame.prototype.copyTo = () => Promise.reject(new TypeError("no copy either"));
      }, none);
      await film(page, 4.28);
      await sleep(1500);
      const s = await page.evaluate(() => window.__story.state());
      ok((none ? s.kind === "tape" : /film|still|tape/.test(s.kind)) && Math.abs(s.shown - s.wanted) <= 3, `decoded pictures the card won't take${none ? ", nor can they be copied" : ""}: ${s.codec}, within ${Math.abs(s.shown - s.wanted).toFixed(1)} frames`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
    // The system takes the decoder back, again and again (it does, in a tab nobody looks at): the film goes on as it was.
    {
      const { browser, page, errs } = await open();
      await page.evaluateOnNewDocument(() => {
        window.__decs = [];
        const Was = window.VideoDecoder;
        window.VideoDecoder = class extends Was {
          constructor(o) {
            super(o);
            window.__decs.push([this, o]);
          }
        };
      });
      await film(page, 4.28);
      const was = await page.evaluate(() => window.__story.state().codec);
      for (let i = 0; i < 12; i++) {
        await page.evaluate(() => {
          const [d, o] = window.__decs.at(-1);
          // (The player may have put it away itself.)
          if (d.state === "closed") return;
          window.__taken = (window.__taken ?? 0) + 1;
          d.close();
          o.error(new DOMException("Codec reclaimed due to inactivity.", "QuotaExceededError"));
        });
        await sleep(120);
      }
      const taken = await page.evaluate(() => window.__taken);
      await page.evaluate(() => window.__story.jump(9.58));
      await sleep(1500);
      const s = await page.evaluate(() => window.__story.state());
      ok(taken > 0 && s.codec === was && s.kind === "film" && Math.abs(s.shown - s.wanted) < 1, `the decoder taken back ${taken} times: ${was}, then ${s.codec}, ${Math.abs(s.shown - s.wanted).toFixed(2)} of a frame off`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
    // No graphics at all: the video as it is.
    {
      const { browser, page, errs } = await open(["--disable-gpu", "--disable-3d-apis"]);
      await page.goto(`${base}/story/?at=4.28&hud=0`, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => window.__story || document.documentElement.dataset.st === "nofilm", { timeout: 60000, polling: 200 });
      await sleep(3000);
      const r = await page.evaluate(() => {
        const v = [...document.querySelectorAll(".st-film video")].find((v) => v.style.visibility !== "hidden");
        // (The video comes in pieces, and begins where the coded film does: with the way in, before the film's own nought.)
        const doc = window.__story?.reel.doc;
        const wanted = window.__story?.state().t + (doc?.lead ?? 0) / doc?.fps;
        const from = (doc?.tape.pieces.findLast(([, , first]) => first / doc.fps <= wanted)?.[2] ?? 0) / doc?.fps;
        return { st: document.documentElement.dataset.st, video: !!v, at: v?.currentTime + from, wanted };
      });
      ok(r.video && Math.abs(r.at - r.wanted) < 0.1, `no WebGL: the video on the page, at ${r.at?.toFixed(2)} s for ${r.wanted?.toFixed(2)}`);
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
    // Reduced motion: nothing drifts.
    {
      const { browser, page, errs } = await open();
      await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
      await film(page);
      const r = await page.evaluate(async () => {
        const { rests } = window.__story.state();
        window.__story.jump(rests[Math.round(rests.length / 3)]);
        await window.__sleep(1500);
        const a = window.__story.state().wanted;
        await window.__sleep(4000);
        return [a, window.__story.state().wanted];
      });
      ok(r[0] === r[1], "reduced motion: at rest the film stands still");
      ok(!errs.length, `no errors${errs.length ? ": " + errs[0] : ""}`);
      await browser.close();
    }
  },
};

for (const p of parts) {
  if (!run[p]) {
    console.log(`no such part: ${p}`);
    fails++;
    continue;
  }
  console.log(`${p}: (others are using ${((await busy()) * 100).toFixed(0)}% of the processor)`);
  const t = Date.now();
  await run[p]();
  console.log(`  (${((Date.now() - t) / 1000).toFixed(0)} s)`);
}
process.exit(fails ? 1 : 0);
