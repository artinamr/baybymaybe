// endtrace.mjs <base> [from P] [ms] : the film playing itself out from its last rest, traced; in the longest gaps what every thread did
import { open, sleep } from "./chrome.mjs";
const [, , base, from = "27.76", ms = "13000"] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
p.on("pageerror", (e) => console.log("ERR", String(e)));
await p.goto(`${base}/story/`);
await p.waitForFunction("window.__story?.state().ready", { timeout: 60000 });
await sleep(3500);
await p.evaluate(() => [...document.querySelectorAll(".st-btn")].pop()?.click());
await p.waitForFunction(() => window.__story.way() === null, { timeout: 20000 });
await sleep(800);
await p.evaluate((P) => window.__story.jump(P), +from);
await sleep(1500);
const cdp = await p.createCDPSession();
const T = [];
cdp.on("Tracing.dataCollected", (e) => T.push(...e.value));
await cdp.send("Tracing.start", { transferMode: "ReportEvents", traceConfig: { includedCategories: ["toplevel", "devtools.timeline", "disabled-by-default-devtools.timeline", "gpu", "cc", "blink.user_timing", "gpu.service", "disabled-by-default-gpu.service", "v8"] } });
await p.evaluate(() => { let was = 0; const f = (t) => { const s = window.__story.state(); if (was && t - was > 45) performance.mark(`GAP ${(t - was).toFixed(0)} P ${s.Ps.toFixed(3)}`); was = t; requestAnimationFrame(f); }; requestAnimationFrame(f); });
await sleep(+ms);
const done = new Promise((r) => cdp.once("Tracing.tracingComplete", r));
await cdp.send("Tracing.end");
await done;
console.log("at the end:", await p.evaluate(() => { const s = window.__story.state(); return `P ${s.Ps.toFixed(3)} playing ${s.playing}`; }));
await b.close();
const names = {}, procs = {};
for (const e of T) { if (e.name === "thread_name") names[`${e.pid}:${e.tid}`] = e.args.name; if (e.name === "process_name") procs[e.pid] = e.args.name; }
for (const m of T.filter((e) => /^GAP/.test(e.name))) console.log(m.name);
const raf = T.filter((e) => e.name === "FireAnimationFrame" && e.ph === "X").sort((a, b) => a.ts - b.ts);
let k = 1;
for (let i = 1; i < raf.length; i++) if (raf[i].ts - raf[i - 1].ts > raf[k].ts - raf[k - 1].ts) k = i;
const [a, z] = [raf[k - 1].ts, raf[k].ts];
console.log(`longest gap ${((z - a) / 1000).toFixed(0)} ms`);
const by = {};
for (const e of T) {
  if (e.ph !== "X" || !(e.dur > 4000) || e.ts + e.dur < a || e.ts > z) continue;
  const id = `${procs[e.pid] ?? e.pid} ${names[`${e.pid}:${e.tid}`] ?? e.tid}`;
  if (/VSync/.test(id)) continue;
  (by[id] ??= []).push(e);
}
for (const [id, l] of Object.entries(by)) {
  console.log("==", id);
  for (const e of l.sort((x, y) => x.ts - y.ts).slice(0, 30)) console.log(`   ${((e.ts - a) / 1000).toFixed(1).padStart(7)} +${(e.dur / 1000).toFixed(1).padStart(6)}  ${e.name} ${JSON.stringify(e.args?.data ?? e.args ?? {}).slice(0, 170)}`);
}
