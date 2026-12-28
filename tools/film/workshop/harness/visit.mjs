// node visit.mjs <base> [mbit] : what a first visit loads, when, and when the film can play
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2];
const mbit = Number(process.argv[3] || 20);
const { b, p } = await open({ w: 1440, h: 810 });
const cdp = await p.createCDPSession();
await cdp.send("Network.enable");
await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 40, downloadThroughput: (mbit * 1e6) / 8, uploadThroughput: 5e6 / 8 });
await p.evaluateOnNewDocument(() => {
  window.__marks = {};
  const see = () => {
    const d = document.documentElement;
    if (d) for (const a of ["data-st", "data-st-lit"]) if (d.hasAttribute(a) && !window.__marks[a + d.getAttribute(a)]) window.__marks[a + d.getAttribute(a)] = performance.now();
    if (window.__story && !window.__marks.story) window.__marks.story = performance.now();
    if (document.querySelector(".st-film canvas") && !window.__marks.canvas) window.__marks.canvas = performance.now();
    requestAnimationFrame(see);
  };
  requestAnimationFrame(see);
});
await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__marks.story, { timeout: 60000, polling: 50 });
await sleep(300);
const r = await p.evaluate(() => ({
  marks: window.__marks,
  fcp: performance.getEntriesByName("first-contentful-paint")[0]?.startTime,
  res: performance.getEntriesByType("resource").map((e) => [e.name.replace(location.origin, "").slice(-46), e.startTime | 0, e.responseStart | 0, e.responseEnd | 0, (e.encodedBodySize / 1024) | 0, e.initiatorType]),
}));
console.log("fcp", r.fcp | 0, Object.entries(r.marks).map(([k, v]) => `${k} ${v | 0}`).join(", "));
for (const x of r.res.sort((a, b) => a[1] - b[1])) console.log(String(x[1]).padStart(6), String(x[2]).padStart(6), String(x[3]).padStart(6), String(x[4]).padStart(6) + " KB", x[5].padEnd(8), x[0]);
await b.close();
