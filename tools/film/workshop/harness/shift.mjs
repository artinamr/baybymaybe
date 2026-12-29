// shift.mjs <base> [w,h,dpr] [cpu] [mbit] : what moves on the page while the start screen comes up
import { open, sleep } from "./chrome.mjs";
const [, , base, size = "1440,810,1", cpu = "1", mbit = "20"] = process.argv;
const [w, h, dpr] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr });
const cdp = await p.createCDPSession();
if (+cpu > 1) await cdp.send("Emulation.setCPUThrottlingRate", { rate: +cpu });
await cdp.send("Network.enable");
await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 20, downloadThroughput: (+mbit * 1e6) / 8, uploadThroughput: 1e6 });
await p.evaluateOnNewDocument(() => {
  window.__ls = [];
  new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__ls.push({ t: e.startTime, v: e.value, s: e.sources.map((s) => [s.node?.className || s.node?.nodeName || "?", (s.node?.textContent || "").slice(0, 40), [s.previousRect, s.currentRect].map((r) => [r.x, r.y, r.width, r.height].map((n) => +n.toFixed(1)))]) }); }).observe({ type: "layout-shift", buffered: true });
});
await p.goto(`${base}/story/`);
await sleep(8000);
for (const e of await p.evaluate(() => window.__ls)) { console.log(e.t.toFixed(0), "ms", e.v.toFixed(4)); for (const s of e.s) console.log("   ", JSON.stringify(s)); }
console.log("fonts:", await p.evaluate(() => [...document.fonts].map((f) => `${f.family} ${f.status}`).join(", ")));
await b.close();
