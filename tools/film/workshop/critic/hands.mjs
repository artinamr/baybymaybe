// The open hands in the browser, frame by frame around the moment it goes on: node critic/hands.mjs <base> [end place]
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const [, , base, ...tos] = process.argv;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1440,810"], defaultViewport: { width: 1440, height: 810 } });
const page = await b.newPage();
page.on("pageerror", (e) => console.log("error", e.message));
await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.state().ready, { timeout: 60000, polling: 60 });
await sleep(500);
await page.evaluate(() => {
  window.__log = [];
  const f = (now) => {
    requestAnimationFrame(f);
    const s = window.__story.state();
    window.__log.push([now, s.P, s.Ps, s.t, s.shown, s.wanted, s.playing, s.wait, s.drift, s.kind]);
  };
  requestAnimationFrame(f);
  [...document.querySelectorAll(".st-btn")].pop()?.click();
});
await page.waitForFunction(() => window.__story.way() === null && window.__story.state().Ps > 0.05, { timeout: 30000, polling: 60 });
await page.mouse.move(700, 400);
for (const to of tos.length ? tos.map(Number) : [15.377]) {
  await page.evaluate(() => window.__story.jump(14.88));
  await sleep(1500);
  await page.evaluate(() => window.__log.splice(0));
  let left = Math.round((to - 14.88) * 810);
  while (left > 0) { await page.mouse.wheel({ deltaY: Math.min(60, left) }); left -= 60; await sleep(60); }
  const off = await page.evaluate(() => performance.now());
  await page.waitForFunction(() => window.__story.state().playing, { timeout: 12000, polling: 30 });
  await sleep(1200);
  const log = await page.evaluate(() => window.__log);
  const i = log.findIndex((l) => l[6]);
  let back = 0;
  for (let k = i; k < log.length - 1; k++) back = Math.min(back, log[k + 1][3] - log[k][3]);
  console.log(`--- to ${to}: goes on ${((log[i][0] - off) / 1000).toFixed(2)} s after; back at most ${back.toFixed(4)} s`);
  for (const l of [...log.slice(Math.max(0, i - 5), i + 14)]) console.log(l.map((x) => (typeof x === "number" ? +x.toFixed(4) : x)).join("  "));
}
await b.close();
