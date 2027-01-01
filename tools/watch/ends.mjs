// ends.mjs <port> : the start screen's title and the page's last screen, as pictures for the watching copy
import { createRequire } from "node:module"; import { writeFileSync } from "node:fs";
const require = createRequire("C:/Nerodyn/baybymaybe/package.json"); const pp = require("puppeteer-core");
const port = process.argv[2], OUT = "C:/Nerodyn/story-film/watch/words"; const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await pp.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--mute-audio", "--hide-scrollbars"] });
const end = setTimeout(() => b.close(), 80000);
try {
  const pg = await b.newPage(); await pg.setViewport({ width: 1920, height: 1080 });
  await pg.goto(`http://localhost:${port}/story/?codec=hevc`, { waitUntil: "domcontentloaded" });
  await pg.waitForFunction(() => document.documentElement.getAttribute("data-st") === "door", { timeout: 30000, polling: 100 }); await wait(2500);
  await pg.screenshot({ path: `${OUT}/door-page.png` });
  await pg.evaluate(() => { const s = document.createElement("style"); s.id = "only"; s.textContent = `html, body { background: transparent !important } body *, body *::before, body *::after { visibility: hidden !important } .st-door-k, .st-door-k::before, .st-door-t { visibility: visible !important }`; document.head.append(s); });
  await wait(200); await pg.screenshot({ path: `${OUT}/door-t.png`, omitBackground: true });
  await pg.goto(`http://localhost:${port}/story/?at=29.6&codec=hevc`, { waitUntil: "domcontentloaded" });
  await pg.waitForFunction(() => window.__story, { timeout: 30000, polling: 100 }); await wait(1500);
  const r = await pg.evaluate(() => { const e = document.querySelector(".st-end"), q = e.getBoundingClientRect(), i = document.querySelector(".st-end-in").getBoundingClientRect(); return { top: q.top, height: q.height, in: [i.top, i.height], y: scrollY }; });
  for (const [n, y] of [["end-a", r.y], ["end-b", r.y + r.in[0] + r.in[1] / 2 - 540]]) { await pg.evaluate((y) => window.scrollTo(0, y), y); await wait(1800); await pg.screenshot({ path: `${OUT}/${n}.png` }); }
  console.log(JSON.stringify(r)); writeFileSync(`${OUT}/end.json`, JSON.stringify(r));
} finally { clearTimeout(end); await b.close().catch(() => {}); }
