// node harness/lamp2.mjs <base> "P:x,y .." <tag> : a large screen (1440x810 at two pixels a point: the sharp still, the studio's own plate), with a hand on it
import { open, sleep } from "./chrome.mjs";
const [, , base, list, tag] = process.argv;
const [w, h] = [1440, 810];
const { b, p } = await open({ w, h, dpr: 2 });
const at = list.split(" ").map((s) => { const [P, m] = s.split(":"); return [Number(P), ...m.split(",").map(Number)]; });
await p.goto(`${base}/story/?at=${at[0][0]}&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
for (const [P, x, y] of at) {
  await p.evaluate((P) => window.__story.jump(P), P);
  await p.mouse.move(x * w - 80, y * h + 30); await p.mouse.move(x * w, y * h, { steps: 6 });
  let s; await sleep(1500);
  for (let i = 0; i < 160; i++) { s = await p.evaluate(() => window.__story.state()); if ((P !== 2.06 || s.still?.clear >= 1) && s.lamp?.truth > 0.99) break; await sleep(100); }
  await sleep(900);
  console.log(P, "still", s.still?.clear, "cost", s.cost, "lamp", s.lamp?.truth, "canvas", s.canvas.join("x"));
  await p.screenshot({ path: `shots/${tag}-${P}.png` });
}
await b.close();
