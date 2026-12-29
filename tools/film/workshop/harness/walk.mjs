// walk.mjs <base> <w,h,dpr> <tag> [mobile]: a first visit as somebody would make it: the start screen, the click, the way in, the first rest and what is on the screen then, second by second
import { open, sleep } from "./chrome.mjs";
const [, , base, size = "1440,900,1", tag = "walk", mobile] = process.argv;
const [w, h, dpr] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr });
const shot = (n) => p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/${tag}-${n}.jpg`, type: "jpeg", quality: 88 });
try {
  if (mobile) await p.setViewport({ width: w, height: h, deviceScaleFactor: dpr, isMobile: true, hasTouch: true });
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story?.state().door?.full, { timeout: 60000 });
  await sleep(1500);
  await shot("0door");
  const at = await p.evaluate(() => { const e = [...document.querySelectorAll(".st-door .st-btn")].pop().getBoundingClientRect(); return [e.x + e.width / 2, e.y + e.height / 2]; });
  if (mobile) await p.touchscreen.tap(at[0], at[1]); else await p.mouse.click(at[0], at[1]);
  const t0 = Date.now();
  for (const [n, t] of [["1way", 1800], ["2title", 4600], ["3first", 7000], ["4rest", 10000], ["5idle", 15000]]) {
    await sleep(Math.max(0, t - (Date.now() - t0)));
    await shot(n);
    const s = await p.evaluate(() => { const s = window.__story.state(); return `P ${s.P.toFixed(2)} Ps ${s.Ps.toFixed(2)} t ${s.t.toFixed(2)} playing ${s.playing}`; });
    console.log(n, ((Date.now() - t0) / 1000).toFixed(1), s);
  }
} finally { await b.close(); }
