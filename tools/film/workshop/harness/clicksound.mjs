// clicksound.mjs <base> <runs> [sound|silent]: a real click on the way in with (or without) sound, a fresh browser each time:
// frames lost in the way in, when the sound's context was made, when it was asked to run, when it ran
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, runs, which = "sound", wait = "900"] = process.argv;
for (let r = 0; r < +runs; r++) {
  const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 60000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
  try {
    const p = await b.newPage();
    await p.evaluateOnNewDocument(() => {
      const log = (window.__log = []);
      const Real = window.AudioContext;
      window.AudioContext = class extends Real {
        constructor(...a) {
          const t0 = performance.now();
          super(...a);
          log.push(["made", t0, performance.now() - t0]);
          this.addEventListener("statechange", () => log.push([this.state, performance.now(), 0]));
        }
        resume() {
          log.push(["resume", performance.now(), 0]);
          return super.resume();
        }
        createConvolver() {
          log.push(["attach", performance.now(), 0]);
          return super.createConvolver();
        }
      };
      new PerformanceObserver((l) => { for (const e of l.getEntries()) log.push(["long", e.startTime, e.duration]); }).observe({ entryTypes: ["longtask"] });
      // Frames, from the start.
      const G = (window.__G = []);
      let last = 0;
      const f = (now) => { if (last) G.push([now, now - last]); last = now; requestAnimationFrame(f); };
      requestAnimationFrame(f);
    });
    if (process.env.CPU) await p.emulateCPUThrottling(+process.env.CPU);
    await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
    await p.waitForFunction(() => window.__story?.state().door?.full, { timeout: 40000 });
    await new Promise((x) => setTimeout(x, +wait));
    const at = await p.evaluate((which) => {
      const all = [...document.querySelectorAll(".st-btn")];
      const e = (which === "sound" ? all[0] : all.pop()).getBoundingClientRect();
      addEventListener("click", () => (window.__click = performance.now()), { capture: true, once: true });
      return [e.x + e.width / 2, e.y + e.height / 2, all.map((x) => x.textContent)];
    }, which);
    await p.mouse.click(at[0], at[1]);
    await new Promise((x) => setTimeout(x, 4600));
    const o = await p.evaluate(() => ({ t: window.__click, log: window.__log, G: window.__G, P: window.__story.state().P, sound: window.__story.state().sound }));
    const rel = (x) => Math.round(x - o.t);
    const bad = o.G.filter((g) => g[0] > o.t && g[1] > 25);
    const behind = o.G.filter((g) => g[0] <= o.t && g[0] > 900 && g[1] > 25);
    console.log(which, `lost ${bad.reduce((n, g) => n + Math.round(g[1] / 16.67) - 1, 0)} frames after:`, bad.slice(0, 10).map((g) => `${g[1].toFixed(0)}@${rel(g[0])}`).join(" ") || "-",
      "| before:", behind.map((g) => `${g[1].toFixed(0)}@${rel(g[0])}`).slice(-8).join(" ") || "-",
      "|", o.log.filter((l) => l[0] !== "long" || l[1] > o.t - +(process.env.BACK || 2500)).map((l) => `${l[0]}@${rel(l[1])}${l[2] ? `(${l[2].toFixed(0)})` : ""}`).join(" "), "| sound", o.sound, "P", o.P.toFixed(2));
  } finally { await b.close(); }
}
