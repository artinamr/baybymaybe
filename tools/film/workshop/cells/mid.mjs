// mid.mjs <base> <tag> <t,t,...> [w,h,dpr] [query]: the page's own picture at moments half way between two film pictures (seconds are taken to the nearest such moment), and what it says of itself.
import { open } from "../harness/chrome.mjs";
import fs from "node:fs";
const [, , base, tag, ts, size = "1920,1080,1", query = ""] = process.argv;
const [w, h, d] = size.split(",").map(Number);
const { b: browser, p: page } = await open({ w, h, dpr: d });
const errs = [];
page.on("pageerror", (e) => errs.push(String(e)));
page.on("console", (m) => m.type() === "error" && errs.push(m.text()));
await page.goto(`${base}/story/?at=3&freeze=1&hud=0${query}`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.state().kind === "film", { timeout: 60000 });
for (const t of ts.split(",").map(Number)) {
  const s = await page.evaluate(async (t) => {
    const { reel, jump, state } = window.__story;
    const x = Math.floor(reel.frame(t)) + 0.5;
    const P = reel.P(reel.time(x));
    jump(P);
    for (let i = 0; i < 200; i++) {
      await new Promise((r) => setTimeout(r, 50));
      const s = state();
      if (s.kind === "film" && Math.abs(s.wanted - x) < 0.2 && Math.abs(s.shown - s.wanted) < 0.01 && !s.fading) break;
    }
    await new Promise((r) => setTimeout(r, 400));
    const s = state();
    return { t: s.t, P, wanted: s.wanted, shown: s.shown, moved: s.moved, moves: s.moves, codec: s.codec, hard: s.hard, canvas: s.canvas, kind: s.kind };
  }, t);
  console.log(JSON.stringify(s));
  const png = await page.screenshot({ type: "png" });
  fs.writeFileSync(new URL(`./mid-${tag}-${t}.png`, import.meta.url), png);
}
console.log(errs.length ? errs.slice(0, 5) : "no errors");
await browser.close();
