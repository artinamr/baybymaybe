// ground.mjs <base> <card id, id:beat, ... or all> [shades] [W,H] [step]: the contrast of a card's words for several strengths of the ground behind them.
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const ts = require("typescript");
const [, , base, want = "all", shades = "0.5,0.64,0.72,0.8", size = "1440,810", step = "0.12"] = process.argv;
const [W, H] = size.split(",").map(Number);
const src = fs.readFileSync("C:/Nerodyn/wt/story/components/story/timeline.ts", "utf8");
const js = ts.transpileModule(src, { compilerOptions: { target: "ES2022", module: "ESNext" } }).outputText.replace(/^import .*$/gm, "");
const { CARDS } = await import("data:text/javascript;base64," + Buffer.from(js).toString("base64"));
const names = want === "all" ? null : want.split(",");
const cards = CARDS.filter((c) => !names || names.includes(c.part === "beat" ? `${c.id}:beat` : c.id) || names.includes(`${c.id}:${c.part}`));
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: W, height: H } });
const p = await b.newPage();
await p.goto(`${base}/story/?at=${cards[0].in + 0.1}&freeze=1&scale=0.75`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 1, { timeout: 60000 });
if (process.env.CSS) await p.addStyleTag({ content: fs.readFileSync("C:/Nerodyn/wt/story/app/story/story.css", "utf8") });
await p.evaluate(() => {
  const s = document.createElement("style");
  s.textContent = ".st *,.st *::before,.st *::after{transition:none!important;animation:none!important}.words-off .st-card *{color:transparent!important}";
  document.head.append(s);
  window.__there = async () => {
    const raf = () => new Promise((r) => requestAnimationFrame(r));
    const t0 = performance.now();
    for (let n = 0; n < 2 && performance.now() - t0 < 8000; ) {
      await raf();
      const s = window.__story.state();
      n = s.kind === "film" && Math.abs(s.shown - s.wanted) < 1 && !s.fading ? n + 1 : 0;
    }
    document.querySelectorAll(".st-card[data-out]:not([data-on])").forEach((c) => c.removeAttribute("data-out"));
    await raf();
  };
});
const list = shades.split(",").map(Number);
console.log(`${"card".padEnd(20)}${"".padEnd(6)}${list.map((s) => String(s).padStart(12)).join("")}     (title / line, to 1, at the worst moment)`);
for (const c of cards) {
  const worst = {};
  for (let P = c.in + 0.03; P < c.out - 0.02; P += +step) {
    await p.evaluate((P) => (window.__story.jump(P), window.__there()), P);
    const words = await p.evaluate(() => {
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
    for (const s of list) {
      await p.evaluate((s) => { document.body.classList.add("words-off"); document.querySelector(".st-ground").style.setProperty("--shade", String(s)); return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); }, s);
      const shot = await p.screenshot({ encoding: "base64", captureBeyondViewport: false });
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
      }, shot, words);
      const w = (worst[s] ??= { big: Infinity, small: Infinity });
      words.forEach((k, i) => {
        const q = k.big ? "big" : "small";
        if (r[i] < w[q]) (w[q] = r[i]), (w[q + "P"] = P);
      });
      await p.evaluate(() => document.body.classList.remove("words-off"));
    }
  }
  const f = (v) => (v === Infinity ? " - " : v.toFixed(1));
  console.log(`${`${c.id} ${c.part}`.padEnd(20)}${String(c.ground ?? 0.42).padEnd(6)}${list.map((s) => `${f(worst[s].big)} /${f(worst[s].small).padStart(5)}`.padStart(12)).join("")}   worst at P ${worst[list[0]].bigP?.toFixed(2) ?? "-"} / ${worst[list[0]].smallP?.toFixed(2) ?? "-"}`);
}
await b.close();
