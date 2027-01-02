// How strong does the ground behind each card of the story film have to be (components/story/timeline.ts, `ground`)?
// Measured on the page itself: the film stopped at several places inside a card's window, the picture behind its words taken
// once without the ground and once with all of it, and the least in between that gives a title 5 to 1 and the line under it
// (and the finding that takes the line's place) 6 to 1, over the worst 3% of the pixels they stand on.
// usage: node tools/qa/film-grounds.mjs <base> <WxH[@dpr][t]>[,<WxH>…] [only these cards, as id-part …]
// (env: STEP=0.05, in P: tiles ride by behind some of them, so look often; NOT=5,6: pieces of the film to leave out of it)
// (The film has to be there: a plain build of out/ with the film laid over it. About two minutes a window.)
import fs from "node:fs";
import puppeteer from "puppeteer-core";

const [, , base = "http://localhost:3100", sizes = "1440x900", ...only] = process.argv;
const STEP = +(process.env.STEP || 0.05);
const NOT = (process.env.NOT || "").split(",").filter(Boolean).map(Number);
const win = process.platform === "win32";
const CHROME = process.env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium");
const GL = win ? ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
const source = fs.readFileSync(new URL("../../components/story/timeline.ts", import.meta.url), "utf8");
const ELSE = +/GROUND = ([\d.]+)/.exec(source)[1];
const cards = [...source.matchAll(/\{ id: "([\w-]+)", part: "(\w+)", in: ([\d.]+), out: ([\d.]+)(?:, ground: ([\d.]+))?/g)]
  .map(([, id, part, a, b, g]) => ({ key: `${id}-${part}`, a: +a, b: +b, now: g ? +g : ELSE, need: {} }))
  .filter((c) => !only.length || only.includes(c.key));

const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--mute-audio", ...GL] });
for (const size of sizes.split(",")) {
  const [, W, H, dpr, touch] = /^(\d+)x(\d+)(?:@([\d.]+))?(t?)$/.exec(size);
  const page = await browser.newPage();
  await page.setViewport({ width: +W, height: +H, deviceScaleFactor: +(dpr || 1), isMobile: !!touch, hasTouch: !!touch });
  await page.goto(`${base}/story/?at=0.3&freeze=1${process.env.CODEC ? `&codec=${process.env.CODEC}` : ""}`, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForFunction(() => window.__story?.frames() > 1, { timeout: 60000, polling: 200 });
  await page.evaluate(() => {
    const style = (id, css) => document.head.append(Object.assign(document.createElement("style"), { id, textContent: css }));
    style("still", ".st *,.st *::before,.st *::after{transition:none!important;animation:none!important}");
    style("off", ".st-card *,.st-now *,.st-bar *,.st-count *,.st-hud *{color:transparent!important}");
    style("none", ".st-ground::before,.st-ground::after{opacity:0!important}");
    style("all", "html:not([data-st-light]) .st-ground::before,html[data-st-light] .st-ground::after{opacity:1!important}");
    window.__there = async () => {
      const raf = () => new Promise((r) => requestAnimationFrame(r));
      const t0 = performance.now();
      for (let n = 0; n < 2 && performance.now() - t0 < 8000; ) {
        await raf();
        const s = window.__story.state();
        n = s.kind === "film" && Math.abs(s.shown - s.wanted) < 1 && !s.fading ? n + 1 : 0;
      }
      await raf();
    };
    window.__only = (id) => {
      for (const s of ["none", "all"]) document.getElementById(s).disabled = s !== id;
    };
  });
  for (const c of cards) {
    let need = 0;
    let has = 1;
    let where = "";
    let seen = 0;
    const many = Math.ceil((c.b - c.a) / STEP) + 1;
    for (let i = 0; i < many; i++) {
      const P = c.a + 0.012 + ((c.b - c.a - 0.024) * i) / (many - 1);
      const words = await page.evaluate(
        async (P, key, not) => {
          window.__story.jump(P);
          await window.__there();
          if (not.includes(Math.floor(window.__story.state().wanted / 96))) return [];
          const card = document.querySelector(`[data-card="${key}"][data-on]`);
          if (!card) return null;
          // (Words that stand under the picture, as on a phone held upright, stand on the page's own ground.)
          if (getComputedStyle(document.querySelector(".st-ground")).display === "none") return [];
          const off = document.getElementById("off");
          off.disabled = true;
          const out = [];
          const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
          for (const e of card.querySelectorAll(card.dataset.fact !== undefined ? ".st-t,.st-fact-t,.st-fact-s" : ".st-t,.st-l")) {
            const r = document.createRange();
            r.selectNodeContents(e);
            const q = [...r.getClientRects()].filter((b) => b.width > 4 && b.height > 4);
            const style = getComputedStyle(e);
            pen.clearRect(0, 0, 1, 1);
            pen.fillStyle = style.color;
            pen.fillRect(0, 0, 1, 1);
            const [cr, cg, cb, ca] = pen.getImageData(0, 0, 1, 1).data;
            if (q.length) out.push({ ask: parseFloat(style.fontSize) >= 24 ? 5 : 6, c: [cr, cg, cb], a: ca / 255, boxes: q.map((b) => [b.x, b.y, b.right, b.bottom]), what: e.className });
          }
          off.disabled = false;
          return out;
        },
        P,
        c.key,
        NOT
      );
      if (!words) {
        console.log(`  ${c.key} isn't up at P ${P.toFixed(2)} (${size})`);
        continue;
      }
      if (!words.length) continue;
      seen++;
      // (What it has now: the card's own number, and in a low window more than that.)
      has = await page.evaluate(() => (window.__only(""), Math.max(...["::before", "::after"].map((e) => +getComputedStyle(document.querySelector(".st-ground"), e).opacity))));
      const all = words.flatMap((w) => w.boxes);
      const x = Math.max(0, Math.floor(Math.min(...all.map((b) => b[0]))));
      const y = Math.max(0, Math.floor(Math.min(...all.map((b) => b[1]))));
      const clip = { x, y, width: Math.min(+W - x, Math.ceil(Math.max(...all.map((b) => b[2])) - x)), height: Math.min(+H - y, Math.ceil(Math.max(...all.map((b) => b[3])) - y)) };
      const shots = [];
      for (const how of ["none", "all"]) {
        await page.evaluate((how) => (window.__only(how), new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))), how);
        shots.push(await page.screenshot({ encoding: "base64", captureBeyondViewport: false, clip: { ...clip, y: clip.y + (await page.evaluate(() => scrollY)) } }));
      }
      const s = await page.evaluate(
        async (shots, words, clip, k) => {
          const read = async (b64) => {
            const img = await createImageBitmap(await (await fetch("data:image/png;base64," + b64)).blob());
            const g = Object.assign(document.createElement("canvas"), { width: img.width, height: img.height }).getContext("2d", { willReadFrequently: true });
            g.drawImage(img, 0, 0);
            return g.getImageData(0, 0, img.width, img.height);
          };
          const [a, b] = [await read(shots[0]), await read(shots[1])];
          const lin = new Float32Array(1025).map((_, i) => ((i /= 1024) <= 0.04045 ? i / 12.92 : ((i + 0.055) / 1.055) ** 2.4));
          const at = (v) => lin[Math.round((v / 255) * 1024)];
          const reads = (w, s) => {
            const all = [];
            for (const [x0, y0, x1, y1] of w.boxes)
              for (let y = Math.max(0, Math.floor((y0 - clip.y) * k)); y < Math.min(a.height, (y1 - clip.y) * k); y += 2)
                for (let x = Math.max(0, Math.floor((x0 - clip.x) * k)); x < Math.min(a.width, (x1 - clip.x) * k); x += 2) {
                  const i = (y * a.width + x) * 4;
                  const u = [0, 1, 2].map((j) => a.data[i + j] + (b.data[i + j] - a.data[i + j]) * s);
                  const t = w.c.map((v, j) => v * w.a + u[j] * (1 - w.a));
                  const [p, q] = [u, t].map((c) => 0.2126 * at(c[0]) + 0.7152 * at(c[1]) + 0.0722 * at(c[2]) + 0.05);
                  all.push(Math.max(p, q) / Math.min(p, q));
                }
            all.sort((p, q) => p - q);
            return all[Math.floor(all.length * 0.03)];
          };
          let most = { s: 0, what: "" };
          for (const w of words) {
            if (reads(w, 0) >= w.ask) continue;
            let lo = 0;
            let hi = 1;
            for (let n = 0; n < 7; n++) {
              const m = (lo + hi) / 2;
              if (reads(w, m) >= w.ask) hi = m;
              else lo = m;
            }
            if (hi > most.s) most = { s: hi, what: w.what };
          }
          return most;
        },
        shots,
        words,
        clip,
        +(dpr || 1)
      );
      if (s.s > need) [need, where] = [s.s, `${s.what.replace("st-", "")} at P ${P.toFixed(2)}`];
    }
    c.need[size] = [need, seen ? where : "(not seen)", has];
  }
  await page.close();
}
await browser.close();
const pad = (s, n) => String(s).padEnd(n);
console.log("(needs / has)".padEnd(28) + sizes.split(",").map((s) => pad(s, 32)).join(""));
let few = 0;
for (const c of cards) {
  const all = Object.values(c.need);
  const few1 = all.some(([n, , h]) => n > h + 0.005);
  few += few1;
  console.log(pad(c.key, 22) + pad(c.now.toFixed(2), 6) + all.map(([n, w, h]) => pad(`${n.toFixed(2)} / ${h.toFixed(2)} ${n > h + 0.005 ? "<<" : "  "} ${w}`, 32)).join("") + (few1 ? "  MORE" : all.every(([n, , h]) => n < h - 0.05) ? "  less would do" : ""));
}
console.log(few ? `${few} cards need more ground` : "every card has enough");
process.exit(few ? 1 : 0);
