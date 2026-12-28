// audioearly.mjs <base> [ways]: a sound context made without anybody having touched the page: what the console says, what it costs, and how it wakes at a click
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, only = "early,muted,early,muted,cold"] = process.argv;
for (const how of only.split(",")) {
  const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 60000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1000, height: 600 } });
  try {
    const p = await b.newPage();
    const said = [];
    p.on("console", (m) => said.push(m.type() + ": " + m.text().slice(0, 140)));
    await p.evaluateOnNewDocument((how) => {
      window.t = {};
      window.gaps = [];
      addEventListener("load", () => {
        setTimeout(async () => {
          const a = performance.now();
          if (how === "early") window.ctx = new AudioContext();
          if (how === "muted" || how === "load" || how === "offline") {
            if (how === "offline") { const o = new OfflineAudioContext(1, 128, 48000); await o.startRendering(); window.t.pre = +(performance.now() - a).toFixed(0); return; }
            // A tenth of a second of silence, muted: opens the way to the loudspeaker without holding the page.
            const n = 4800, d = new DataView(new ArrayBuffer(44 + n * 2));
            const s = (o, x) => [...x].forEach((c, i) => d.setUint8(o + i, c.charCodeAt(0)));
            s(0, "RIFF"); d.setUint32(4, 36 + n * 2, true); s(8, "WAVEfmt "); d.setUint32(16, 16, true); d.setUint16(20, 1, true); d.setUint16(22, 1, true); d.setUint32(24, 48000, true); d.setUint32(28, 96000, true); d.setUint16(32, 2, true); d.setUint16(34, 16, true); s(36, "data"); d.setUint32(40, n * 2, true);
            const el = new Audio(URL.createObjectURL(new Blob([d], { type: "audio/wav" })));
            el.muted = true;
            if (how === "load") { el.preload = "auto"; el.load(); await new Promise((r) => { el.oncanplaythrough = r; setTimeout(r, 900); }); window.t.pre = +(performance.now() - a).toFixed(0); window.t.ready = el.readyState; return; }
            try { await el.play(); window.t.played = true; } catch (e) { window.t.played = String(e).slice(0, 80); }
          }
          window.t.pre = +(performance.now() - a).toFixed(0);
          window.t.first = window.ctx?.state;
        }, 500);
      });
      document.addEventListener("click", () => {
        const a = performance.now();
        window.ctx ??= new AudioContext();
        window.t.made = +(performance.now() - a).toFixed(0);
        void window.ctx.resume();
        window.t.resumed = +(performance.now() - a).toFixed(0);
        window.t.at = a;
        const wait = () => (window.ctx.state === "running" ? (window.t.running = +(performance.now() - a).toFixed(0)) : setTimeout(wait, 4));
        wait();
      }, { once: true });
    }, how);
    await p.goto(`${base}/privacy/`, { waitUntil: "load" });
    await new Promise((x) => setTimeout(x, 2500));
    await p.mouse.click(500, 300);
    await new Promise((x) => setTimeout(x, 1200));
    const r = await p.evaluate(() => ({ ...window.t, at: undefined, state: window.ctx.state, rate: window.ctx.sampleRate }));
    console.log(how.padEnd(6), JSON.stringify(r), said.join(" | "));
  } finally { await b.close(); }
}
