// clickgaps.mjs <base> <runs> <name=css> ...: slow frames in the 1.4 s after the click, for a few styles (a fresh browser each time)
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, runs, ...vars] = process.argv;
for (let r = 0; r < +runs; r++)
  for (const v of vars) {
    const [name, css = ""] = [v.slice(0, v.indexOf("=")), v.slice(v.indexOf("=") + 1)];
    const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 60000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
    try {
      const p = await b.newPage();
      await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
      if (css) await p.addStyleTag({ content: css });
      await p.waitForFunction(() => window.__story?.state().door?.full, { timeout: 40000 });
      await new Promise((x) => setTimeout(x, 900));
      const G = await p.evaluate(async () => {
        const G = [];
        let last = 0, on = true;
        const f = (now) => { if (last) G.push([now, now - last]); last = now; if (on) requestAnimationFrame(f); };
        requestAnimationFrame(f);
        await new Promise((x) => setTimeout(x, 300));
        const t = performance.now();
        [...document.querySelectorAll(".st-btn")].pop().click();
        await new Promise((x) => setTimeout(x, 1400));
        on = false;
        return G.map(([a, d]) => [a - t, d]);
      });
      const bad = G.filter((g) => g[1] > 20);
      console.log(name.padEnd(12), `lost ${bad.filter((g) => g[0] > 0).reduce((n, g) => n + Math.round(g[1] / 16.67) - 1, 0)} frames:`, bad.map((g) => `${g[1].toFixed(0)}@${g[0].toFixed(0)}`).join(" "));
    } finally { await b.close(); }
  }
