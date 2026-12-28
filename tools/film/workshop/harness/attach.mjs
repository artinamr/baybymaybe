// attach.mjs <base>: how long the score takes to set itself up, cold (at the click)
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base] = process.argv;
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 60000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--autoplay-policy=no-user-gesture-required"], defaultViewport: { width: 1440, height: 810 } });
try {
  const p = await b.newPage();
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story, { timeout: 60000 });
  await new Promise((x) => setTimeout(x, 1500));
  const r = await p.evaluate(async () => {
    const out = [];
    for (let i = 0; i < 3; i++) {
      const t0 = performance.now();
      const ctx = new AudioContext();
      const t1 = performance.now();
      const s = new window.__story.Score();
      s.attach(ctx);
      const t2 = performance.now();
      out.push([+(t1 - t0).toFixed(1), +(t2 - t1).toFixed(1), ctx.sampleRate]);
      await new Promise((x) => setTimeout(x, 400));
      await ctx.close();
    }
    return out;
  });
  console.log("context ms, attach ms, rate:", JSON.stringify(r));
} finally { await b.close(); }
