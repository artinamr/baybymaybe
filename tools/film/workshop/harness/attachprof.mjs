// attachprof.mjs <base>: what setting the score up costs, step by step (each kind of call into the browser's sound, timed)
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base] = process.argv;
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 60000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--autoplay-policy=no-user-gesture-required"], defaultViewport: { width: 1440, height: 810 } });
try {
  const p = await b.newPage();
  await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story, { timeout: 60000 });
  await new Promise((x) => setTimeout(x, 2500));
  const r = await p.evaluate(async () => {
    const tot = {};
    const log = [];
    const wrap = (proto, name) => {
      const f = proto[name];
      proto[name] = function (...a) { const t = performance.now(); const o = f.apply(this, a); const d = performance.now() - t; (tot[name] ??= [0, 0])[0] += d; tot[name][1]++; if (d > 2) log.push(`${name} ${d.toFixed(1)}`); return o; };
    };
    const setter = (proto, name, as) => {
      const d = Object.getOwnPropertyDescriptor(proto, name);
      Object.defineProperty(proto, name, { ...d, set(v) { const t = performance.now(); d.set.call(this, v); const x = performance.now() - t; (tot[as] ??= [0, 0])[0] += x; tot[as][1]++; if (x > 2) log.push(`${as} ${x.toFixed(1)}`); } });
    };
    for (const n of ["createGain", "createBuffer", "createConvolver", "createOscillator", "createBiquadFilter", "createBufferSource", "createStereoPanner", "createDynamicsCompressor"]) wrap(BaseAudioContext.prototype, n);
    wrap(AudioNode.prototype, "connect");
    wrap(AudioScheduledSourceNode.prototype, "start");
    wrap(AudioBufferSourceNode.prototype, "start");
    setter(ConvolverNode.prototype, "buffer", "convolver.buffer");
    setter(AudioBufferSourceNode.prototype, "buffer", "source.buffer");
    setter(AudioParam.prototype, "value", "param.value");
    const out = [];
    for (let i = 0; i < 2; i++) {
      const ctx = new AudioContext();
      const s = new window.__story.Score();
      const t0 = performance.now();
      while (!s.prepare(5)) await new Promise((x) => setTimeout(x, 0));
      const t1 = performance.now();
      s.attach(ctx);
      const t2 = performance.now();
      out.push(`prepare ${(t1 - t0).toFixed(0)}, attach ${(t2 - t1).toFixed(1)}`);
      await ctx.close();
    }
    return [out, tot, log];
  });
  console.log(r[0].join(" | "));
  for (const [k, [ms, n]] of Object.entries(r[1]).sort((a, b) => b[1][0] - a[1][0])) console.log(k.padEnd(26), ms.toFixed(1).padStart(7), "ms", n);
  console.log(r[2].join(", "));
} finally { await b.close(); }
