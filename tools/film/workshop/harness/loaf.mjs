// The long frames on the way to the end: who took the time.
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2] ?? "http://127.0.0.1:3147";
const from = Number(process.argv[3] ?? 25.55), secs = Number(process.argv[4] ?? 34);
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 110000);
await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.state().ready, { timeout: 60000, polling: 60 });
await sleep(500);
await p.evaluate(() => document.querySelectorAll(".st-door .st-btn")[1]?.click());
await p.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
await sleep(1500);
await p.evaluate((P) => {
  window.__F = [];
  window.__G = [];
  new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__F.push({ at: e.startTime, ms: e.duration, block: e.blockingDuration, render: e.renderStart ? e.startTime + e.duration - e.renderStart : 0, style: e.styleAndLayoutStart ? e.startTime + e.duration - e.styleAndLayoutStart : 0, P: window.__story.state().Ps, scripts: e.scripts.map((s) => `${s.invokerType} ${s.invoker} ${s.sourceFunctionName} ${s.duration.toFixed(0)} ms (forced layout ${s.forcedStyleAndLayoutDuration.toFixed(0)})`) }); }).observe({ type: "long-animation-frame", buffered: false });
  let was = performance.now();
  const tick = (now) => { requestAnimationFrame(tick); if (now - was > 30) window.__G.push([now, now - was, window.__story.state().Ps]); was = now; };
  requestAnimationFrame(tick);
  window.__story.jump(P);
}, from);
await sleep(secs * 1000);
const { F, G } = await p.evaluate(() => ({ F: window.__F, G: window.__G }));
for (const g of G) console.log(`gap ${g[1].toFixed(0)} ms at P ${g[2].toFixed(2)} (${(g[0] / 1000).toFixed(2)} s)`);
for (const f of F) console.log(`long frame at ${(f.at / 1000).toFixed(2)} s: ${f.ms.toFixed(0)} ms (blocking ${f.block.toFixed(0)}), from render start ${f.render.toFixed(0)}, from style ${f.style.toFixed(0)}; ${f.scripts.join(" | ")}`);
clearTimeout(enough);
await b.close();
process.exit(0);
