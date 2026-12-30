// node harness/lampsheet.mjs <base> "P:x,y P:x,y .." <tag> : the page as a reader has it, at rests by night, without a hand on it and with one there.
import { open, sleep } from "./chrome.mjs";
const [, , base, list, tag] = process.argv;
const [w, h] = [1440, 810];
const { b, p } = await open({ w, h, dpr: 1 });
const at = list.split(" ").map((s) => { const [P, m] = s.split(":"); return [Number(P), ...m.split(",").map(Number)]; });
await p.goto(`${base}/story/?at=${at[0][0]}`);
await p.waitForFunction("window.__story", { timeout: 60000 });
for (const [P, x, y] of at) {
  await p.evaluate((P) => { document.dispatchEvent(new PointerEvent("pointerleave")); window.__story.jump(P); }, P);
  await sleep(3200);
  await p.screenshot({ path: `shots/${tag}-${P}-without.png` });
  await p.mouse.move(x * w - 80, y * h + 30); await p.mouse.move(x * w, y * h, { steps: 6 });
  await sleep(1900);
  // (A label would open under a resting hand: this is about the light.)
  await p.addStyleTag({ content: ".st-tip{visibility:hidden!important}" });
  await p.screenshot({ path: `shots/${tag}-${P}-with.png` });
}
await b.close();
