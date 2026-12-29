import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire("C:/Nerodyn/wt/story/package.json");
const puppeteer = require("puppeteer-core");
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
const p = await b.newPage();
await p.goto(`http://127.0.0.1:3143/story/?at=22.15&freeze=1&scale=0.75`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 1, { timeout: 60000 });
await p.addStyleTag({ content: fs.readFileSync("C:/Nerodyn/wt/story/app/story/story.css", "utf8") });
await p.evaluate(() => window.__story.jump(22.15));
await new Promise((r) => setTimeout(r, 1500));
console.log(await p.evaluate(() => {
  const c = document.querySelector(".st-ground");
  const s = getComputedStyle(c, "::after"), t = getComputedStyle(c, "::before");
  return JSON.stringify({ attrs: document.documentElement.getAttributeNames(), shade: c.style.getPropertyValue("--shade"), after: [s.opacity, s.content, s.backgroundImage.slice(0, 120), s.position, s.inset], before: [t.opacity, t.backgroundImage.slice(0, 80)] }, null, 1);
}));
await b.close();
