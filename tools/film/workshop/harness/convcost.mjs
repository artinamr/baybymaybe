// convcost.mjs: what a room's echo costs, whole and in pieces: to set (on the page's thread) and to run (offline, 20 s of sound)
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 110000, args: ["--no-sandbox", "--autoplay-policy=no-user-gesture-required"] });
try {
  const p = await b.newPage();
  await p.goto("http://127.0.0.1:3140/favicon.ico").catch(() => {});
  const r = await p.evaluate(async () => {
    const R = 48000;
    const out = [];
    const ir = (sec, ch) => Array.from({ length: ch }, () => Float32Array.from({ length: Math.round(sec * R) }, (_, i) => (Math.random() * 2 - 1) * Math.exp((-i / R) * 1.5)));
    const set = (ctx, chans, normal = true) => {
      const buf = ctx.createBuffer(chans.length, chans[0].length, R);
      chans.forEach((d, i) => buf.getChannelData(i).set(d));
      const c = ctx.createConvolver();
      c.normalize = normal;
      const t = performance.now();
      c.buffer = buf;
      return [c, performance.now() - t];
    };
    const med = (a) => a.sort((x, y) => x - y)[a.length >> 1];
    const live = new AudioContext({ sampleRate: R });
    for (const [name, sec, ch, parts, normal] of [["4.6 s stereo", 4.6, 2, 1, true], ["4.6 s stereo, not normalised", 4.6, 2, 1, false], ["4.6 s mono", 4.6, 1, 1, true], ["3.1 s stereo", 3.1, 2, 1, false], ["1.55 s stereo", 1.55, 2, 2, false], ["0.78 s stereo", 0.775, 2, 4, false], ["0.39 s stereo", 0.3875, 2, 8, false]]) {
      const ms = [];
      for (let i = 0; i < 7; i++) { const [c, t] = set(live, ir(sec, ch), normal); ms.push(t); c.disconnect(); await new Promise((x) => setTimeout(x, 30)); }
      // What it takes to run `parts` of them for 20 s.
      const off = new OfflineAudioContext(2, 20 * R, R);
      const src = off.createBufferSource();
      const n = off.createBuffer(2, R, R);
      for (let c = 0; c < 2; c++) { const d = n.getChannelData(c); for (let i = 0; i < d.length; i++) d[i] = Math.random() - 0.5; }
      src.buffer = n; src.loop = true; src.start();
      for (let k = 0; k < parts; k++) { const d = off.createDelay(5); d.delayTime.value = k * sec; src.connect(d).connect(set(off, ir(sec, ch), normal)[0]).connect(off.destination); }
      const t = performance.now();
      await off.startRendering();
      out.push(`${name.padEnd(30)} set: ${med(ms).toFixed(1)} ms (${Math.min(...ms).toFixed(1)} to ${Math.max(...ms).toFixed(1)})   ${parts} of them running: ${((performance.now() - t) / 200).toFixed(2)}% of one core`);
    }
    await live.close();
    return out;
  });
  console.log(r.join("\n"));
} finally { await b.close(); }
