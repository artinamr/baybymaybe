// Can every word be read? The story film stopped at many places, and every
// word on the page at each (the cards, the research finding and its source, the
// bar, the counter, the buttons) measured against the picture behind it: WCAG
// contrast, at the worst 3% of the pixels its words stand on. FAIL: under 4.5 to 1, or
// under 3 to 1 for large type (24 px and up). The film's own words ask for more
// (low: a title under 4.5 to 1, the line under it below 6 to 1).
// usage: node tools/qa/story-words.mjs <base> [part/of=1/1] [step=0.2] [W=1024] [H=640]     (env: FROM, TO: only this stretch)
// (serve a plain build of out/ first; "1/2" and "2/2" can run side by side)
import puppeteer from "puppeteer-core";

const [, , base = "http://localhost:3100", part = "1/1", step = "0.2", W = "1024", H = "640"] = process.argv;
const [k, of] = part.split("/").map(Number);
const win = process.platform === "win32";
const CHROME = process.env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium");
const GL = win ? ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, protocolTimeout: 600000, args: ["--no-sandbox", ...GL], defaultViewport: { width: +W, height: +H } });
const page = await browser.newPage();
// (The picture at three quarters of its size is enough to know how bright it is.)
await page.goto(`${base}/story/?at=0.3&freeze=1&scale=0.75`, { waitUntil: "domcontentloaded", timeout: 300000 });
await page.waitForFunction(() => window.__story?.frames() > 1, { timeout: 300000, polling: 300 });
await page.evaluate(
  () => {
    const style = (id, css) => {
      const s = document.createElement("style");
      s.id = id;
      s.textContent = css;
      document.head.append(s);
    };
    // (Always: a word that is still on its way in would be taken for a faint one.)
    style("words-still", ".st *,.st *::before,.st *::after{transition:none!important;animation:none!important}");
    style("words-off", ".st-card *,.st-now *,.st-bar *,.st-count *,.st-hud *{color:transparent!important}");
    // The right picture is up, and has been for two frames. (A card that left without its transition doesn't know that it has.)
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
  }
);
const places = [];
// (As far as the page's paper, whose own words are none of the film's.)
for (let P = +(process.env.FROM || 0.18); P < +(process.env.TO || 29.1); P += +step) places.push(+P.toFixed(2));
let texts = 0;
let bad = 0;
let low = 0;
// The weakest of each, to set the ground behind a card by (timeline.ts `ground`).
const weak = new Map();
for (const P of places.filter((_, i) => i % of === k - 1)) {
  await page.evaluate((P) => {
    window.__story.jump(P);
    return window.__there();
  }, P);
  const words = await page.evaluate(() => {
    const off = document.getElementById("words-off");
    off.disabled = true;
    const out = [];
    const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
    for (const e of document.querySelectorAll(".st-card[data-on] .st-t,.st-card[data-on]:not([data-fact]) .st-l,.st-card[data-on][data-fact] .st-fact-t,.st-card[data-on][data-fact] .st-fact-s,.st-now-t,.st-bar-title,.st-count[data-show] .st-count-l,.st-chip")) {
      const r = document.createRange();
      r.selectNodeContents(e);
      const q = [...r.getClientRects()].filter((c) => c.width > 4 && c.height > 4);
      if (!q.length) continue;
      const style = getComputedStyle(e);
      pen.clearRect(0, 0, 1, 1);
      pen.fillStyle = style.color;
      pen.fillRect(0, 0, 1, 1);
      const [cr, cg, cb, ca] = pen.getImageData(0, 0, 1, 1).data;
      let a = ca / 255;
      for (let p = e; p && !p.matches(".st"); p = p.parentElement) a *= Number(getComputedStyle(p).opacity);
      out.push({ what: e.classList[0], text: e.textContent.trim().slice(0, 40), size: parseFloat(style.fontSize), c: [cr, cg, cb], a, boxes: q.map((c) => [c.x, c.y, c.right, c.bottom]) });
    }
    off.disabled = false;
    return out;
  });
  const shot = await page.screenshot({ encoding: "base64", captureBeyondViewport: false });
  const found = await page.evaluate(
    async (shot, words) => {
      const img = await createImageBitmap(await (await fetch("data:image/png;base64," + shot)).blob());
      const c = document.createElement("canvas");
      c.width = img.width;
      c.height = img.height;
      const g = c.getContext("2d", { willReadFrequently: true });
      g.drawImage(img, 0, 0);
      const lin = (v) => ((v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
      const lum = (r, g, b) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
      return words.map((w) => {
        const all = [];
        for (const [x0, y0, x1, y1] of w.boxes) {
          const x = Math.max(0, Math.floor(x0));
          const y = Math.max(0, Math.floor(y0));
          const d = g.getImageData(x, y, Math.max(1, Math.min(c.width - x, Math.ceil(x1 - x))), Math.max(1, Math.min(c.height - y, Math.ceil(y1 - y)))).data;
          for (let i = 0; i < d.length; i += 4) {
            const under = lum(d[i], d[i + 1], d[i + 2]);
            const ink = lum(...w.c.map((v, j) => v * w.a + d[i + j] * (1 - w.a)));
            all.push((Math.max(under, ink) + 0.05) / (Math.min(under, ink) + 0.05));
          }
        }
        all.sort((p, q) => p - q);
        return all[Math.floor(all.length * 0.03)];
      });
    },
    shot,
    words
  );
  words.forEach((w, i) => {
    // (A button that is put away for this part of the film is meant to be faint.)
    if (w.a < 0.5) return;
    texts++;
    const was = weak.get(w.text);
    if (!was || found[i] < was.r) weak.set(w.text, { r: found[i], P, what: w.what, size: w.size });
    const film = /^st-(t|l|fact-t)$/.test(w.what);
    const fail = found[i] < (w.size >= 24 ? 3 : 4.5);
    if (!fail && !(film && found[i] < (w.size >= 24 ? 4.5 : 6))) return;
    console.log(`${fail ? "FAIL" : "low "} P ${P}  ${found[i].toFixed(1)} to 1  ${w.what} "${w.text}"`);
    fail ? bad++ : low++;
  });
}
await browser.close();
for (const [text, w] of [...weak].sort((a, b) => a[1].P - b[1].P)) if (w.what.startsWith("st-t") || w.what.startsWith("st-l") || w.what.startsWith("st-fact")) console.log(`  ${w.r.toFixed(1).padStart(5)} to 1 at P ${w.P.toFixed(2).padStart(5)}  ${String(Math.round(w.size)).padStart(3)} px  ${text}`);
console.log(`${texts} words and lines measured, ${bad} hard to read, ${low} below what the film asks for`);
process.exit(bad ? 1 : 0);
