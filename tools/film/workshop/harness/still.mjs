// still.mjs <base> <tag> [w,h,dpr] [cpu] [P,P,...]: the sharp stills. Do they come, when, what do they cost, and do they go before the picture moves?
import { open, sleep } from "./chrome.mjs";
const [, , base, tag = "still", size = "1440,810,2", cpu = "1", places = "1.44,6.94,15.38"] = process.argv;
const [w, h, dpr] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr });
const c = await p.createCDPSession();
await p.goto(`${base}/story/?at=${places.split(",")[0]}`, { waitUntil: "load" });
await p.waitForFunction(() => window.READY || window.FAILED, { timeout: 40000 });
if (+cpu > 1) await c.send("Emulation.setCPUThrottlingRate", { rate: +cpu });
console.log("failed:", await p.evaluate(() => !!window.FAILED), JSON.stringify(await p.evaluate(() => { const s = window.__story.state(); return { canvas: s.canvas, codec: s.codec, textures: Math.round(s.memory.textures / 1e6), still: s.still }; })));
// Every frame, what stands there.
await p.evaluate(() => {
  const s = window.__story;
  const rec = (window.REC = []);
  let last = performance.now();
  const step = (now) => {
    const q = s.state();
    rec.push([now, now - last, q.wanted, q.shown, q.still?.at ?? -2, q.still?.clear ?? 0, q.still?.here.length ?? 0, q.lean[0], q.lean[1], q.drift, q.P]);
    last = now;
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
});
const cut = async (name) => {
  const r = await p.evaluate(() => window.REC.splice(0));
  const g = r.slice(1).map((x) => x[1]).sort((a, z) => a - z);
  const q = (f) => (g.length ? g[Math.min(g.length - 1, Math.floor(f * g.length))].toFixed(1) : "-");
  console.log(`${name}: ${r.length} frames, gaps ${q(0.5)} / p95 ${q(0.95)} / worst ${q(1)}`);
  return r;
};
const list = places.split(",").map(Number);
for (const [i, P] of list.entries()) {
  if (i) await p.evaluate((P) => window.__story.jump(P), P);
  const t0 = await p.evaluate(() => performance.now());
  await p.waitForFunction(() => window.__story.state().still?.clear >= 1, { timeout: 12000 }).catch(() => {});
  await sleep(300);
  const r = await cut(`P ${P}`);
  const first = r.find((x) => x[5] > 0), full = r.find((x) => x[5] >= 1);
  console.log(`   still begins ${first ? (first[0] - t0).toFixed(0) : "never"} ms after the jump, whole at ${full ? (full[0] - t0).toFixed(0) : "never"}; frame wanted ${r.at(-1)[2].toFixed(3)} shown ${r.at(-1)[3]}`, JSON.stringify(await p.evaluate(() => { const s = window.__story.state(); return { still: s.still, textures: Math.round(s.memory.textures / 1e6), cost: s.cost }; })));
  await p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/${tag}-${P}.jpg`, type: "jpeg", quality: 90 });
  await sleep(1500);
  await cut("   standing");
  // One turn of the wheel: the still has to be gone before the picture has moved by two of its pixels.
  await p.mouse.move(w / 2, h / 2);
  await p.mouse.wheel({ deltaY: 240 });
  await sleep(900);
  const m = await cut("   off again");
  const x0 = m[0][2];
  const left = m.filter((x) => x[5] > 0);
  const go = m.find((x) => Math.abs(x[2] - x0) > 0.02);
  console.log(`   off: the film moves after ${go ? (go[0] - m[0][0]).toFixed(0) : "-"} ms; the still goes from ${left.length ? left.filter((x) => x[5] < 1)[0]?.[5].toFixed(2) : "-"} to nothing by ${left.length ? (left.at(-1)[0] - m[0][0]).toFixed(0) : "-"} ms, when the film was ${left.length ? Math.abs(left.at(-1)[2] - x0).toFixed(3) : "-"} pictures on`);
}
await b.close();
