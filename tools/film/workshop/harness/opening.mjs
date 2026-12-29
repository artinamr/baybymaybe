// opening.mjs <base>: how fast the film goes from the start until its first composed frame, a tenth of a second at a time
import { open, sleep } from "./chrome.mjs";
const [, , base] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
try {
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") && window.__story, { timeout: 60000 });
  await sleep(1200);
  await p.evaluate(() => {
    const log = (window.__log = []);
    const f = (now) => { requestAnimationFrame(f); const s = window.__story.state(); log.push([now, s.Ps, s.P, s.t, s.wait]); };
    [...document.querySelectorAll(".st-btn")].pop()?.click();
    requestAnimationFrame(f);
  });
  await sleep(15500);
  const L = await p.evaluate(() => window.__log);
  const t0 = L.find((l) => l[3] > -0.3)[0];
  let was = null;
  const out = [];
  for (let t = t0; t < L.at(-1)[0]; t += 100) {
    const i = L.findIndex((l) => l[0] >= t);
    if (i < 0) break;
    if (was !== null) out.push(`${((L[i][0] - t0) / 1000).toFixed(1)}:${((L[i][3] - L[was][3]) / ((L[i][0] - L[was][0]) / 1000)).toFixed(2)}${L[i][4] > 0.01 ? `w${L[i][4].toFixed(2)}` : ""}`);
    was = i;
  }
  console.log("seconds of film a second, each tenth:", out.join(" "));
  console.log("late frames (gap ms at second of film):", L.slice(1).map((l, i) => [l[0] - L[i][0], l[3]]).filter((g) => g[0] > 25).map((g) => g[0].toFixed(0) + "@" + g[1].toFixed(2)).join(" "));
  const gaps = L.slice(1).map((l, i) => l[0] - L[i][0]).sort((a, b) => a - b);
  console.log("frames", L.length, "gap median", gaps[gaps.length >> 1].toFixed(1), "p95", gaps[Math.floor(gaps.length * 0.95)].toFixed(1), "worst", gaps.at(-1).toFixed(1));
} finally { await b.close(); }
