// Let go near the end: where the film gets to by itself, second by second.
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2] ?? "http://127.0.0.1:3147";
const from = Number(process.argv[3] ?? 25.55), secs = Number(process.argv[4] ?? 66);
const { b, p } = await open({ w: 1280, h: 720, dpr: 1 });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 110000);
await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.state().ready, { timeout: 60000, polling: 60 });
await sleep(500);
await p.evaluate(() => document.querySelectorAll(".st-door .st-btn")[1]?.click());
await p.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
await p.evaluate((P) => {
  window.__story.jump(P);
  window.__L = [];
  const t0 = performance.now();
  let was = "";
  const tick = () => {
    requestAnimationFrame(tick);
    const s = window.__story.state();
    const what = `${s.playing ? "plays" : "stands"}${s.Ps > 29.598 ? " at the end" : ""}`;
    if (what !== was) window.__L.push([((performance.now() - t0) / 1000).toFixed(1), what, s.P.toFixed(4), s.Ps.toFixed(4), Math.round(scrollY)]);
    was = what;
  };
  tick();
}, from);
for (let i = 0; i < secs / 6; i++) {
  await sleep(6000);
  const s = await p.evaluate(() => { const s = window.__story.state(); return [s.P.toFixed(4), s.Ps.toFixed(4), s.playing, s.drift, Math.round(scrollY), document.documentElement.dataset.st]; });
  console.log((i + 1) * 6, s.join(" "));
}
console.log((await p.evaluate(() => window.__L)).map((x) => x.join(" ")).join("\n"));
clearTimeout(enough);
await b.close();
process.exit(0);
