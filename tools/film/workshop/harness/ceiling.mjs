// ceiling.mjs <base> <rounds> <name=query>... : the wheel at the ceiling, for a few ways of opening the page, turn about: gaps between frames
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, rounds = "3", ...vars] = process.argv;
const secs = +(process.env.SECS || 7);
const [W, H] = (process.env.SIZE || "1920,1080").split(",").map(Number);
const q = (a, k) => (a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(k * a.length))] : NaN).toFixed(1);
for (let r = 0; r < +rounds; r++)
  for (const v of vars) {
    const i = v.indexOf("=");
    const [name, query] = [v.slice(0, i), v.slice(i + 1)];
    const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${W},${H}`], defaultViewport: { width: W, height: H } });
    try {
      const p = await b.newPage();
      const [qs, css] = query.split("|");
      await p.goto(`${base}/story/?at=5.2${qs}`, { waitUntil: "domcontentloaded" });
      await p.waitForFunction(() => window.__story?.frames() > 5, { timeout: 60000 });
      if (css) await p.addStyleTag({ content: css });
      await p.evaluate(() => (window.__story.player.ahead = 1e9));
      await new Promise((x) => setTimeout(x, 5000));
      await p.mouse.move(8, H - 8);
      await p.evaluate(() => {
        window.G = [];
        let last = 0;
        const f = (n) => { const s = window.__story.state(); if (last) window.G.push([n - last, s.wanted, s.shown, s.kind, s.wait]); last = n; window.go = requestAnimationFrame(f); };
        requestAnimationFrame(f);
      });
      const t0 = Date.now();
      while (Date.now() - t0 < secs * 1000) { await p.mouse.wheel({ deltaY: 260 }); await new Promise((x) => setTimeout(x, 30)); }
      const G = await p.evaluate(() => { cancelAnimationFrame(window.go); return window.G; });
      const L = G.slice(60);
      const g = L.map((x) => x[0]);
      const el = g.reduce((s, x) => s + x, 0) / 1000;
      console.log(name.padEnd(12), `${L.length} frames, ${(Math.abs(L[L.length - 1][1] - L[0][1]) / el).toFixed(0)} film pictures a second; gaps med ${q(g, 0.5)} p90 ${q(g, 0.9)} p95 ${q(g, 0.95)} worst ${q(g, 1)}, over 26: ${g.filter((x) => x > 26).length}, over 40: ${g.filter((x) => x > 40).length}`);
    } finally { await b.close(); }
  }
