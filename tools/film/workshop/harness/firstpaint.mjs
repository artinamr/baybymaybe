// firstpaint.mjs <base> <from P | start> <to P> [w,h]: a first visit, scrolled at about the film's top speed: which drawing of the page's own (not the film's) the graphics side has to learn on the way, where in the film, and how long that takes
import { open, sleep } from "./chrome.mjs";
import fs from "node:fs";
const [, , base, from = "start", to = "8", size = "1440,810"] = process.argv;
const [w, h] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr: 1 });
const file = `C:/Nerodyn/story-film/player/shots/firstpaint-${from}.json`;
let L;
try {
  // (CSSX=<rules>: tried over the built page.)
  if (process.env.CSSX) await p.evaluateOnNewDocument((css) => { const add = () => { const e = document.createElement("style"); e.textContent = css; document.documentElement.append(e); }; if (document.documentElement) add(); else new MutationObserver((_, o) => { if (document.documentElement) { o.disconnect(); add(); } }).observe(document, { childList: true }); }, process.env.CSSX);
  await p.goto(`${base}/story/${from === "start" ? "" : `?at=${from}`}`, { waitUntil: "domcontentloaded" });
  if (from === "start") await p.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit") && window.__story, { timeout: 60000 });
  else await p.waitForFunction((P) => window.__story && Math.abs(window.__story.state().Ps - P) < 0.1, { timeout: 60000 }, +from);
  await sleep(2500);
  await p.tracing.start({ path: file, categories: ["gpu", "blink.user_timing"] });
  await p.evaluate(() => {
    const log = (window.__log = []);
    performance.mark("ZERO");
    window.__zero = performance.now();
    let last = 0;
    const f = (now) => {
      const S = window.__story, s = S.state();
      log.push([now - window.__zero, last ? now - last : 0, S.way() !== null ? s.t : s.Ps, S.way() !== null]);
      last = now;
      requestAnimationFrame(f);
    };
    requestAnimationFrame(f);
    if (document.documentElement.dataset.st !== "film") [...document.querySelectorAll(".st-btn")].pop().click();
  });
  await p.waitForFunction(() => window.__story.way() === null && window.__story.state().t > 0, { timeout: 20000, polling: 100 });
  await p.mouse.move(w * 0.4, h * 0.92);
  const t = Date.now();
  while (Date.now() - t < 90000) {
    await p.mouse.wheel({ deltaY: 200 });
    await sleep(50);
    if ((await p.evaluate(() => window.__story.state().Ps)) >= +to) break;
  }
  await p.tracing.stop();
  L = await p.evaluate(() => window.__log);
} finally { await b.close(); }
const T = JSON.parse(fs.readFileSync(file, "utf8")).traceEvents;
const zero = T.find((e) => e.name === "ZERO").ts;
const at = (ms) => L.reduce((a, l) => (Math.abs(l[0] - ms) < Math.abs(a[0] - ms) ? l : a));
const say = (l) => (l[3] ? `way in ${l[2].toFixed(2)} s` : `P ${l[2].toFixed(2)}`).padEnd(18);
// (Learnt while the page's layers are painted, or while they are put together into a picture.)
const kinds = { "RasterDecoderImpl::DoEndRasterCHROMIUM::Flush": "painting", "SkiaOutputSurfaceImplOnGpu::FinishPaintRenderPass": "putting together", "SkiaOutputSurfaceImplOnGpu::FinishPaintCurrentFrame": "putting together" };
const r = T.filter((e) => e.ph === "X" && kinds[e.name] && e.dur > 12000 && e.ts > zero).sort((a, b) => a.ts - b.ts);
console.log(`from ${from} to ${to}: page drawings that held the graphics side up (over 12 ms):`, r.length);
for (const e of r) console.log(`  ${say(at((e.ts - zero) / 1000))} ${(e.dur / 1000).toFixed(0).padStart(4)} ms  ${kinds[e.name]}`);
const g = L.filter((l) => l[1] > 45);
console.log("frames held up over 45 ms:", g.length, "of", L.length);
for (const l of g) console.log(`  ${say(l)} ${l[1].toFixed(0).padStart(4)} ms`);
