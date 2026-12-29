// node words.mjs <base> [from P] [to P] : at every rest of the night that has words on it, their contrast with the lamp away, and held right on them (the simple one, the true one)
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const ts = require("typescript");
const [, , base, from = "0", to = "15.4"] = process.argv;
const [W, H] = (process.env.SIZE || "1440,810").split(",").map(Number);
const src = fs.readFileSync("C:/Nerodyn/wt/story/components/story/timeline.ts", "utf8");
const js = ts.transpileModule(src, { compilerOptions: { target: "ES2022", module: "ESNext" } }).outputText.replace(/^import .*$/gm, "");
const { CARDS, RESTS } = await import("data:text/javascript;base64," + Buffer.from(js).toString("base64"));
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: W, height: H } });
const p = await b.newPage();
p.on("pageerror", (e) => console.log("ERR", String(e)));
const rests = RESTS.filter((r) => r >= +from && r <= +to && CARDS.some((c) => r > c.in + 0.02 && r < c.out - 0.02));
await p.goto(`${base}/story/?at=${rests[0]}&freeze=1`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 1, { timeout: 60000 });
await p.evaluate(() => {
  const s = document.createElement("style");
  s.textContent = ".st *,.st *::before,.st *::after{transition:none!important;animation:none!important}.words-off .st-card *{color:transparent!important}";
  document.head.append(s);
});
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
console.log("rest   card                 title / line, to 1:   no lamp         simple          true");
let least = [Infinity, Infinity];
for (const P of rests) {
  await p.evaluate((P) => window.__story.jump(P), P);
  let s;
  for (let i = 0; i < 100; i++) {
    s = await p.evaluate(() => window.__story.state());
    if (s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 1 && s.lamp?.at >= 0 && s.lamp.ready === s.lamp.at) break;
    await sleep(80);
  }
  const words = () => p.evaluate(() => {
    document.querySelectorAll(".st-card[data-out]:not([data-on])").forEach((c) => c.removeAttribute("data-out"));
    const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
    const out = [];
    for (const e of document.querySelectorAll(".st-card[data-on] .st-t,.st-card[data-on]:not([data-fact]) .st-l,.st-card[data-on][data-fact] .st-fact-t,.st-card[data-on][data-fact] .st-fact-s")) {
      const r = document.createRange(); r.selectNodeContents(e);
      const q = [...r.getClientRects()].filter((c) => c.width > 4 && c.height > 4);
      if (!q.length) continue;
      const st = getComputedStyle(e);
      pen.clearRect(0, 0, 1, 1); pen.fillStyle = st.color; pen.fillRect(0, 0, 1, 1);
      const [cr, cg, cb, ca] = pen.getImageData(0, 0, 1, 1).data;
      let a = ca / 255;
      for (let p = e; p && !p.matches(".st"); p = p.parentElement) a *= Number(getComputedStyle(p).opacity);
      out.push({ big: parseFloat(st.fontSize) >= 24, c: [cr, cg, cb], a, boxes: q.map((c) => [c.x, c.y, c.right, c.bottom]) });
    }
    return out;
  });
  const w0 = await words();
  if (!w0.length) { console.log(P, "no words"); continue; }
  const measure = async () => {
    const worst = [Infinity, Infinity];
    const ws = await words();
    await p.evaluate(() => { document.body.classList.add("words-off"); return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); });
    const shot = await p.screenshot({ encoding: "base64", captureBeyondViewport: false });
    await p.evaluate(() => document.body.classList.remove("words-off"));
    const r = await p.evaluate(async (shot, words) => {
      const img = await createImageBitmap(await (await fetch("data:image/png;base64," + shot)).blob());
      const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
      const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(img, 0, 0);
      const lin = (v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
      const lum = (r, g, b) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
      return words.map((w) => {
        const all = [];
        for (const [x0, y0, x1, y1] of w.boxes) {
          const x = Math.max(0, Math.floor(x0)), y = Math.max(0, Math.floor(y0));
          const d = g.getImageData(x, y, Math.ceil(x1 - x), Math.ceil(y1 - y)).data;
          for (let i = 0; i < d.length; i += 4) {
            const u = lum(d[i], d[i + 1], d[i + 2]);
            const k = lum(...w.c.map((v, j) => v * w.a + d[i + j] * (1 - w.a)));
            all.push((Math.max(u, k) + 0.05) / (Math.min(u, k) + 0.05));
          }
        }
        return all.sort((p, q) => p - q)[Math.floor(all.length * 0.03)];
      });
    }, shot, ws);
    ws.forEach((k, i) => (worst[k.big ? 0 : 1] = Math.min(worst[k.big ? 0 : 1], r[i])));
    return worst;
  };
  const spots = [];
  for (const w of w0) for (const [x0, y0, x1, y1] of w.boxes) spots.push([x0 + (x1 - x0) * 0.25, (y0 + y1) / 2], [x0 + (x1 - x0) * 0.8, (y0 + y1) / 2]);
  const few = spots.filter((_, i) => i % Math.ceil(spots.length / 4) === 0);
  const row = { none: null, simple: [Infinity, Infinity], true: [Infinity, Infinity] };
  await p.evaluate(() => document.dispatchEvent(new PointerEvent("pointerleave")));
  await p.mouse.move(W - 3, H - 3);
  await p.evaluate(() => { const q = window.__story.player; q.__cost ??= q.cost; });
  await sleep(120);
  row.none = await measure();
  for (const mode of ["simple", "true"]) {
    await p.evaluate((m) => { window.__story.player.dim = m === "simple"; }, mode);
    if (mode === "true") for (let i = 0; i < 60; i++) { const q = await p.evaluate(() => window.__story.state().lamp); if (q && q.at >= 0 && q.ready === q.at) break; await sleep(80); }
    for (const [x, y] of few) {
      await p.mouse.move(x, y);
      await sleep(mode === "true" ? 450 : 120);
      const v = await measure();
      row[mode] = row[mode].map((q, i) => Math.min(q, v[i]));
    }
    if (mode === "true") { const q = await p.evaluate(() => window.__story.state().lamp); if (!q || q.truth !== 1) console.log("   (the true lamp was not on:", JSON.stringify(q), ")"); }
  }
  const c = CARDS.find((c) => P > c.in && P < c.out);
  const f = (v) => v.map((k) => (k === Infinity ? "  - " : k.toFixed(1).padStart(4))).join(" /");
  least = least.map((v, i) => Math.min(v, row.true[i]));
  console.log(`${P.toFixed(2).padStart(5)}  ${`${c?.id} ${c?.part}`.padEnd(40)} ${f(row.none)}     ${f(row.simple)}     ${f(row.true)}`);
}
console.log("least under the true lamp", least.map((v) => v.toFixed(1)).join(" / "));
await b.close();
