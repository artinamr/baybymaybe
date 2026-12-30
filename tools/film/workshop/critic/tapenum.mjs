// The number in the plain video's picture against the player's own word for it: node critic/tapenum.mjs <base> [query]
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, more = "&codec=tape"] = process.argv;
const [W, H] = (process.env.SIZE ?? "1920,1080").split(",").map(Number);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${W},${H}`], defaultViewport: { width: W, height: H } });
const page = await b.newPage();
page.on("pageerror", (e) => console.log("error", e.message));
await page.goto(`${base}/story/?at=2.9&hud=0${more}`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.frames() > 30 && /film|tape/.test(window.__story.state().kind), { timeout: 60000, polling: 60 });
await sleep(1500);
await page.evaluate(() => {
  const S = window.__story, p = S.player;
  p.probe = () => {
    const [W, H] = S.reel.doc.size;
    const at = (i) => {
      const [x, y] = p.place((656 + 40 * i) / W, 44 / H);
      const c = p.context, px = new Uint8Array(4);
      c.readPixels(Math.round(x), c.canvas.height - 1 - Math.round(y), 1, 1, c.RGBA, c.UNSIGNED_BYTE, px);
      return (px[0] + px[1] + px[2]) / 3;
    };
    const lit = at(0), dark = at(15);
    if (lit < 110 || lit - dark < 70) return void (window.__num = -1);
    let n = 0, b = 0;
    for (let i = 1; i < 15; i++) { b ^= at(i) > (lit + dark) / 2 ? 1 : 0; n = (n << 1) | b; }
    window.__num = n;
  };
});
for (const P of (process.env.AT ?? "4.28,9.58,21.36,0.1,6.94,28.2").split(",").map(Number)) {
  const log = await page.evaluate(async (P) => {
    const out = [];
    const t0 = performance.now();
    window.__story.jump(P);
    for (;;) {
      await new Promise((r) => requestAnimationFrame(r));
      const s = window.__story.state();
      const q = window.__story.player.tape?.pieces[window.__story.player.tape.on];
      out.push([Math.round(performance.now() - t0), s.kind, window.__num, s.shown.toFixed(1), s.wanted.toFixed(1), q?.el?.currentTime.toFixed(3), q?.seeking]);
      if (performance.now() - t0 > 3500) return out;
    }
  }, P);
  console.log("---", P);
  let last = -999;
  for (const l of log) if (l[0] - last > (+process.env.STEP || 330)) { console.log(l.join("  ")); last = l[0]; }
}
await b.close();
