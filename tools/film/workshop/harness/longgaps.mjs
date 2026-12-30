// longgaps.mjs <base> [seconds] [query] [how=wheel|clock]: a trace of a steady scroll; what fills the gaps between animation frames that are too long
import { createRequire } from "node:module";
import fs from "node:fs";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, secs = "10", query = "&hud=0", how = "wheel"] = process.argv;
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--autoplay-policy=no-user-gesture-required", "--window-size=1920,1080"], defaultViewport: { width: 1920, height: 1080 } });
try {
  const p = await b.newPage();
  await p.goto(`${base}/story/?at=5.6${query}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story?.frames() > 5, { timeout: 60000 });
  await p.evaluate(() => (window.__story.player.ahead = 1e9));
  if (process.env.SOUND) await p.evaluate(() => document.querySelector(".st-sound").click());
  await new Promise((x) => setTimeout(x, 5000));
  const file = "C:/Nerodyn/story-film/player/shots/trace.json";
  await p.tracing.start({ path: file, categories: ["devtools.timeline", "disabled-by-default-devtools.timeline", "gpu", "viz", "cc", "blink", "v8", "disabled-by-default-v8.gc", "toplevel", "media", "gpu.angle", "blink.user_timing"] });
  await p.evaluate(() => {
    window.G = [];
    let last = 0;
    const f = (n) => { if (last) window.G.push([n, n - last]); last = n; performance.mark("raf"); window.go = requestAnimationFrame(f); };
    requestAnimationFrame(f);
  });
  const t0 = Date.now();
  if (how === "wheel") {
    await p.mouse.move(960, 540);
    while (Date.now() - t0 < +secs * 1000) { await p.mouse.wheel({ deltaY: 160 }); await new Promise((x) => setTimeout(x, 50)); }
  } else {
    // (no input events at all: the page itself pushes the scroll along)
    await p.evaluate((ms) => new Promise((done) => {
      const t0 = performance.now();
      const f = () => { window.scrollBy(0, 40); if (performance.now() - t0 < ms) requestAnimationFrame(f); else done(); };
      requestAnimationFrame(f);
    }), +secs * 1000);
  }
  const G = await p.evaluate(() => { cancelAnimationFrame(window.go); return window.G; });
  await p.tracing.stop();
  const over = G.filter((g) => g[1] > 26);
  console.log(`${G.length} frames, over 26 ms: ${over.length}, over 34: ${G.filter((g) => g[1] > 34).length}, worst ${Math.max(...G.map((g) => g[1])).toFixed(1)}`);
  const T = JSON.parse(fs.readFileSync(file, "utf8")).traceEvents;
  const names = {};
  const procs = {};
  for (const e of T) {
    if (e.name === "thread_name") names[e.pid + ":" + e.tid] = e.args.name;
    if (e.name === "process_name") procs[e.pid] = e.args.name;
  }
  const marks = T.filter((e) => e.name === "raf" && e.cat?.includes("user_timing")).map((e) => [e.ts, e.pid, e.tid]);
  const pid = marks[0]?.[1];
  // Every pair of marks too far apart, and what ran meanwhile, thread by thread (only what isn't inside something else).
  const X = T.filter((e) => e.ph === "X" && e.dur > 1500);
  let shown = 0;
  for (let i = 1; i < marks.length && shown < 9; i++) {
    const [a, z] = [marks[i - 1][0], marks[i][0]];
    if (z - a < 30000) continue;
    shown++;
    console.log(`\n--- ${((z - a) / 1000).toFixed(1)} ms, at ${((a - marks[0][0]) / 1e6).toFixed(2)} s`);
    const by = {};
    for (const e of X) {
      if (e.ts > z || e.ts + e.dur < a) continue;
      const key = `${procs[e.pid] ?? "?"} / ${names[e.pid + ":" + e.tid] ?? e.tid}`;
      (by[key] ??= []).push(e);
    }
    for (const [k, es] of Object.entries(by)) {
      es.sort((x, y) => x.ts - y.ts || y.dur - x.dur);
      const line = es.slice(0, 60).map((e) => [e, es.some((o) => o !== e && o.ts <= e.ts && o.ts + o.dur >= e.ts + e.dur && o.dur > e.dur)]).filter(([e, inner]) => !inner || e.dur > 6000).map(([e, inner]) => `${inner ? "  >" : ""}${e.name}${e.args?.data?.functionName ? "(" + e.args.data.functionName + ")" : ""} ${((e.ts - a) / 1000).toFixed(1)}+${(e.dur / 1000).toFixed(1)}`);
      console.log(`  ${k}: ${line.slice(0, 14).join(" | ")}`);
    }
  }
} finally { await b.close(); }
