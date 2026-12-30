// The story film in Firefox: does it show the same pictures as Chrome, does it move them, and does it keep up.
//
// usage: node tools/qa/film-firefox.mjs <base> [av1,h264,...]
//   e.g. node tools/qa/film-firefox.mjs http://127.0.0.1:3147
//   FIREFOX=<firefox.exe> (Mozilla's own copy, unpacked anywhere), CHROME=<chrome.exe>
//   The streams named (default: those the film has) are each asked for by name; and once it chooses for itself.
// First Chrome says how some places look, then Firefox shows them, one browser at a time. About a minute.
// (Its gaps say little: without a window Firefox draws a frame every 31 ms, an empty one too.)
import puppeteer from "puppeteer-core";
import { existsSync, readdirSync } from "node:fs";

const base = process.argv[2] ?? "http://127.0.0.1:3147";
const HOME = "C:/Nerodyn/tools/browsers/firefox";
const FIREFOX = process.env.FIREFOX ?? (existsSync(HOME) ? readdirSync(HOME).map((d) => `${HOME}/${d}/core/firefox.exe`).find(existsSync) : null);
const CHROME = process.env.CHROME ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
if (!FIREFOX) {
  console.log("no Firefox here: FIREFOX=<firefox.exe>");
  process.exit(1);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let bad = 0;
const ok = (good, text) => {
  console.log(good ? "PASS" : "FAIL", text);
  if (!good) bad++;
};
/** Places in the film (screens): a composed frame by night, one with small print, the turn, by day; and one between two pictures. */
const PLACES = [2.06, 7.49, 15.38, 19.01, 26.68];

async function open(browser) {
  const firefox = browser === "firefox";
  const b = await puppeteer.launch({
    browser,
    executablePath: firefox ? FIREFOX : CHROME,
    headless: true,
    args: firefox ? [] : ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"],
    defaultViewport: { width: 1440, height: 810, deviceScaleFactor: 1 },
  });
  const errs = [];
  const page = async () => {
    const p = await b.newPage();
    p.on("pageerror", (e) => errs.push(e.message ?? `${e}`));
    p.on("console", (m) => ["error"].includes(m.type()) && errs.push(m.text()));
    return p;
  };
  return { b, page, errs };
}
const settled = (p) =>
  p
    .waitForFunction(() => {
      const s = window.__story?.state();
      return s && ["film", "still", "tape"].includes(s.kind) && !s.draft && !s.fading && Math.abs(s.shown - s.wanted) < (s.kind === "tape" ? 2 : 0.1) && window.__story.frames() > 20;
    }, { timeout: 40000, polling: 60 })
    .then(() => true, () => false);
/** The picture at a place, standing: the mean colour of 32 x 18 fields. */
const picture = async (page, query, P) => {
  // (A page of its own, closed after: Firefox keeps the ones it has left, with all they hold, and after a dozen a small machine stands still.)
  const p = await page();
  // (At one size: left to itself it draws fewer pixels where the machine is busy, and no two such pictures are alike.)
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=full&scale=1${query}`, { waitUntil: "domcontentloaded" });
  const there = await settled(p);
  await sleep(900);
  const said = await p.evaluate((there) => {
    const { player } = window.__story;
    const c = player.context.canvas;
    const [W, H] = [c.width, c.height];
    const px = player.read(0, 0, W, H);
    const out = [];
    for (let j = 0; j < 18; j++)
      for (let i = 0; i < 32; i++) {
        const [x0, x1, y0, y1] = [(i * W) / 32, ((i + 1) * W) / 32, (j * H) / 18, ((j + 1) * H) / 18].map(Math.round);
        const s = [0, 0, 0];
        let n = 0;
        for (let y = y0; y < y1; y += 3) for (let x = x0; x < x1; x += 3, n++) for (let k = 0; k < 3; k++) s[k] += px[(y * W + x) * 4 + k];
        out.push(...s.map((v) => v / n));
      }
    const s = window.__story.state();
    return { there, codec: s.codec, hard: s.hard, moves: s.moves, kind: s.kind, off: Math.abs(s.shown - s.wanted), shown: s.shown, out };
  }, there);
  await p.close();
  return said;
};

let streams = process.argv[3]?.split(",");
const own = {};
{
  const { b, page } = await open("chrome");
  const p = await page();
  await p.goto(`${base}/story/?at=2.06&freeze=1`, { waitUntil: "domcontentloaded" });
  await settled(p);
  streams ??= [...new Set((await p.evaluate(() => window.__story.reel.doc.streams.map((s) => s.name.split("-")[0]))))];
  // (Each stream against its own in Chrome: no two of them are quite alike. If Chrome doesn't take it, against H.264.)
  for (const codec of streams) for (const P of codec === streams[0] ? PLACES : PLACES.slice(0, 3)) own[codec + P] = await picture(page, `&codec=${codec}`, P);
  await b.close();
}

{
  const { b, page, errs } = await open("firefox");
  console.log(await b.version(), "streams:", streams.join(", "));
  for (const codec of streams) {
    const off = [];
    let last = null;
    for (const P of codec === streams[0] ? PLACES : PLACES.slice(0, 3)) {
      const s = (last = await picture(page, `&codec=${codec}`, P));
      if (s.codec.split("-")[0] !== codec) break;
      const it = own[codec + P];
      const d = s.out.map((v, i) => Math.abs(v - it.out[i]));
      const most = Math.max(...d);
      const at = Math.floor(d.indexOf(most) / 3);
      off.push([most, d.reduce((a, c) => a + c, 0) / d.length, s.there && s.off < 0.1]);
      if (process.env.SAY) console.log(`     P ${P}: ${s.kind}, ${most.toFixed(1)} at field ${at % 32}, ${Math.floor(at / 32)} (${s.out.slice(at * 3, at * 3 + 3).map((v) => v.toFixed(0))} and in Chrome ${it.out.slice(at * 3, at * 3 + 3).map((v) => v.toFixed(0))}), ${off.at(-1)[1].toFixed(2)} on average; picture ${s.shown.toFixed(2)}, in Chrome ${it.shown.toFixed(2)} (${it.codec})`);
    }
    const worst = Math.max(...off.map((o) => o[0]));
    const as = last.codec.split("-")[0];
    if (as !== codec) console.log(`     (${codec}: this Firefox doesn't take it here, and plays ${last.codec})`);
    else ok(off.every((o) => o[2]) && worst < 4 && Math.max(...off.map((o) => o[1])) < 1, `${last.codec}: the pictures are Chrome's (fields at most ${worst.toFixed(1)} of 255 apart, ${Math.max(...off.map((o) => o[1])).toFixed(2)} on average; moved between pictures: ${last.moves ? "yes" : "no"})`);
  }
  ok(!errs.length, `no errors${errs.length ? `: ${[...new Set(errs)].slice(0, 3).join(" | ")}` : ""}`);
  errs.length = 0;

  // As a reader has it: through the door, the way in, then a scroll through the night.
  const p = await page();
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  const t0 = Date.now();
  await p.waitForFunction(() => window.__story?.player.ready, { timeout: 60000, polling: 60 });
  const took = Date.now() - t0;
  await sleep(800);
  await p.evaluate(() => document.querySelectorAll(".st-door .st-btn")[1].click());
  await p.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
  await p.evaluate(() => {
    const log = (window.__log = []);
    const f = (now) => {
      requestAnimationFrame(f);
      const s = window.__story.state();
      log.push([now, s.Ps, Math.abs(s.shown - s.wanted), s.kind]);
    };
    requestAnimationFrame(f);
  });
  await p.mouse.move(900, 400);
  for (let i = 0; i < 90; i++) {
    await p.mouse.wheel({ deltaY: 120 });
    await sleep(70);
  }
  await sleep(2500);
  const [L, s] = await p.evaluate(() => [window.__log, window.__story.state()]);
  const gaps = L.slice(1).map((l, i) => l[0] - L[i][0]).sort((a, b) => a - b);
  const at = (k) => gaps[Math.min(gaps.length - 1, Math.floor(gaps.length * k))];
  const late = L.filter((l) => l[2] > 1).length / L.length;
  const none = L.filter((l) => l[3] === "none").length;
  // (How far it got says how busy the machine is: the film's clock never takes a step a reader couldn't follow.)
  ok(L.at(-1)[1] - L[0][1] > 1.5 && !none && late < 0.1, `ready after ${took} ms, then a scroll of ${(L.at(-1)[1] - L[0][1]).toFixed(1)} screens (${s.codec}${s.hard ? ", by the card" : ""}, ${s.canvas.join(" x ")}): the picture that is wanted in ${((1 - late) * 100).toFixed(1)}% of the frames, never none; gaps median ${at(0.5).toFixed(1)}, p95 ${at(0.95).toFixed(1)}, worst ${gaps.at(-1).toFixed(0)} ms`);
  ok(!errs.length, `no errors${errs.length ? `: ${[...new Set(errs)].slice(0, 3).join(" | ")}` : ""}`);
  await b.close();
}
process.exit(bad ? 1 : 0);
