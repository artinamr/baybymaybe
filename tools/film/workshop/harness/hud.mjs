// hud.mjs <base> <runs> <from P> <seconds> <name=css> ...: the wheel turned with words and controls on, for a few styles, in turn (a fresh browser each time)
import { createRequire } from "node:module";
import { cpus } from "node:os";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, runs, from, secs, ...vars] = process.argv;
const [W, H, D] = (process.env.SIZE || "1920,1080,1").split(",").map(Number);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const idle = () => cpus().reduce(([i, t], c) => [i + c.times.idle, t + Object.values(c.times).reduce((a, b) => a + b, 0)], [0, 0]);
const q = (a, p) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(p * a.length))];
for (let r = 0; r < +runs; r++)
  for (const v of vars) {
    const [name, css = ""] = [v.slice(0, v.indexOf("=")), v.slice(v.indexOf("=") + 1)];
    const [i0, t0] = idle(); await sleep(500); const [i1, t1] = idle();
    const busy = 1 - (i1 - i0) / (t1 - t0);
    const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${W},${H}`], defaultViewport: { width: W, height: H, deviceScaleFactor: D } });
    const p = await b.newPage();
    await p.goto(`${base}/story/?at=${from}`, { waitUntil: "domcontentloaded" });
    if (css) await p.addStyleTag({ content: css });
    await p.waitForFunction(() => window.__story?.frames() > 5, { timeout: 60000, polling: 100 });
    await p.evaluate(() => (window.__story.player.ahead = 1e9));
    await sleep(3000);
    await p.mouse.move(8, H - 8);
    await p.evaluate(() => { const L = (window.__log = []); let last = 0; const f = (n) => { requestAnimationFrame(f); if (last) L.push([n - last, window.__story.state().P]); last = n; }; requestAnimationFrame(f); });
    const s = Date.now();
    while (Date.now() - s < +secs * 1000) { await p.mouse.wheel({ deltaY: 120 }); await sleep(60); }
    const L = (await p.evaluate(() => window.__log)).slice(20);
    const g = L.map((l) => l[0]);
    const slow = L.filter((l) => l[0] > 30).sort((x, y) => y[0] - x[0]).slice(0, 4).map((l) => `${l[0].toFixed(0)} at ${l[1].toFixed(2)}`);
    console.log(`${name.padEnd(10)} busy ${(busy * 100).toFixed(0).padStart(3)}%  ${g.length} frames, P to ${L.at(-1)[1].toFixed(2)}; gap median ${q(g, 0.5).toFixed(1)} p95 ${q(g, 0.95).toFixed(1)} worst ${q(g, 1).toFixed(0)}; over 25 ms ${g.filter((x) => x > 25).length}, over 45 ms ${g.filter((x) => x > 45).length}   (${slow.join(", ")})`);
    await b.close();
  }
