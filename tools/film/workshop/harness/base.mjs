// what the machine gives an empty page right now: animation-frame gaps, alone and with a small canvas drawn each frame
import { open, sleep } from "./chrome.mjs";
const { b, p } = await open();
await p.goto("about:blank");
const f = (mode) => p.evaluate(async (mode) => {
  let gl, cv;
  if (mode) { cv = document.createElement("canvas"); cv.width = 1920; cv.height = 1080; cv.style.cssText = "position:fixed;inset:0;width:100%;height:100%"; document.body.append(cv); gl = cv.getContext("webgl2", { alpha: false }); }
  const g = []; let last = 0; const t0 = performance.now();
  await new Promise((ok) => { const h = (n) => { if (last) g.push(n - last); last = n; if (gl) { gl.clearColor(Math.random() * 0.1, 0, 0, 1); gl.clear(16384); } if (performance.now() - t0 < 6000) requestAnimationFrame(h); else ok(); }; requestAnimationFrame(h); });
  cv?.remove();
  g.sort((a, b) => a - b);
  const q = (x) => g[Math.floor(x * g.length)].toFixed(1);
  return `${g.length} frames, median ${q(0.5)} p95 ${q(0.95)} worst ${g[g.length - 1].toFixed(1)}, over 34 ms: ${g.filter((x) => x > 34).length}`;
}, mode);
console.log("empty page:", await f(0));
console.log("a canvas cleared:", await f(1));
await b.close();
