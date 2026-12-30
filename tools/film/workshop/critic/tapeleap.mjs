// The plain video after a leap, frame by frame: node critic/tapeleap.mjs <base> [query]
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, more = "&codec=tape"] = process.argv;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1440,810"], defaultViewport: { width: 1440, height: 810 } });
const page = await b.newPage();
page.on("pageerror", (e) => console.log("error", e.message));
await page.goto(`${base}/story/?at=2.9&hud=0${more}`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.frames() > 30 && /film|tape/.test(window.__story.state().kind), { timeout: 60000, polling: 60 });
await sleep(1500);
for (const P of [4.28, 9.58, 21.36]) {
  const log = await page.evaluate(async (P) => {
    const out = [];
    const t0 = performance.now();
    window.__story.jump(P);
    for (;;) {
      await new Promise((r) => requestAnimationFrame(r));
      const s = window.__story.state();
      const p = window.__story.player;
      const v = p.tape.pieces.map((q, i) => (q.el ? `${i}${q.up ? "" : "?"}${q.seeking ? "~" : ""}@${q.at.toFixed(2)}` : "")).filter(Boolean).join(" ");
      out.push([Math.round(performance.now() - t0), s.P.toFixed(3), s.Ps.toFixed(3), s.kind, s.shown.toFixed(1), s.wanted.toFixed(1), v, p.tape.on, s.wait.toFixed(2)]);
      if (performance.now() - t0 > 3500) return out;
    }
  }, P);
  console.log("---", P);
  let last = -999;
  for (const l of log) if (l[0] - last > 140) { console.log(l.join("  ")); last = l[0]; }
}
await b.close();
