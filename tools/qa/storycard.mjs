// The story's share card (public/og/story.jpg, 1200×630): one of the film's own
// pictures, the hall with the title on its board, signed in the site's own Inter.
// Nothing else goes on it: the title is in the picture.
// usage: node tools/qa/storycard.mjs <picture, 16:9> [base=http://localhost:3100] [out=public/og/story.jpg] [top=0.0556]
//   picture: the film at 8.4 s (00504.jpg), as large as there is
//   base: any copy of the site, for the typeface (node tools/qa/serve.mjs out 3100)
//   top: how much of the picture's height is cut off above
//   CHROME=<path>, BARE=1 (no signature)
import puppeteer from "puppeteer-core";
import fs from "node:fs";
import { fileURLToPath } from "node:url";

const [, , picture, base = "http://localhost:3100", out = fileURLToPath(new URL("../../public/og/story.jpg", import.meta.url)), top = "0.0556"] = process.argv;
if (!picture) {
  console.error("usage: node tools/qa/storycard.mjs <picture> [base] [out] [top]");
  process.exit(1);
}
const CHROME = process.env.CHROME || (process.platform === "win32" ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium");
const still = fs.readFileSync(picture).toString("base64");
const MARK = `<svg viewBox="440 210 1170 1620" fill="currentColor" aria-hidden="true" style="width:100%;height:100%"><path d="M1024.1 223.099C1072.41 249.214 1124.15 274.149 1173.05 299.761C1308.95 370.927 1447.09 439.725 1582.27 512.166C1567.47 521.965 1538.01 537.433 1521.83 546.624L1398.95 616.541L1024.55 830.086C1016.42 828.418 909.427 765.123 891.335 754.789L465.643 512.402C522.324 481.003 585.352 449.565 643.049 419.672L1024.1 223.099Z"/><path d="M453.078 529.795C463.966 534.464 495.273 553.41 507.546 560.424L620.202 624.726L1013.4 848.933L1013.37 1505.9L1013.39 1702.25C1013.39 1738.89 1013.9 1776.85 1013.15 1813.41C1008.48 1805.57 998.714 1781.58 994.795 1772.55L958.748 1689.47L836.979 1408.55L453.078 529.795Z"/><path d="M1593.57 530.024L1594.27 530.56C1593.53 536.483 1566.1 595.725 1561.63 605.867L1465.4 825.407L1035.78 1812.2L1034.6 1811.5L1034.66 848.827L1593.57 530.024Z"/></svg>`;
// (16:9 at the card's width is 675 high: 45 to spare.)
const signed = process.env.BARE
  ? ""
  : `<div style="position:absolute;inset:0;background:radial-gradient(440px 96px at 0 100%,rgba(5,5,8,.88) 0%,rgba(5,5,8,.7) 46%,rgba(5,5,8,0) 100%),radial-gradient(440px 96px at 100% 100%,rgba(5,5,8,.88) 0%,rgba(5,5,8,.7) 46%,rgba(5,5,8,0) 100%)"></div>
  <div style="position:absolute;left:40px;right:40px;bottom:26px;display:flex;align-items:center;gap:12px;font-size:24px;line-height:1;font-weight:600;letter-spacing:-0.02em">
    <span style="width:20px;height:28px;display:inline-block">${MARK}</span>Nerodyn
    <span style="margin-left:auto;font-size:20px;font-weight:450;letter-spacing:-0.01em;color:rgba(246,245,242,.86)">A five-minute film</span>
  </div>`;
const card = `<div style="position:fixed;inset:0;width:1200px;height:630px;z-index:99999;overflow:hidden;font-family:var(--font-inter),Inter,sans-serif;color:#F6F5F2;background:#07080d">
  <img src="data:image/jpeg;base64,${still}" style="position:absolute;left:0;top:${(-675 * parseFloat(top)).toFixed(2)}px;width:1200px;height:675px;display:block;max-width:none">${signed}</div>`;

const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox", "--window-size=1200,630"] });
const page = await browser.newPage();
await page.setViewport({ width: 1200, height: 630, deviceScaleFactor: 1 });
// Any page of the site brings its own Inter (next/font) with it.
await page.goto(`${base}/privacy/`, { waitUntil: "networkidle0", timeout: 120000 });
await page.evaluate(() => document.fonts.ready);
await page.evaluate((html) => document.body.insertAdjacentHTML("beforeend", html), card);
await page.evaluate(() => Promise.all([...document.images].filter((i) => i.src.startsWith("data:")).map((i) => i.decode())));
await new Promise((r) => setTimeout(r, 300));
await page.screenshot({ path: out, type: "jpeg", quality: 88, clip: { x: 0, y: 0, width: 1200, height: 630 } });
console.log(out, Math.round(fs.statSync(out).size / 1024), "KB");
await browser.close();
