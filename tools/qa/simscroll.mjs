// A wheel scroll through the home film at TRUE speed on any machine, GPU or not:
// the page runs on a simulated clock (33 ms a frame), so springs, clocks and
// words keep the timing a real screen has however slowly each frame is drawn.
// (CSS transitions still run in real time: a word's fade looks further on.)
// usage: node simscroll.mjs <base> <from page S> <px per second> <seconds> <outDir>
import { createRequire } from "node:module";
import fs from "node:fs";
const { chromium } = createRequire("/opt/pw-browsers/")("playwright");
const [, , base = "http://127.0.0.1:3100", from = "3.8", speed = "500", secs = "2.5", out = "sim"] = process.argv;
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const page = await browser.newPage({ viewport: { width: 1024, height: 640 } });
page.on("pageerror", (e) => console.log("ERR", e.message));
// Installed before the page loads: installing it later sets the clock back and flings the camera away.
await page.clock.install();
await page.goto(`${base}/?at=${from}`);
await page.waitForFunction(() => window.__nd, null, { timeout: 60000 });
await page.waitForTimeout(5000);
await page.clock.pauseAt(await page.evaluate(() => Date.now() + 1500));
for (let i = 0; i < 30; i++) await page.clock.runFor(33);
const n = Math.round(+secs * 30);
const every = Math.ceil(n / 12);
for (let i = 0, k = 0; i < n; i++) {
  if (i % 3 === 0) await page.mouse.wheel(0, +speed / 10);
  await page.clock.runFor(33);
  if (i % every === 0) await page.screenshot({ path: `${out}/${String(k++).padStart(2, "0")}.jpg`, type: "jpeg", quality: 85 });
}
await browser.close();
