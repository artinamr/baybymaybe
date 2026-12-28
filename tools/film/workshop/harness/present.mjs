// present.mjs <base> <seconds> [query] [how=wheel|rest|slow]: how long the browser's Present takes, and what the page's thread and the card's thread do, frame by frame
import { createRequire } from "node:module";
import fs from "node:fs";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, secs = "6", query = "&hud=0", how = "wheel"] = process.argv;
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1920,1080"], defaultViewport: { width: 1920, height: 1080 } });
try {
  const p = await b.newPage();
  await p.goto(`${base}/story/?at=5.6${query}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story?.frames() > 5, { timeout: 60000 });
  await p.evaluate(() => (window.__story.player.ahead = 1e9));
  await new Promise((x) => setTimeout(x, 5000));
  const file = "C:/Nerodyn/story-film/player/shots/trace.json";
  await p.tracing.start({ path: file, categories: ["devtools.timeline", "gpu", "viz", "toplevel", "blink.user_timing", "disabled-by-default-devtools.timeline", "media", "gpu.angle", "disabled-by-default-gpu.service", "disabled-by-default-gpu.device"] });
  await p.evaluate(() => {
    window.G = [];
    let last = 0;
    const f = (n) => { if (last) window.G.push(n - last); last = n; window.go = requestAnimationFrame(f); };
    requestAnimationFrame(f);
    window.d0 = window.__story.state().decoded; window.o0 = window.__story.state().out;
  });
  const t0 = Date.now();
  if (how !== "rest") {
    await p.mouse.move(960, 540);
    while (Date.now() - t0 < +secs * 1000) { await p.mouse.wheel({ deltaY: how === "slow" ? 40 : 160 }); await new Promise((x) => setTimeout(x, 50)); }
  } else await new Promise((x) => setTimeout(x, +secs * 1000));
  const [G, out] = await p.evaluate(() => { cancelAnimationFrame(window.go); return [window.G, window.__story.state().out - window.o0]; });
  const el = (Date.now() - t0) / 1000;
  await p.tracing.stop();
  const T = JSON.parse(fs.readFileSync(file, "utf8")).traceEvents;
  const q = (a, k) => (a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(k * a.length))] : NaN).toFixed(1);
  const pr = T.filter((e) => e.name === "DXGISwapChainImageBacking::Present" && e.dur).map((e) => e.dur / 1000);
  const names = {};
  for (const e of T) if (e.name === "thread_name") names[e.pid + ":" + e.tid] = e.args.name;
  const top = (name, thread) => T.filter((e) => e.ph === "X" && e.name === name && names[e.pid + ":" + e.tid] === thread).reduce((s, e) => s + e.dur, 0) / 1000 / el;
  console.log(how.padEnd(6), `${G.length} frames in ${el.toFixed(1)} s, gaps med ${q(G, 0.5)} p95 ${q(G, 0.95)} worst ${q(G, 1)}, over 26: ${G.filter((g) => g > 26).length}; decoded ${(out / el).toFixed(0)} a second; Present ${pr.length}: med ${q(pr, 0.5)} p90 ${q(pr, 0.9)} worst ${q(pr, 1)}, over 10 ms: ${pr.filter((x) => x > 10).length}; page thread busy ${top("RunTask", "CrRendererMain").toFixed(0)} ms a second, card's thread ${top("RunTask", "CrGpuMain").toFixed(0)}`);
} finally { await b.close(); }
