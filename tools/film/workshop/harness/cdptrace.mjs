// where the time goes while the film is scrolled: a browser trace, the long gaps, and what each thread did in them
import { open, sleep } from "./chrome.mjs";
import fs from "node:fs";
const q = process.argv[2] || "";
const dir = Number(process.argv[3] || 1);
const { b, p } = await open();
await p.goto(`http://127.0.0.1:3141/?at=6${q ? "&" + q : ""}`);
await p.waitForFunction("window.READY || window.FAILED", { timeout: 60000 });
await sleep(6000);
await p.mouse.move(8, 1000);
const file = "C:/Nerodyn/story-film/player/shots/trace.json";
const wheel = async (ms) => { const t = Date.now(); while (Date.now() - t < ms) { await p.mouse.wheel({ deltaY: 260 * dir }); await sleep(30); } };
await wheel(1500);
await p.tracing.start({ path: file, categories: ["toplevel", "devtools.timeline", "gpu", "viz", "cc", "media", "benchmark", "blink.user_timing", "gpu.service", "disabled-by-default-gpu.service"] });
await wheel(4000);
await p.tracing.stop();
console.log(JSON.stringify(await p.evaluate(() => { const s = window.__story.state(); return { codec: s.codec, fps: s.fps, ready: s.ready, cost: s.cost, wait: s.wait }; })));
await b.close();
const T = JSON.parse(fs.readFileSync(file, "utf8")).traceEvents;
const names = {};
for (const e of T) if (e.name === "thread_name") names[e.pid + ":" + e.tid] = e.args.name;
const raf = T.filter((e) => e.name === "FireAnimationFrame" && e.ph === "X").sort((a, b) => a.ts - b.ts);
const gaps = raf.slice(1).map((e, i) => [e.ts - raf[i].ts, raf[i].ts, e.ts]);
const g = gaps.map((x) => x[0] / 1000).sort((a, b) => a - b);
console.log("rAF", raf.length, "median", g[g.length >> 1].toFixed(1), "p95", g[Math.floor(g.length * 0.95)].toFixed(1), "worst", g[g.length - 1].toFixed(1), " own time median", raf.map((e) => e.dur / 1000).sort((a, b) => a - b)[raf.length >> 1].toFixed(2), "worst", Math.max(...raf.map((e) => e.dur / 1000)).toFixed(1));
const long = gaps.filter((x) => x[0] > 30000).sort((a, b) => b[0] - a[0]).slice(0, 6);
const tot = (from, to, top = 14) => {
  const by = {};
  for (const e of T) {
    if (e.ph !== "X" || !e.dur) continue;
    const s = Math.max(e.ts, from), t = Math.min(e.ts + e.dur, to);
    if (t <= s) continue;
    const k = (names[e.pid + ":" + e.tid] || e.tid) + " | " + e.name;
    by[k] = (by[k] || 0) + (t - s) / 1000;
  }
  return Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, top).map(([k, v]) => `    ${v.toFixed(1).padStart(7)} ms  ${k}`).join("\n");
};
console.log("over the whole stretch:", ((raf.at(-1).ts - raf[0].ts) / 1000).toFixed(0), "ms\n" + tot(raf[0].ts, raf.at(-1).ts, 40));
for (const [d, a, z] of long) console.log(`a gap of ${(d / 1000).toFixed(1)} ms at ${((a - raf[0].ts) / 1000).toFixed(0)}\n` + tot(a, z));
