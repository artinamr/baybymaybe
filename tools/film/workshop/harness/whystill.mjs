// whystill.mjs <base> <P,P,...> [freeze]: what the player says about its stills, moment by moment.
import { open, sleep } from "./chrome.mjs";
const [, , base, places = "1.44,17.75", freeze = "1"] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 2 });
p.on("console", (m) => /error|warn/i.test(m.type()) && console.log("console:", m.text().slice(0, 200)));
p.on("requestfailed", (r) => console.log("failed:", r.url().slice(-60), r.failure()?.errorText));
p.on("response", (r) => r.status() >= 400 && console.log(r.status(), r.url().slice(-60)));
const list = places.split(",").map(Number);
await p.goto(`${base}/story/?at=${list[0]}${freeze === "1" ? "&freeze=1" : ""}`, { waitUntil: "load" });
await p.waitForFunction(() => window.READY || window.FAILED || window.__story?.state().ready, { timeout: 40000 });
for (const [i, P] of list.entries()) {
  if (i) await p.evaluate((P) => window.__story.jump(P), P);
  for (let k = 0; k < 8; k++) {
    await sleep(k < 4 ? 400 : 1200);
    const r = await p.evaluate(() => {
      const S = window.__story, pl = S.player, s = S.state();
      const x = pl.reel.frame(s.t);
      return { P: +s.P.toFixed(3), t: +s.t.toFixed(3), wanted: +s.wanted.toFixed(2), shown: s.shown, kind: s.kind, at: pl.at, pin: pl.pin, was: !!pl.was, clear: pl.clear, looks: pl.looks.map((l) => [l.clear, !!l.fine]), here: s.still?.here, never: pl.stills ? [...pl.stills.never] : null, ahead: +(pl.shelf?.ahead(x, pl.dir) ?? -1).toFixed(1), dir: pl.dir, v: +(pl.v ?? 0).toFixed(1), rate: Math.round(s.rate / 1e6), going: s.going, near: pl.stills?.doc.items.map((q) => q[0]).find((f) => Math.abs(f - x) < 6) };
    });
    console.log(P, JSON.stringify(r));
    if (r.clear >= 1) break;
  }
}
await b.close();
