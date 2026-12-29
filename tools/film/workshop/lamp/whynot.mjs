// node whynot.mjs <base> <P> [times] : is the true light there at a rest, and if not, what stands in its way
import { open, sleep } from "../harness/chrome.mjs";
const [, , base, P, times = "3"] = process.argv;
for (let k = 0; k < +times; k++) {
  const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
  await p.goto(`${base}/story/?at=${P}`);
  await p.waitForFunction("window.__story?.frames() > 1", { timeout: 60000 });
  await p.mouse.move(700, 600);
  const seen = [];
  for (let i = 0; i < 16; i++) { await sleep(400); const q = await p.evaluate(() => { const s = window.__story.state(), l = window.__story.player; return [s.cost?.toFixed?.(1) ?? s.cost, s.lamp ? s.lamp.truth.toFixed(2) : "-", l.dim, l.mode, l.scale, s.kind]; }); seen.push(q); }
  console.log(P, "cost, light:", seen.map((q) => `${q[0]}/${q[1]}`).join("  "), "| dim, mode, scale, kind", seen.at(-1).slice(2).join(" "));
  await b.close();
}
