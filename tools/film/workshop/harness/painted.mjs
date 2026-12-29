// painted.mjs <base> <from P> <to P>: a first visit from the start; between those places of the film, what holds the graphics side up, and what was being drawn there (layers, their sizes, what they hold)
import { open, sleep } from "./chrome.mjs";
import fs from "node:fs";
const [, , base, a, z] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
const file = "C:/Nerodyn/story-film/player/shots/painted.json";
let layers = [];
try {
  const cdp = await p.createCDPSession();
  await cdp.send("DOM.enable");
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") && window.__story, { timeout: 60000 });
  await sleep(2500);
  await p.evaluate(() => {
    [...document.querySelectorAll(".st-btn")].pop().click();
    const f = () => { requestAnimationFrame(f); const s = window.__story.state(); if (window.__story.way() === null) performance.mark(`P${s.Ps.toFixed(3)}`); };
    requestAnimationFrame(f);
  });
  await p.waitForFunction(() => window.__story.way() === null && window.__story.state().t > 0, { timeout: 20000, polling: 100 });
  await p.mouse.move(560, 740);
  const wheelTo = async (P) => { const t = Date.now(); while (Date.now() - t < 60000) { await p.mouse.wheel({ deltaY: 200 }); await sleep(50); if ((await p.evaluate(() => window.__story.state().Ps)) >= P) break; } };
  await wheelTo(+a);
  await p.tracing.start({ path: file, categories: ["gpu", "cc", "blink.user_timing", "devtools.timeline", "disabled-by-default-devtools.timeline"] });
  await wheelTo(+z);
  await p.tracing.stop();
} finally { await b.close(); }
const T = JSON.parse(fs.readFileSync(file, "utf8")).traceEvents.sort((x, y) => x.ts - y.ts);
const marks = T.filter((e) => /^P[\d.]+$/.test(e.name));
const where = (ts) => marks.reduce((m, e) => (Math.abs(e.ts - ts) < Math.abs(m.ts - ts) ? e : m)).name;
const t0 = marks[0].ts;
const ms = (ts) => ((ts - t0) / 1000).toFixed(0).padStart(6);
const held = T.filter((e) => e.name === "RasterDecoderImpl::DoEndRasterCHROMIUM::Flush" && e.dur > 12000);
console.log("held up:", held.length);
for (const h of held) {
  console.log(`\n${ms(h.ts)} ${where(h.ts)} GRAPHICS HELD UP ${(h.dur / 1000).toFixed(0)} ms. Before it, on the page:`);
  for (const e of T) {
    if (e.ts > h.ts || e.ts < h.ts - 120000) continue;
    if (e.name === "Paint" && e.args?.data) console.log(`   ${ms(e.ts)} paint ${e.args.data.nodeName ?? ""} ${JSON.stringify(e.args.data.clip)}`);
    if (e.name === "RasterTask" || e.name === "ImageDecodeTask") console.log(`   ${ms(e.ts)} ${e.name} ${(e.dur / 1000).toFixed(1)} ms ${JSON.stringify(e.args?.tileData ?? {})}`);
    if (e.name === "UpdateLayer" || e.name === "Layerize") console.log(`   ${ms(e.ts)} ${e.name} ${JSON.stringify(e.args ?? {}).slice(0, 150)}`);
  }
}
