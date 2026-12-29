// behind.mjs <base> [cpu] [runs]: behind the door, left alone: which frames were late, by how much, how far the lamp stood off its way when the next one came, and what was being made in them
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, cpu = "4", runs = "2"] = process.argv;
for (let r = 0; r < +runs; r++) {
  const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 60000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
  try {
    const p = await b.newPage();
    await p.evaluateOnNewDocument(() => {
      let what = [];
      const mark = (n, t0) => what.push(`${n} ${(performance.now() - t0).toFixed(0)}`);
      const Real = window.AudioContext;
      window.AudioContext = class extends Real { constructor(...a) { const t0 = performance.now(); super(...a); mark("context", t0); } };
      const wrap = (proto, name, as) => { const f = proto[name]; proto[name] = function (...a) { const t0 = performance.now(); const o = f.apply(this, a); mark(as, t0); return o; }; };
      wrap(BaseAudioContext.prototype, "createDynamicsCompressor", "attach");
      const d = Object.getOwnPropertyDescriptor(ConvolverNode.prototype, "buffer");
      Object.defineProperty(ConvolverNode.prototype, "buffer", { ...d, set(v) { const t0 = performance.now(); d.set.call(this, v); mark("echo", t0); } });
      const add = DOMTokenList.prototype.add;
      DOMTokenList.prototype.add = function (...a) { if (String(a[0]).startsWith("lenis")) what.push("lenis"); return add.apply(this, a); };
      const rows = (window.__rows = []);
      let last = 0, lean = null;
      const f = (now) => {
        const s = window.__story?.state();
        const l = s?.lean ?? null;
        if (last && (now - last > 25 || what.length)) rows.push([now, now - last, what.join("+"), l !== null && lean !== null ? l - lean : null, l]);
        what = []; last = now; lean = l;
        requestAnimationFrame(f);
      };
      requestAnimationFrame(f);
    });
    if (+cpu > 1) await p.emulateCPUThrottling(+cpu);
    await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
    await p.waitForFunction(() => window.__story?.state().door?.full, { timeout: 60000 });
    const full = await p.evaluate(() => performance.now());
    await new Promise((x) => setTimeout(x, 9000));
    const o = await p.evaluate(() => ({ rows: window.__rows, s: Object.keys(window.__story.state()) }));
    if (!r) console.log("state:", o.s.join(" "));
    console.log(`run ${r + 1}: all the lamp's pictures at ${(full / 1000).toFixed(2)} s; after that:`);
    for (const [now, gap, what, move, l] of o.rows.filter((x) => x[0] > full - 200)) console.log(`  ${(now / 1000).toFixed(2)} s  ${gap.toFixed(0).padStart(4)} ms  ${what || "-"}  ${move === null ? "" : `lamp ${l?.toFixed?.(3)} moved ${move.toFixed(3)}`}`);
  } finally { await b.close(); }
}
