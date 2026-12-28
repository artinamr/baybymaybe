// Is there ever a frame with nothing in it? The page's own frames are run one
// after another on a clock this script keeps (so a slow machine, a fast one
// and one that changes its mind can all be played here), and straight after
// each frame, before the browser shows it, the film's canvas is read back.
//
//   node tools/qa/story-black.mjs http://localhost:3300 [from] [to] [WxH] [dpr]
//
// Reports every frame shown black (or far darker than the one before and the
// one after it), and every size the picture was drawn at.
import puppeteer from "puppeteer-core";
const [B = "http://localhost:3300", A = "2", Z = "6", WH = "640x400", D = "1.5"] = process.argv.slice(2);
const [W, H] = WH.split("x").map(Number);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/opt/pw-browsers/chromium", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", `--window-size=${W},${H}`] });
const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: Number(D) });
page.on("pageerror", (e) => console.log("ERROR", e.message));
await page.evaluateOnNewDocument(() => {
  const real = window.requestAnimationFrame.bind(window);
  let list = [];
  let id = 1;
  let now = 0;
  const T = (window.__t = { gap: 16.7, log: [], on: false, n: 0, P0: 0, P1: 0, len: 1 });
  performance.now = () => now;
  const c2 = document.createElement("canvas");
  c2.width = 48;
  c2.height = 30;
  const x = c2.getContext("2d", { willReadFrequently: true });
  window.requestAnimationFrame = (f) => (list.push([id, f]), id++);
  window.cancelAnimationFrame = (i) => (list = list.filter((l) => l[0] !== i));
  const tick = () => {
    real(tick);
    now += typeof T.gap === "function" ? T.gap(T.n) : T.gap;
    const run = list;
    list = [];
    for (const [, f] of run) f(now);
    if (!T.on) return;
    const cv = document.querySelector("canvas[data-engine]") || document.querySelector("canvas");
    if (!cv) return;
    x.drawImage(cv, 0, 0, 48, 30);
    const d = x.getImageData(0, 0, 48, 30).data;
    let s = 0;
    let top = 0;
    for (let i = 0; i < d.length; i += 4) {
      const l = d[i] * 0.21 + d[i + 1] * 0.72 + d[i + 2] * 0.07;
      s += l;
      if (l > top) top = l;
    }
    T.log.push([+(window.__story?.state().Ps ?? 0).toFixed(3), +(s / 1440).toFixed(2), Math.round(top), cv.width, cv.height]);
    T.n++;
  };
  real(tick);
});
await page.goto(`${B}/story/`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story, { timeout: 180000, polling: 300 });
const look = (log, name) => {
  if (process.env.DUMP) for (let i = 1; i < log.length; i++) if (log[i][3] !== log[i - 1][3]) console.log("   size changed:", JSON.stringify(log.slice(Math.max(0, i - 2), i + 3)));
  const bad = [];
  for (let i = 1; i < log.length - 1; i++) {
    const [P, m, top] = log[i];
    const a = log[i - 1][1];
    const b = log[i + 1][1];
    if ((top <= 6 && Math.min(a, b) > 1) || (m < 0.55 * Math.min(a, b) && Math.min(a, b) > 3)) bad.push(`${P} (${a} | ${m} | ${b})`);
  }
  const sizes = log.reduce((s, l) => (s.at(-1)?.[0] === `${l[3]}x${l[4]}` ? (s.at(-1)[1]++, s) : [...s, [`${l[3]}x${l[4]}`, 1]]), []);
  console.log(`${name}: ${log.length} frames, ${bad.length} black${bad.length ? `: ${bad.slice(0, 12).join(", ")}` : ""}`);
  console.log(`   drawn at ${sizes.map((s) => `${s[0]} (${s[1]})`).join(" → ")}`);
};
// 1. behind the door, on a machine that is too slow for the picture
const only = process.env.ONLY;
const grab = async (name, frames, gap) => {
  if (only && !name.includes(only)) return;
  await page.evaluate((g) => {
    window.__t.log = [];
    window.__t.n = 0;
    window.__t.gap = new Function("n", `return ${g}`);
    window.__t.on = true;
  }, gap);
  await page.waitForFunction((n) => window.__t.log.length >= n, { timeout: 500000, polling: 200 }, frames);
  look(await page.evaluate(() => ((window.__t.on = false), window.__t.log)), name);
};
await grab("behind the door, slow machine", 100, "26");
// 2. in the film, on a machine that is quick at a small size and slow at a large one
await page.evaluate(() => [...document.querySelectorAll("button")].find((b) => /silence/i.test(b.textContent))?.click());
await page.evaluate((P) => window.__story.jump(P), Number(A));
await grab("in the film, a machine that wavers", 620, "n % 400 < 280 ? 16.7 : 27");
await page.evaluate((P) => window.__story.jump(P), Number(Z));
await grab("in the film, further on", 200, "n % 160 < 80 ? 16.7 : 30");
await browser.close();
