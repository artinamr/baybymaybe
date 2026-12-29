// joingpu.mjs <base>: the frames held up where the way in gives over to the scroll, and what every thread of the browser did in them
import { open, sleep } from "./chrome.mjs";
import fs from "node:fs";
const [, , base] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
const file = "C:/Nerodyn/story-film/player/shots/jointrace.json";
try {
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") && window.__story, { timeout: 60000 });
  await sleep(2500);
  await p.evaluate(() => {
    const raf = () => { if (window.__story.way() === null && window.__story.state().t >= 0) { performance.mark("JOIN"); window.__join = performance.now(); } else requestAnimationFrame(raf); };
    [...document.querySelectorAll(".st-btn")].pop().click();
    setTimeout(() => requestAnimationFrame(raf), 500);
  });
  await p.waitForFunction(() => window.__story.state().t > -0.9 && window.__story.way() !== null, { timeout: 30000, polling: 30 });
  await p.tracing.start({ path: file, categories: ["toplevel", "devtools.timeline", "gpu", "viz", "cc", "skia", "blink.user_timing", "gpu.service", "gpu.angle", "disabled-by-default-gpu.service"] });
  await p.waitForFunction(() => window.__join && performance.now() - window.__join > 900, { timeout: 30000, polling: 60 });
  await p.tracing.stop();
} finally { await b.close(); }
const T = JSON.parse(fs.readFileSync(file, "utf8")).traceEvents;
const names = {};
for (const e of T) if (e.name === "thread_name") names[e.pid + ":" + e.tid] = e.args.name;
const join = T.find((e) => e.name === "JOIN").ts;
const raf = T.filter((e) => e.name === "FireAnimationFrame" && e.ph === "X").sort((a, b) => a.ts - b.ts);
const gaps = raf.slice(1).map((e, i) => [e.ts - raf[i].ts, raf[i].ts, e.ts]).filter((g) => g[0] > 30000 && g[2] > join - 100000).sort((a, b) => b[0] - a[0]).slice(0, 3);
console.log("frames", raf.length, "gaps:", gaps.map((g) => `${(g[0] / 1000).toFixed(0)} ms at ${((g[1] - join) / 1000).toFixed(0)}`).join(", ") || "none over 30 ms");
for (const [d, from, to] of gaps.slice(0, 2)) {
  console.log(`\na gap of ${(d / 1000).toFixed(0)} ms from ${((from - join) / 1000).toFixed(0)} on:`);
  const long = T.filter((e) => e.ph === "X" && e.dur > 12000 && e.ts < to && e.ts + e.dur > from).sort((a, b) => a.ts - b.ts);
  const seen = {};
  for (const e of long) {
    const k = (names[e.pid + ":" + e.tid] || e.tid) + " | " + e.name;
    if ((seen[k] = (seen[k] ?? 0) + 1) > 3) continue;
    console.log(`   ${((e.ts - join) / 1000).toFixed(0).padStart(5)}  ${(e.dur / 1000).toFixed(0).padStart(4)} ms  ${k}  ${JSON.stringify(e.args ?? {}).slice(0, 160)}`);
  }
}
