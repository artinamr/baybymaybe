// Can a visitor of the published story page scroll past the end of the film to the form? (reads only, sends nothing)
import { createRequire } from "module";
const require = createRequire("C:/Nerodyn/baybymaybe/package.json");
const puppeteer = require("puppeteer-core");
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1280, height: 720 } });
const p = await b.newPage();
await p.goto(process.argv[2] || "https://artinamr.github.io/baybymaybe/story/", { waitUntil: "load" });
await new Promise((r) => setTimeout(r, 1500));
await p.evaluate(() => [...document.querySelectorAll("button")].find((x) => /silence/i.test(x.textContent)).click());
for (let i = 0; i < 60; i++) { await new Promise((r) => setTimeout(r, 1000)); const s = await p.evaluate(() => ({ st: document.documentElement.dataset.st || document.querySelector("[data-st]")?.dataset.st, y: scrollY, len: document.documentElement.scrollHeight, has: !!window.__story })); if (i % 10 === 0) console.log(i, JSON.stringify(s)); if (s.len > 15000 && i > 14) break; }
await p.evaluate(() => window.__story?.jump?.(29.4));
await new Promise((r) => setTimeout(r, 2500));
const at = () => p.evaluate(() => ({ screens: +(scrollY / innerHeight).toFixed(2), form: Math.round(document.querySelector("#contact")?.getBoundingClientRect().top ?? -1), page: +(document.documentElement.scrollHeight / innerHeight).toFixed(2) }));
console.log("at the end", JSON.stringify(await at()));
await p.mouse.move(640, 400);
for (let i = 0; i < 60; i++) { await p.mouse.wheel({ deltaY: 400 }); await new Promise((r) => setTimeout(r, 70)); if (i % 15 === 14) console.log("wheel", i + 1, JSON.stringify(await at())); }
await new Promise((r) => setTimeout(r, 1500));
console.log("after the wheel", JSON.stringify(await at()));
await p.evaluate(() => { const a = [...document.querySelectorAll('a[href*="#contact"]')].pop(); a?.click(); });
await new Promise((r) => setTimeout(r, 2500));
console.log("after pressing the audit button", JSON.stringify(await at()));
await b.close();
