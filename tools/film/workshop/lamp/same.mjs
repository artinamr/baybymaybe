// node same.mjs <base> : with nobody's hand on the picture it is the picture, to the last bit, whether its lamp is there or not; and by day there is none
import { open, sleep } from "../harness/chrome.mjs";
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
p.on("pageerror", (e) => console.log("ERR", String(e)));
await p.goto(`${process.argv[2]}/story/?at=0&freeze=1&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
for (const P of (process.argv[3] || "3.75,8.48,14.88,15.38,18.45,20.27,21.17").split(",").map(Number)) {
  await p.evaluate((P) => window.__story.jump(P), P);
  for (let i = 0; i < 40; i++) { const s = await p.evaluate(() => window.__story.state()); if (s.kind === "film" && !s.fading && (P > 15 || (s.lamp && s.lamp.ready === s.lamp.at && s.lamp.at >= 0))) break; await sleep(100); }
  await sleep(700);
  const r = await p.evaluate(async () => {
    const raf = () => new Promise((r) => requestAnimationFrame(r));
    const pl = window.__story.player, [w, h] = pl.state().canvas;
    document.dispatchEvent(new PointerEvent("pointerleave"));
    for (let i = 0; i < 6; i++) await raf();
    const a = pl.read(0, 0, w, h), had = pl.state().lamp;
    pl.dim = true;
    for (let i = 0; i < 6; i++) await raf();
    const c = pl.read(0, 0, w, h), has = pl.state().lamp;
    pl.dim = false;
    let n = 0, most = 0;
    for (let i = 0; i < a.length; i++) { const d = Math.abs(a[i] - c[i]); if (d) n++; if (d > most) most = d; }
    return [`${n} values differ, most ${most}`, had && [had.at, had.ready, had.truth], has];
  });
  console.log(P, JSON.stringify(r));
}
await b.close();
