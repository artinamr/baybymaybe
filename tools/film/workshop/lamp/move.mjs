// node move.mjs <base> <picture> <seconds across> [w,h] : the lamp on its way across the picture, some moments of it
import { open, sleep } from "../harness/chrome.mjs";
const [w, h] = (process.argv[5] || "1440,810").split(",").map(Number);
const num = +(process.argv[3] || 1307), T = +(process.argv[4] || 1.2);
const { b, p } = await open({ w, h, dpr: 1 });
p.on("pageerror", (e) => console.log("ERR", String(e)));
await p.goto(`${process.argv[2]}/story/?at=0&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
await p.waitForFunction("window.READY || window.__story.state().ready", { timeout: 60000 }); await sleep(1500);
await p.evaluate((n) => { const s = window.__story; s.jump(s.reel.P(n / 60)); }, num);
await p.mouse.move(w * 0.1, h * 0.6);
for (let i = 0; i < 200; i++) {
  const s = await p.evaluate(() => window.__story.state());
  if (s.kind === "film" && !s.fading && s.lamp && s.lamp.at >= 0 && s.lamp.ready === s.lamp.at && s.lamp.truth === 1) break;
  await sleep(100);
}
console.log(JSON.stringify(await p.evaluate(() => window.__story.state().lamp)));
await p.evaluate((T) => {
  const t0 = performance.now(), w = innerWidth, h = innerHeight;
  window.shots = []; window.gaps = [];
  let was = t0;
  const go = (t) => {
    window.gaps.push(t - was); was = t;
    const k = ((t - t0) / 1000 / T) % 2, x = k < 1 ? k : 2 - k;
    window.dispatchEvent(new PointerEvent("pointermove", { clientX: (0.1 + 0.8 * x) * w, clientY: (0.6 - 0.25 * Math.sin(x * 3.14)) * h, pointerType: "mouse", bubbles: true }));
    if (t - t0 < 4000) requestAnimationFrame(go);
  };
  requestAnimationFrame(go);
}, T);
for (let i = 0; i < 6; i++) {
  await p.screenshot({ path: `C:/Nerodyn/story-film/player/lamp/cmp/move-${i}.jpg`, type: "jpeg", quality: 92 });
  await sleep(60);
}
await sleep(2500);
const g = await p.evaluate(() => window.gaps.slice(2).sort((a, b) => a - b));
console.log("frames", g.length, "gaps median", g[g.length >> 1].toFixed(1), "p95", g[Math.floor(g.length * 0.95)].toFixed(1), "worst", g[g.length - 1].toFixed(1));
await b.close();
