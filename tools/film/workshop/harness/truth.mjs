// Is the picture on the page the picture that was made? truth.mjs <base> <seconds,...> [w,h] : writes shots/truth-<t>.png and its window onto the picture.
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, secs, size = "1920,1080", more = ""] = process.argv;
const [W, H] = size.split(",").map(Number);
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${W},${H}`], defaultViewport: { width: W, height: H, deviceScaleFactor: 1 } });
const p = await b.newPage();
p.on("pageerror", (e) => console.log("ERR", e.message));
await p.goto(`${base}/story/?at=0.3&freeze=1&hud=0&scale=1${more}`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 3, { timeout: 60000 });
const out = [];
for (const t of secs.split(",").map(Number)) {
  const r = await p.evaluate(async (t) => {
    const S = window.__story;
    // the scroll for a second of film
    let a = 0, c = 29.55;
    for (let i = 0; i < 50; i++) { const m = (a + c) / 2; if (S.reel.t(m) < t) a = m; else c = m; }
    S.jump(a);
    const raf = () => new Promise((r) => requestAnimationFrame(r));
    const t0 = performance.now();
    let s, n = 0;
    do { await raf(); s = S.state(); n = s.kind === "film" && Math.abs(s.shown - s.wanted) < 1 && !s.fading ? n + 1 : 0; } while (n < 4 && performance.now() - t0 < 8000);
    const v = S.player.view();
    return { t, frame: s.shown, wanted: s.wanted, codec: s.codec, kind: s.kind, v: [v.cx, v.cy, v.hx, v.hy] };
  }, t);
  await p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/truth-${t}.png` });
  out.push(r);
}
fs.writeFileSync("C:/Nerodyn/story-film/player/shots/truth.json", JSON.stringify(out));
console.log(out.map((r) => `${r.t}: ${r.kind} ${r.frame.toFixed(2)} of ${r.wanted.toFixed(2)} (${r.codec})`).join("\n"));
await b.close();
