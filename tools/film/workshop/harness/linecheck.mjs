import { open, sleep } from "./chrome.mjs";
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
await p.goto(`http://127.0.0.1:3145/story/?at=20.27&freeze=1&scale=0.75`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.frames() > 1, { timeout: 60000 });
await sleep(1500);
console.log(JSON.stringify(await p.evaluate(() => [...document.querySelectorAll(".st-card[data-on]")].map((c) => [c.dataset.card, c.hasAttribute("data-fact"), [...c.querySelectorAll(".st-l")].map((l) => { const r = document.createRange(); r.selectNodeContents(l); return [l.classList[0], l.textContent, getComputedStyle(l).color, getComputedStyle(l).opacity, r.getClientRects().length]; })]))));
await b.close();
