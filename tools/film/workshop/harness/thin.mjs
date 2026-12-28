// thin.mjs <base> <mbit first> <mbit then> <seconds> [from P]: a line that dies midway; what the player makes of it, twice a second
import { open, sleep } from "./chrome.mjs";
const [, , base, m0 = "30", m1 = "4", secs = "30", from = "2.9"] = process.argv;
const { b, p } = await open({ w: 1920, h: 1080, dpr: 1 });
const cdp = await p.createCDPSession();
await cdp.send("Network.enable");
await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
const at = (m) => cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 40, downloadThroughput: (m * 1e6) / 8, uploadThroughput: 5e6 / 8 });
await at(+m0);
await p.goto(`${base}/story/?at=${from}&hud=0`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 1, { timeout: 60000 });
await sleep(1500);
await p.mouse.move(960, 540);
await at(+m1);
const t0 = Date.now();
let last = 0;
while (Date.now() - t0 < +secs * 1000) {
  await p.mouse.wheel({ deltaY: 160 });
  await sleep(60);
  if (Date.now() - last > 450) {
    last = Date.now();
    const s = await p.evaluate(() => {
      const st = window.__story.state();
      const pl = window.__story.player;
      const sh = pl.shelf;
      return { P: +st.P.toFixed(2), Ps: +st.Ps.toFixed(2), kind: st.kind, wait: +st.wait.toFixed(2), codec: st.codec, dry: +pl.dry.toFixed(2), short: +pl.short.toFixed(2), rate: +((pl.line.rate * 8) / 1e6).toFixed(1), least: +((pl.line.least * 8) / 1e6).toFixed(1), t: +st.t.toFixed(1), nextgot: pl.next ? pl.next.shelf.chunks.filter((c) => c.state === "coming").map((c) => c.i + ":" + (c.got / c.bytes).toFixed(2)).join(" ") : "", need: +((1.25 * pl.pull(pl.stream.stream) * 8) / 1e6).toFixed(1), stock: +Math.min(99, pl.stock).toFixed(1), coming: sh.chunks.filter((c) => c.state === "coming").map((c) => `${c.i}:${(c.got / c.bytes).toFixed(2)}`).join(" "), next: pl.next?.choice.stream.name ?? "" };
    });
    console.log(((Date.now() - t0) / 1000).toFixed(1).padStart(5), JSON.stringify(s));
    
  }
}
await b.close();
