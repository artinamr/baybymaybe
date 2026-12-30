// Let go near the end: does the film ever go back while it plays by itself?
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2] ?? "http://127.0.0.1:3147";
const from = Number(process.argv[3] ?? 25.55), secs = Number(process.argv[4] ?? 36);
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
  const tick = (now) => {
    requestAnimationFrame(tick);
    const s = window.__story.state();
    window.__L.push([now, s.playing, s.Ps, s.P, s.t]);
  };
  requestAnimationFrame(tick);
}, from);
await sleep(secs * 1000);
const L = await p.evaluate(() => window.__L);
let n = 0;
for (let i = 1; i < L.length; i++) if (L[i][1] && L[i - 1][1] && L[i][2] < L[i - 1][2] - 1e-6 && n++ < 12) console.log(((L[i][0] - L[0][0]) / 1000).toFixed(2), "s: Ps", L[i - 1][2].toFixed(6), "->", L[i][2].toFixed(6), " t", L[i - 1][4]?.toFixed(5), "->", L[i][4]?.toFixed(5));
console.log(n, "steps back of", L.length);
clearTimeout(enough);
await b.close();
process.exit(0);
