// node at.mjs <base> <P> <tag> x,y [x,y ...] : the real page at a rest with the lamp held there (window pixels)
import { open, sleep } from "../harness/chrome.mjs";
const [, , base, P, tag, ...at] = process.argv;
const [w, h] = (process.env.SIZE || "1440,810").split(",").map(Number);
const { b, p } = await open({ w, h, dpr: 1 });
p.on("pageerror", (e) => console.log("ERR", String(e)));
await p.goto(`${base}/story/?at=${P}&freeze=1`);
await p.waitForFunction("window.__story?.frames() > 1", { timeout: 60000 });
for (const [k, s] of at.entries()) {
  const [x, y] = s.split(",").map(Number);
  await p.mouse.move(x, y);
  for (let i = 0; i < 100; i++) { const q = await p.evaluate(() => window.__story.state()); if (q.kind === "film" && !q.fading && (process.env.SIMPLE || (q.lamp?.at >= 0 && q.lamp.ready === q.lamp.at && q.lamp.truth === 1))) break; await sleep(80); }
  if (process.env.SIMPLE) await p.evaluate(() => { window.__story.player.dim = true; });
  await sleep(700);
  await p.screenshot({ path: `C:/Nerodyn/story-film/player/lamp/cmp/${tag}-${k}.png` });
}
console.log(JSON.stringify(await p.evaluate(() => { const s = window.__story.state(); return [s.t, s.lamp, [...document.querySelectorAll(".st-card[data-on] .st-l, .st-card[data-on] .st-t, .st-card[data-on] .st-fact-t")].map((e) => { const r = e.getBoundingClientRect(); return [e.className, r.x, r.y, r.right, r.bottom, e.textContent.slice(0, 40)]; })]; })));
await b.close();
