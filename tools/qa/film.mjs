// Film frames FAST: one page load, then a jump to each film time (the whole
// contact sheet in about a minute; homestills.mjs reloads for every shot).
// Frozen by default (?freeze=1: springs snapped, time still). `live` keeps
// time running and holds each frame for `hold` ms, for time-based life.
//
// usage: node tools/qa/film.mjs <base> <outDir> "F,F,a..b:step" [W=1440] [H=900] [extraQuery] [hold=420] [live]
// then:  python tools/qa/sheet.py sheet.png 4 480 <outDir>/*.jpg
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import fs from "node:fs";
import path from "node:path";

const [, , base, outDir, list, W = "1440", H = "900", extra = "", hold = "420", mode = ""] = process.argv;
if (!base || !outDir || !list) throw new Error('usage: film.mjs <base> <outDir> "F,F,a..b:step" [W] [H] [extraQuery] [hold] [live]');
const times = list.split(",").flatMap((t) => {
  const m = t.match(/^([\d.]+)\.\.([\d.]+):([\d.]+)$/);
  if (!m) return [Number(t)];
  const out = [];
  for (let x = +m[1]; x <= +m[2] + 1e-6; x += +m[3]) out.push(+x.toFixed(4));
  return out;
});
fs.mkdirSync(outDir, { recursive: true });
const browser = await puppeteer.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
  args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${W},${H}`],
  defaultViewport: { width: +W, height: +H, deviceScaleFactor: 1, isMobile: +W < 600, hasTouch: +W < 600 },
});
const page = await browser.newPage();
const errs = [];
page.on("pageerror", (e) => errs.push(e.message));
page.on("console", (m) => { if (m.type() === "error" || /THREE|WebGL/.test(m.text())) errs.push(m.text().slice(0, 1500)); });
const live = mode === "live";
await page.goto(`${base}/?at=${times[0]}${live ? "" : "&freeze=1"}${extra ? "&" + extra : ""}`, { waitUntil: "load", timeout: 120000 });
await page.waitForFunction(() => document.documentElement.dataset.intro === "done" && window.__nd, { timeout: 60000 });
if (live) await page.waitForFunction(() => document.documentElement.dataset.lens === "1", { timeout: 60000 }).catch(() => errs.push("lens never ready"));
await new Promise((r) => setTimeout(r, 3500));
for (const F of times) {
  await page.evaluate((f) => window.__nd.jump(f), F);
  await new Promise((r) => setTimeout(r, +hold));
  await page.screenshot({ path: path.join(outDir, `F${F.toFixed(2).padStart(5, "0")}.jpg`), type: "jpeg", quality: 90 });
}
await browser.close();
console.log(`${times.length} frames → ${outDir}`);
console.log("errors:", errs.length ? [...new Set(errs)].slice(0, 6).join("\n---\n") : "none");
