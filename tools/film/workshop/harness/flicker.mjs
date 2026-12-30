// node harness/flicker.mjs <base> "t0-t1 t0-t1 .." <x,y> : the camera moves, the lamp in the hand stands still. What the light adds (the page with the lamp
// less the page without, everything else off) from one film picture to the next: how much a pixel's jumps, where the film itself has no edge that moves there.
import { open, sleep } from "./chrome.mjs";
const [, , base, list, at = "0.6,0.45", save = ""] = process.argv;
const [w, h] = [1440, 810];
const { b, p } = await open({ w, h, dpr: 1 });
await p.goto(`${base}/?at=2&freeze=1&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
const [mx, my] = at.split(",").map(Number);
await p.mouse.move(mx * w - 20, my * h); await p.mouse.move(mx * w, my * h, { steps: 3 });
await p.evaluate(() => {
  const { reel, player } = window.__story;
  const own = { lamp: reel.lamp.bind(reel) };
  reel.dust = () => 0; reel.give = () => 0; reel.creep = () => 0;
  window.lampOn = (on) => { reel.lamp = on ? own.lamp : () => 0; };
  const raf = () => new Promise((r) => requestAnimationFrame(r));
  window.settle = async () => {
    for (let i = 0; i < 400; i++) { await raf(); const s = window.__story.state(); if (s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 0.02 && i > 2) return true; }
    return false;
  };
  window.grab = async (on) => { window.lampOn(on); for (let i = 0; i < 3; i++) await raf(); return player.read(0, 0, 1440, 810); };
});
for (const leg of list.split(" ")) {
  const [t0, t1] = leg.split("-").map(Number);
  const r = await p.evaluate(async (t0, t1) => {
    const S = window.__story, { reel } = S, N = 1440 * 810, step = 1 / reel.doc.fps;
    const lum = (a) => { const l = new Float32Array(N); for (let i = 0; i < N; i++) l[i] = a[i * 4] * 0.3 + a[i * 4 + 1] * 0.59 + a[i * 4 + 2] * 0.11; return l; };
    let was = null, out = [], far = 0, worst = [0], total = new Float32Array(N);
    for (let t = t0; t <= t1 + 1e-6; t += step) {
      S.jump(reel.P(t));
      if (!(await window.settle())) far++;
      const off = lum(await window.grab(false)), on = lum(await window.grab(true));
      const d = new Float32Array(N);
      for (let i = 0; i < N; i++) d[i] = on[i] - off[i];
      if (was) {
        // The film's own edges: where it changes itself by more than 5 from this picture to the next, there or beside it.
        const own = new Uint8Array(N);
        for (let i = 0; i < N; i++) if (Math.abs(off[i] - was.off[i]) > 5) { const x = i % 1440, y = (i / 1440) | 0; for (let a = -2; a <= 2; a++) for (let c = -2; c <= 2; c++) { const X = x + c, Y = y + a; if (X >= 0 && X < 1440 && Y >= 0 && Y < 810) own[Y * 1440 + X] = 1; } }
        const js = []; let over = 0, n = 0;
        for (let i = 0; i < N; i++) if (!own[i]) { const j = Math.abs(d[i] - was.d[i]); n++; if (j > 6) { over++; total[i]++; } if (j > worst[0]) worst = [j, i % 1440, (i / 1440) | 0, t, was.off[i], was.off[i] + was.d[i], off[i], off[i] + d[i]]; if (!(i & 15)) js.push(j); }
        js.sort((a, b) => a - b);
        out.push([js[Math.floor(js.length * 0.999)], over / n, 1 - n / N]);
      }
      was = { d, off };
    }
    const m = (k) => out.reduce((s, o) => s + o[k], 0) / out.length;
    return { n: out.length, late: far, p999: m(0), over: m(1), edges: m(2), worst: worst.map((v) => +v.toFixed(1)) };
  }, t0, t1);
  console.log(`${leg} s: ${r.n} steps; of the pixels off the film's own moving edges (${((1 - r.edges) * 100).toFixed(0)}%) ${(r.over * 100).toFixed(3)}% jump by more than 6 of 255, 99.9% by at most ${r.p999.toFixed(1)}; the worst ${r.worst[0]} at ${r.worst.slice(1, 3)} (${r.worst[3]} s: film ${r.worst[4]} lit ${r.worst[5]}, then film ${r.worst[6]} lit ${r.worst[7]})${r.late ? "  LATE " + r.late : ""}`);
}
await b.close();
