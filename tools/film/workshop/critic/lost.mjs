// What each picture drawn after the card was reset holds: node critic/lost.mjs <base> [query]
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, more = ""] = process.argv;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1440,810"], defaultViewport: { width: 1440, height: 810 } });
const page = await b.newPage();
page.on("pageerror", (e) => console.log("error", e.message));
await page.goto(`${base}/story/?at=6.4&hud=0${more}`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.frames() > 30 && /film|tape/.test(window.__story.state().kind), { timeout: 60000, polling: 60 });
await sleep(1500);
await page.evaluate(() => {
  const p = window.__story.player;
  window.__log = [];
  const t0 = performance.now();
  const px = new Uint8Array(4 * 1440);
  p.probe = () => {
    const c = p.context;
    const [w, h] = [Math.min(1440, c.canvas.width), c.canvas.height];
    let least = 255, most = 0;
    const mid = [];
    for (let i = 1; i < 6; i++) {
      c.readPixels(0, Math.round((h * i) / 6), w, 1, c.RGBA, c.UNSIGNED_BYTE, px);
      if (i === 3) mid.push(...px.slice(4 * 700, 4 * 700 + 4));
      for (let k = 1; k < 4 * w; k += 28) { least = Math.min(least, px[k]); most = Math.max(most, px[k]); }
    }
    const s = p.state();
    window.__log.push([Math.round(performance.now() - t0), s.kind, least, most, mid.join(","), +s.shown.toFixed(1), +s.wanted.toFixed(1), +s.fading.toFixed(2), s.ready, c.getError()]);
  };
});
await page.evaluate(async () => {
  const lose = window.__story.player.context.getExtension("WEBGL_lose_context");
  lose.loseContext();
  await new Promise((r) => setTimeout(r, 400));
  lose.restoreContext();
});
await sleep(3500);
for (const l of (await page.evaluate(() => window.__log)).slice(0, 60)) console.log(l.join("  "));
await b.close();
