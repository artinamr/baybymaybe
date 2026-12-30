// node harness/label.mjs <base> "P:x,y P:x,y .." <tag> [w,h] : a part's label, as somebody who points at it sees it.
import { open, sleep } from "./chrome.mjs";
const [, , base, list, tag, size = "1440,810"] = process.argv;
const [w, h] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr: 1 });
const at = list.split(" ").map((s) => { const [P, m] = s.split(":"); return [Number(P), ...m.split(",").map(Number)]; });
await p.goto(`${base}/story/?at=${at[0][0]}`);
await p.waitForFunction("window.__story", { timeout: 60000 });
for (const [P, x, y] of at) {
  await p.mouse.move(4, h - 4);
  await p.evaluate((P) => window.__story.jump(P), P);
  await sleep(2600);
  await p.mouse.move(x * w - 60, y * h - 20); await p.mouse.move(x * w, y * h, { steps: 8 });
  await sleep(1500);
  const s = await p.evaluate(() => { const t = document.querySelector(".st-tip"); const r = t.getBoundingClientRect(); return { hover: window.__story.state().hover, text: t.textContent, on: getComputedStyle(t).opacity, box: [r.x, r.y, r.width, r.height].map(Math.round) }; });
  console.log(P, JSON.stringify(s));
  await p.screenshot({ path: `shots/${tag}-${P}.png` });
}
await b.close();
