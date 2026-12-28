// skim.mjs <base> <rounds> [query]: the wheel at the ceiling, with every picture brought to the card and with every other (turn about, in one page)
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, rounds = "3", query = "&hud=0", secs = "7"] = process.argv;
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1920,1080"], defaultViewport: { width: 1920, height: 1080 } });
try {
  const p = await b.newPage();
  await p.goto(`${base}/story/?at=3${query}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story?.frames() > 5, { timeout: 60000 });
  await p.evaluate(() => (window.__story.player.ahead = 1e9));
  await new Promise((x) => setTimeout(x, 7000));
  const q = (a, k) => (a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(k * a.length))] : NaN).toFixed(1);
  await p.mouse.move(960, 540);
  for (let r = 0; r < +rounds; r++)
    for (const no of [true, false]) {
      await p.evaluate((no) => {
        window.__noskim = no;
        window.__story.jump(5.2);
      }, no);
      await new Promise((x) => setTimeout(x, 1500));
      await p.evaluate(() => {
        window.G = [];
        let last = 0;
        const f = (n) => { const s = window.__story.state(); if (last) window.G.push([n - last, s.wanted, s.shown, s.kind, s.wait]); last = n; window.go = requestAnimationFrame(f); };
        requestAnimationFrame(f);
        const s = window.__story.state();
        window.o0 = [s.out, s.skipped];
      });
      const t0 = Date.now();
      while (Date.now() - t0 < +secs * 1000) { await p.mouse.wheel({ deltaY: 260 }); await new Promise((x) => setTimeout(x, 30)); }
      const [G, out, sk] = await p.evaluate(() => { cancelAnimationFrame(window.go); const s = window.__story.state(); return [window.G, s.out - window.o0[0], s.skipped - window.o0[1]]; });
      // ...and let it come to rest.
      const rest = await p.evaluate(async () => {
        const S = window.__story, t0 = performance.now(), L = [];
        while (performance.now() - t0 < 2500) { await new Promise((x) => requestAnimationFrame(x)); const s = S.state(); L.push([performance.now() - t0, Math.abs(s.shown - s.wanted), s.kind, s.wait]); }
        return { off: L.filter((l) => l[1] > 1.01 || l[2] !== "film").length, wait: Math.max(...L.map((l) => l[3])), n: L.length, last: L[L.length - 1][1] };
      });
      const L = G.slice(60);
      const g = L.map((x) => x[0]);
      const el = g.reduce((s, x) => s + x, 0) / 1000;
      // How evenly it runs: what is shown against where it should be, picture after picture of the screen.
      const step = L.slice(1).map((x, i) => [x[2] - L[i][2], x[1] - L[i][1]]);
      const jerk = Math.sqrt(step.reduce((s, [a, w]) => s + (a - w) ** 2, 0) / step.length);
      const mean = step.reduce((s, x) => s + x[1], 0) / step.length;
      const uneven = Math.sqrt(step.reduce((s, [a]) => s + (a - mean) ** 2, 0) / step.length) / mean;
      console.log(no ? "every one  " : "every other", `${L.length} frames, ${(Math.abs(L[L.length - 1][1] - L[0][1]) / el).toFixed(0)} film pictures a second; gaps med ${q(g, 0.5)} p90 ${q(g, 0.9)} p95 ${q(g, 0.95)} worst ${q(g, 1)}, over 26: ${g.filter((x) => x > 26).length}, over 40: ${g.filter((x) => x > 40).length}; decoded ${out}, passed over ${sk}; off by ${q(L.map((x) => Math.abs(x[1] - x[2])), 0.95)}; steps off ${jerk.toFixed(2)}, uneven ${(uneven * 100).toFixed(0)}%; held back ${(Math.max(...L.map((x) => x[4])) * 100).toFixed(0)}% | coming to rest: ${rest.off} of ${rest.n} not the one, held back ${(rest.wait * 100).toFixed(0)}%, at last off ${rest.last.toFixed(2)}`);
    }
} finally { await b.close(); }
