// Are the pictures the player keeps the ones it takes them for? Every texture it holds is read, and held against the two beside it:
// one that doesn't lie between them is another picture (or half of one).
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , base = "http://127.0.0.1:3151", codec = "h264", loads = "6", browser = "firefox", set = "full"] = process.argv;
const ff = browser === "firefox";
const b = await puppeteer.launch({ browser, executablePath: ff ? "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe" : "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ff ? [] : ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 112000);
const PL = ["2.06", "7.49", "15.38", "19.01", "26.68"];
let all = 0, odd = 0;
for (let k = 0; k < +loads; k++) {
  const P = PL[k % PL.length];
  const p = await b.newPage();
  p.on("pageerror", (e) => console.log("PAGE ERROR", e.message));
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=${set}&codec=${codec}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.fading && Math.abs(s.shown - s.wanted) < 0.1 && window.__story.frames() > 20; }, { timeout: 30000, polling: 60 }).catch(() => console.log("not there"));
  await new Promise((r) => setTimeout(r, 1200));
  const r = await p.evaluate(() => {
    const { player } = window.__story, gl = player.context;
    const held = player.proj.held;
    const sig = new Map();
    let buf = null;
    for (const [f, s] of [...held].sort((a, b) => a[0] - b[0])) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, s.fy);
      buf ??= new Uint8Array(s.w * s.h * 4);
      gl.readPixels(0, 0, s.w, s.h, gl.RGBA, gl.UNSIGNED_BYTE, buf);
      const out = new Float32Array(32 * 18);
      for (let j = 0; j < 18; j++) for (let i = 0; i < 32; i++) {
        let v = 0, n = 0;
        for (let y = Math.round((j * s.h) / 18); y < Math.round(((j + 1) * s.h) / 18); y += 4) for (let x = Math.round((i * s.w) / 32); x < Math.round(((i + 1) * s.w) / 32); x += 4, n++) v += buf[(y * s.w + x) * 4];
        out[j * 32 + i] = v / n;
      }
      sig.set(f, out);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    const far = (a, b) => { let m = 0, at = 0; for (let i = 0; i < a.length; i++) { const d = Math.abs(a[i] - b[i]); if (d > m) (m = d), (at = i); } return [m, at]; };
    const list = [];
    const fs = [...sig.keys()];
    for (const f of fs) {
      const a = sig.get(f - 1), c = sig.get(f + 1), me = sig.get(f);
      if (!a || !c) continue;
      const mid = me.map((_, i) => (a[i] + c[i]) / 2);
      const [m, at] = far(me, mid);
      const [step] = far(a, c);
      let near = null;
      for (const g of fs) if (g !== f) { const [d] = far(sig.get(g), me); if (!near || d < near[1]) near = [g, d]; }
      list.push({ f, m: +m.toFixed(2), step: +step.toFixed(2), at: [at % 32, Math.floor(at / 32)], near: near[0] - f, nd: +near[1].toFixed(2) });
    }
    const s = window.__story.state();
    return { n: held.size, list, shown: s.shown, codec: s.codec };
  });
  const steps = r.list.map((l) => l.step).sort((a, b) => a - b);
  const usual = r.list.map((l) => l.m).sort((a, b) => a - b);
  const out = r.list.filter((l) => l.m > 2 && l.m > l.step * 0.75);
  all += r.list.length;
  odd += out.length;
  console.log(`load ${k} P ${P} (${r.codec}): ${r.n} held, ${r.list.length} compared, off the middle: median ${usual[usual.length >> 1]}, most ${usual.at(-1)}; two steps: median ${steps[steps.length >> 1]}; ODD ${out.length}: ${out.slice(0, 8).map((l) => `${l.f} by ${l.m} (step ${l.step}), like ${l.near > 0 ? "+" : ""}${l.near} (${l.nd})`).join("; ")}`);
  await p.close();
}
console.log(`${all} pictures, ${odd} odd`);
clearTimeout(enough);
await b.close();
process.exit(0);
