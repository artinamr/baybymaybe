// stillsame.mjs <base> [P,P,...]: the same moment with and without its still, as the page draws it; and what bringing one to the card costs.
import { open, sleep } from "./chrome.mjs";
const [, , base, places = "1.44,9.14,17.75,27.73"] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 2 });
const list = places.split(",").map(Number);
await p.goto(`${base}/story/?at=${list[0]}&freeze=1`, { waitUntil: "load" });
await p.waitForFunction(() => window.READY || window.FAILED, { timeout: 40000 });
for (const [i, P] of list.entries()) {
  if (i) await p.evaluate((P) => window.__story.jump(P), P), await sleep(250);
  await p.waitForFunction((P) => Math.abs(window.__story.state().t - window.__story.reel.t(P)) < 0.06 && window.__story.state().still?.clear >= 1, { timeout: 12000 }, P).catch(() => console.log("no still at", P));
  await sleep(700);
  await p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/same-${i}-still.png` });
  await p.evaluate(() => { const s = window.__story.player.stills; s.get0 = s.get; s.get = () => null; });
  await sleep(400);
  await p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/same-${i}-film.png` });
  await p.evaluate(() => { const s = window.__story.player.stills; s.get = s.get0; });
}
// Thrown away and fetched again, a few times, the film standing: which frames are late?
await p.goto(`${base}/story/?at=6.94`, { waitUntil: "load" });
await p.waitForFunction(() => window.READY && window.__story.state().still?.here.length === 3, { timeout: 40000 });
await sleep(1500);
const r = await p.evaluate(async () => {
  const out = [];
  const pl = window.__story.player;
  for (let k = 0; k < 6; k++) {
    const gaps = [], js = [];
    const s = pl.stills;
    const tick = s.tick.bind(s);
    s.tick = (...a) => { const t = performance.now(); tick(...a); js.push(performance.now() - t); };
    for (const [i, o] of [...s.have]) s.drop(i, o);
    let last = performance.now();
    const t0 = last;
    while (s.here.length < 3 && performance.now() - t0 < 6000) {
      const now = await new Promise((q) => requestAnimationFrame(q));
      gaps.push(now - last);
      last = now;
    }
    for (let i = 0; i < 6; i++) { const now = await new Promise((q) => requestAnimationFrame(q)); gaps.push(now - last); last = now; }
    s.tick = tick;
    gaps.shift();
    out.push({ ms: Math.round(performance.now() - t0), frames: gaps.length, late: gaps.filter((g) => g > 25).map((g) => +g.toFixed(0)), worstJs: +Math.max(...js).toFixed(1) });
    await new Promise((q) => setTimeout(q, 400));
  }
  return out;
});
for (const x of r) console.log(JSON.stringify(x));
await b.close();
