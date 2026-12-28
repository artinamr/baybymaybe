// audioctx.mjs <base> [ways]: what a sound context costs the page's thread, cold, warmed up, and made early and resumed at a click
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, only = "cold,devices,early,cold,devices,early,cold"] = process.argv;
for (const how of only.split(",")) {
  const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 60000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1000, height: 600 } });
  try {
    const p = await b.newPage();
    const said = [];
    p.on("console", (m) => said.push(m.type() + ": " + m.text().slice(0, 120)));
    await p.goto(`${base}/privacy/`, { waitUntil: "load" });
    await new Promise((x) => setTimeout(x, 800));
    const has = await p.evaluate(async (how) => {
      window.gaps = [];
      let last = performance.now();
      const f = (n) => { window.gaps.push(n - last); last = n; requestAnimationFrame(f); };
      requestAnimationFrame(f);
      window.t = {};
      const t0 = performance.now();
      if (how === "devices") await navigator.mediaDevices?.enumerateDevices?.();
      if (how === "early") window.ctx = new AudioContext();
      window.t.pre = +(performance.now() - t0).toFixed(0);
      document.addEventListener("click", () => {
        const a = performance.now();
        window.ctx ??= new AudioContext();
        window.t.made = +(performance.now() - a).toFixed(0);
        void window.ctx.resume();
        window.t.resumed = +(performance.now() - a).toFixed(0);
        window.t.at = a;
      }, { once: true });
      await new Promise((x) => setTimeout(x, 1500));
      window.gaps.length = 0;
      return !!navigator.mediaDevices;
    }, how);
    await p.mouse.click(500, 300);
    const r = await p.evaluate(async () => {
      const t0 = performance.now();
      while (window.ctx.state !== "running" && performance.now() - t0 < 4000) await new Promise((x) => setTimeout(x, 5));
      const on = +(performance.now() - window.t.at).toFixed(0);
      await new Promise((x) => setTimeout(x, 500));
      return { ...window.t, at: undefined, running: on, state: window.ctx.state, worst: +Math.max(...window.gaps).toFixed(0), rate: window.ctx.sampleRate };
    });
    console.log(how.padEnd(8), JSON.stringify(r), has ? "" : "(no mediaDevices)", said.join(" | "));
  } finally { await b.close(); }
}
