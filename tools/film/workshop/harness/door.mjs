// door.mjs <base> [outdir tag] [cpu] [W,H]: the start screen by itself, on the harness (?door) or the page.
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, tag = "door", cpu = "1", size = "1440,810"] = process.argv;
const [W, H] = size.split(",").map(Number);
const q = process.env.QUERY ? `&${process.env.QUERY}` : "";
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 120000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: W, height: H } });
const p = await b.newPage();
const errs = [];
p.on("pageerror", (e) => errs.push(String(e)));
p.on("console", (m) => ["error", "warn"].includes(m.type()) && errs.push(m.text()));
await p.goto(`${base}/story/?door${q}`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 1 || window.FAILED, { timeout: 60000 });
const at = await p.evaluate(async () => {
  const t = {};
  const t0 = performance.now();
  t.first = Math.round(t0);
  let lvl = 0;
  while (performance.now() - t0 < 20000) {
    await new Promise((r) => requestAnimationFrame(r));
    const s = window.__story.state();
    if (s.door && s.door.level > lvl) { lvl = s.door.level; t["level" + lvl] = Math.round(performance.now()); }
    if (s.door?.full) { t.full = Math.round(performance.now()); break; }
  }
  return t;
});
console.log("ms since the page began:", JSON.stringify(at));
if (+cpu > 1) await (await p.createCDPSession()).send("Emulation.setCPUThrottlingRate", { rate: +cpu });
const shot = async (n) => fs.writeFileSync(`C:/Nerodyn/story-film/player/shots/${tag}-${n}.jpg`, await p.screenshot({ type: "jpeg", quality: 90 }));
await p.evaluate(() => {
  window.LOG = [];
  let last = 0;
  const loop = (now) => { const s = window.__story.state(); window.LOG.push([now - last, s.door?.angle ?? null, s.kind, s.t, s.P, s.Ps, s.wait]); last = now; window.RAF = requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
});
const gaps = async (name) => {
  const r = await p.evaluate(() => { const l = window.LOG.slice(2); window.LOG = []; const g = l.map((x) => x[0]).sort((a, b) => a - b); const a = l.map((x) => x[1]).filter((x) => x !== null); return { n: g.length, med: g[g.length >> 1], p95: g[Math.floor(g.length * 0.95)], max: g[g.length - 1], lo: Math.min(...a), hi: Math.max(...a) }; });
  console.log(`${name}: ${r.n} frames, gaps median ${r.med.toFixed(1)} p95 ${r.p95.toFixed(1)} worst ${r.max.toFixed(1)} ms; angle ${r.lo.toFixed(1)} to ${r.hi.toFixed(1)}`);
};
await new Promise((r) => setTimeout(r, 4000));
await gaps("alone");
await shot("rest");
for (let k = 0; k < 6; k++) {
  const x0 = k % 2 ? W * 0.9 : W * 0.1, x1 = k % 2 ? W * 0.1 : W * 0.9;
  for (let i = 0; i <= 20; i++) { await p.mouse.move(x0 + ((x1 - x0) * i) / 20, H * 0.6); await new Promise((r) => setTimeout(r, 14)); }
  await new Promise((r) => setTimeout(r, 1200));
}
await gaps("swept to and fro");
await p.mouse.move(W * 0.75, H * 0.6);
await new Promise((r) => setTimeout(r, 200));
for (let i = 0; i <= 14; i++) { await p.mouse.move(W * (0.75 - 0.72 * (i / 14)), H * 0.6); await new Promise((r) => setTimeout(r, 14)); }
for (let i = 0; i < 80; i++) { await new Promise((r) => setTimeout(r, 16)); const v = await p.evaluate(() => window.__story.state().door?.speed ?? 0); if (v > -1) break; }
await shot("left");
await gaps("far left");
const log = await p.evaluate(async () => {
  window.LOG = [];
  const t0 = performance.now();
  if (document.documentElement.dataset.st === "door" && document.querySelector(".st-btn")) { [...document.querySelectorAll(".st-btn")].pop().click(); }
  else { window.film.started = true; document.documentElement.dataset.st = "film"; window.events.emit("start"); }
  await new Promise((r) => setTimeout(r, 2000));
  return 0;
});
await shot("half");
await new Promise((r) => setTimeout(r, 5200));
const L = await p.evaluate(() => window.LOG.slice(1));
fs.writeFileSync(`C:/Nerodyn/story-film/player/shots/${tag}-log.json`, JSON.stringify(L));
const g = L.map((x) => x[0]).sort((a, b) => a - b);
console.log(`start: ${g.length} frames, gaps median ${g[g.length >> 1].toFixed(1)} p95 ${g[Math.floor(g.length * 0.95)].toFixed(1)} worst ${g[g.length - 1].toFixed(1)} ms`);
let T = 0; const say = [];
for (let i = 0; i < L.length; i++) { T += L[i][0]; if (i % 18 === 0) say.push(`${(T / 1000).toFixed(2)}s ${L[i][2]} a=${L[i][1]?.toFixed(1) ?? "-"} t=${L[i][3].toFixed(2)} P=${L[i][4].toFixed(3)} Ps=${L[i][5].toFixed(3)} w=${L[i][6].toFixed(2)}`); }
console.log(say.join("\n"));
await shot("film");
console.log(errs.length ? "ERRORS " + [...new Set(errs)].join(" | ") : "no errors");
await b.close();
