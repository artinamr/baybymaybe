// kinds.mjs <base> : at a rest, one small change of the controls after the other: which of them makes the browser learn a new kind of drawing (a pipeline compiled on a worker)?
import { open, sleep } from "./chrome.mjs";
const [, , base] = process.argv;
const { b, p } = await open({ w: 1440, h: 900, dpr: 1 });
p.on("pageerror", (e) => console.log("ERR", String(e)));
await p.goto(`${base}/story/`);
await p.waitForFunction("window.__story?.state().ready", { timeout: 60000 });
await sleep(6000);
await p.evaluate(() => [...document.querySelectorAll(".st-btn")].pop()?.click());
await sleep(11000);
await p.mouse.move(1440 * 0.62, 900 * 0.45);
await p.evaluate(() => window.__story.jump(2.06));
await sleep(2500);
const cdp = await p.createCDPSession();
const T = [];
cdp.on("Tracing.dataCollected", (e) => T.push(...e.value));
await cdp.send("Tracing.start", { transferMode: "ReportEvents", traceConfig: { includedCategories: ["toplevel", "devtools.timeline", "gpu", "blink.user_timing", "gpu.service", "disabled-by-default-gpu.service"] } });
const acts = {
  number: () => { document.querySelector(".st-now-n").textContent = "01"; },
  name: () => { document.querySelector(".st-now-t").textContent = "Your website"; },
  tick: () => { document.querySelectorAll(".st-ticks li")[1].setAttribute("data-past", ""); },
  number2: () => { document.querySelector(".st-now-n").textContent = "02"; },
  tick2: () => { document.querySelectorAll(".st-ticks li")[2].setAttribute("data-past", ""); },
  count: () => { document.querySelector(".st-count").setAttribute("data-show", ""); },
  countN: () => { document.querySelector(".st-count-n").textContent = "7"; },
  tip: () => { document.querySelector(".st-tip-n").textContent = "After the job"; document.querySelector(".st-tip-l").textContent = "Every tile there is a finished job."; const t = document.querySelector(".st-tip"); t.style.transform = "translate3d(500px,500px,0)"; t.setAttribute("data-on", ""); },
  tipoff: () => { document.querySelector(".st-tip").removeAttribute("data-on"); },
  countfull: () => { document.querySelector(".st-count").setAttribute("data-full", ""); },
  light: () => { document.documentElement.toggleAttribute("data-st-light", true); },
  dark: () => { document.documentElement.toggleAttribute("data-st-light", false); },
  kept: () => { document.querySelector(".st-count").setAttribute("data-mode", "kept"); },
  playing: () => { [...document.querySelectorAll(".st-hud button, .st-hud .st-chip")].pop()?.click(); },
};
for (const [k, f] of Object.entries(acts)) {
  await p.evaluate((k, f) => { performance.mark(`ACT ${k}`); (0, eval)(`(${f})()`); }, k, String(f));
  await sleep(1300);
}
const done = new Promise((r) => cdp.once("Tracing.tracingComplete", r));
await cdp.send("Tracing.end");
await done;
await b.close();
const marks = T.filter((e) => /^ACT /.test(e.name)).sort((a, b) => a.ts - b.ts);
marks.forEach((m, i) => {
  const [a, z] = [m.ts, marks[i + 1]?.ts ?? m.ts + 1.3e6];
  const inside = (n) => T.filter((e) => e.ph === "X" && n.test(e.name) && e.ts >= a && e.ts < z);
  const raf = T.filter((e) => e.name === "FireAnimationFrame" && e.ph === "X" && e.ts >= a - 20000 && e.ts < z).sort((x, y) => x.ts - y.ts);
  const gap = Math.max(...raf.slice(1).map((e, i) => (e.ts - raf[i].ts) / 1000));
  const dawn = inside(/DawnPlatformImpl::RunWorkerTask/);
  console.log(`${m.name.padEnd(16)} worst gap ${gap.toFixed(0).padStart(4)} ms   Dawn tasks ${dawn.length}, ${(dawn.reduce((s, e) => s + e.dur, 0) / 1000).toFixed(0)} ms; longest flush ${(Math.max(0, ...inside(/DoEndRasterCHROMIUM::Flush/).map((e) => e.dur)) / 1000).toFixed(0)} ms`);
});
