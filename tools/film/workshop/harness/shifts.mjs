// shifts.mjs <base> [w,h]: what moves on the page while it loads.
import { open, sleep } from "./chrome.mjs";
const [, , base, size = "1440,810"] = process.argv;
const [w, h] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr: 1 });
await p.evaluateOnNewDocument(() => {
  window.__s = [];
  new PerformanceObserver((l) => l.getEntries().forEach((e) => window.__s.push([Math.round(e.startTime), +e.value.toFixed(4), ...(e.sources ?? []).map((s) => {
    const n = s.node, a = s.previousRect, c = s.currentRect;
    return `${n?.nodeName}.${n?.className?.baseVal ?? n?.className ?? ""} "${(n?.textContent ?? "").slice(0, 24)}" ${[a.x, a.y, a.width, a.height].map(Math.round)} -> ${[c.x, c.y, c.width, c.height].map(Math.round)}`;
  })]))).observe({ type: "layout-shift", buffered: true });
});
if (process.argv[4]) await (await p.createCDPSession()).send("Emulation.setCPUThrottlingRate", { rate: Number(process.argv[4]) });
if (process.argv[5]) await (await p.createCDPSession()).send("Network.emulateNetworkConditions", { offline: false, latency: 40, downloadThroughput: Number(process.argv[5]) * 125000, uploadThroughput: 1e6 });
await p.goto(`${base}/story/`, { waitUntil: "load" });
await sleep(4500);
for (const s of await p.evaluate(() => window.__s)) console.log(JSON.stringify(s));
await b.close();
