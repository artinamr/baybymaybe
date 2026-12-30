// The start screen's geometry in many windows: node doorsize.mjs <base> <out.json> [phase=door|nofilm] [css file to add]
import { readFileSync, writeFileSync } from "node:fs";
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , base, out, phase = "door", css] = process.argv;
const SIZES = [[2560, 1440], [1920, 1080], [1440, 900], [1366, 768], [1280, 720], [1024, 768], [1180, 820], [820, 1180], [768, 1024], [844, 390], [932, 430], [667, 375], [740, 600], [430, 932], [412, 915], [390, 844], [390, 664], [375, 667], [375, 553], [360, 740], [360, 640], [360, 560], [320, 568], [320, 454], [480, 270], [360, 202], [320, 256], [320, 200]];
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] });
const page = await b.newPage();
if (phase === "nofilm") {
  await page.setRequestInterception(true);
  page.on("request", (r) => (r.url().includes("/story/film.json") ? r.abort() : r.continue()));
}
await page.setViewport({ width: 1440, height: 900 });
await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await page.waitForFunction((p) => document.documentElement.getAttribute("data-st") === p && document.fonts.status === "loaded", { timeout: 60000 }, phase);
if (css) await page.addStyleTag({ content: readFileSync(css, "utf8") });
const all = {};
for (const [w, h] of SIZES) {
  await page.setViewport({ width: w, height: h });
  await new Promise((r) => setTimeout(r, 350));
  all[`${w}x${h}`] = await page.evaluate(() => {
    const d = document.querySelector(".st-door");
    const r = (q) => { const e = document.querySelector(q); if (!e) return null; const { x, y, width, height } = e.getBoundingClientRect(); return [x, y, width, height].map((v) => +v.toFixed(1)); };
    const after = getComputedStyle(d, "::after");
    return { over: d.scrollHeight - d.clientHeight, k: r(".st-door-k"), t: r(".st-door-t"), l: r(".st-door-l"), go: r(".st-door-go"), b1: r(".st-door .st-btn"), b2: r(".st-door .st-btn:nth-child(2)"), how: r(".st-door-how"), read: r(".st-door-read"), load: r(".st-door-load"), still: r(".st-still"), after: [after.width, after.height] };
  });
}
await b.close();
writeFileSync(out, JSON.stringify(all, null, 1));
console.log(Object.entries(all).map(([k, v]) => `${k}: over ${v.over}, read ends ${v.read ? (v.read[1] + v.read[3]).toFixed(0) : "-"}`).join("\n"));
