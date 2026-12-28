// weigh.mjs <harness base> <mbit> [query]: the first seconds as the shelf sees them (harness only)
import { open, sleep } from "./chrome.mjs";
const [, , base, m = "30", query = "at=2.9&hud=0"] = process.argv;
const { b, p } = await open({ w: 1920, h: 1080, dpr: 1 });
const cdp = await p.createCDPSession();
await cdp.send("Network.enable");
await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 40, downloadThroughput: (+m * 1e6) / 8, uploadThroughput: 5e6 / 8 });
const t0 = Date.now();
const names = {};
const got = [];
cdp.on("Network.requestWillBeSent", (e) => { names[e.requestId] = e.request.url.replace(/^.*\/story\//, "").slice(0, 40); got.push([Date.now() - t0, "ask", names[e.requestId], e.request.initialPriority]); });
cdp.on("Network.loadingFinished", (e) => got.push([Date.now() - t0, "in ", names[e.requestId], e.encodedDataLength]));
await p.evaluateOnNewDocument(() => {
  window.__w = [];
  const all = [];
  import("/m/components/story/film/shelf.js").then(({ Shelf }) => {
    const t = Shelf.prototype.tick;
    Shelf.prototype.tick = function (...a) {
      if (!all.includes(this)) all.push(this);
      return t.apply(this, a);
    };
  });
  let was = "";
  const f = () => {
    requestAnimationFrame(f);
    if (window.__w.length > 120) return;
    const s = all.map((sh) => `${sh.stream.name} fetched ${(sh.fetched / 1e3).toFixed(0)}k took ${sh.long.took.toFixed(3)} rate ${((sh.rate * 8) / 1e6).toFixed(1)} least ${((sh.least * 8) / 1e6).toFixed(1)}${sh.sure ? " sure" : ""}${sh.closed ? " closed" : ""}`).join(" | ");
    if (s === was) return;
    was = s;
    window.__w.push(`${performance.now().toFixed(0).padStart(6)} ${s}`);
  };
  requestAnimationFrame(f);
});
await p.goto(`${base}/story/?${query}`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 1, { timeout: 40000 }).catch(() => console.log("never ready"));
await sleep(1500);
console.log((await p.evaluate(() => window.__w)).slice(0, 34).join("\n"));
console.log(got.filter((g) => /film\/(h264|av1|sheet|door|rest|cam)/.test(g[2])).slice(0, 34).map((g) => g.join(" ")).join("\n"));
await b.close();
