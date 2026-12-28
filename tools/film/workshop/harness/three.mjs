// three.mjs <base> <tag>: the start screen at rest, with the hand far to the left, and half way in (with the words, as the page shows it).
import { open, sleep } from "./chrome.mjs";
const [, , base, tag = "door3"] = process.argv;
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
const shot = (n) => p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/${tag}-${n}.jpg`, type: "jpeg", quality: 92 });
await p.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => window.__story?.state().door?.full, { timeout: 60000 });
await sleep(1500);
await shot("rest");
await p.mouse.move(1200, 300);
for (let i = 0; i <= 26; i++) { await p.mouse.move(1200 - i * 44, 300 + i * 4); await sleep(14); }
// (at the end of its swing)
await p.waitForFunction(() => { const d = window.__story.state().door; return d.angle < -6 && d.speed >= 0; }, { timeout: 4000, polling: 8 }).catch(() => {});
console.log("angle", await p.evaluate(() => window.__story.state().door.angle));
await shot("left");
await p.evaluate(() => [...document.querySelectorAll(".st-btn")].pop()?.click());
await p.waitForFunction(() => window.__story.state().t > -2.05 && !window.__story.state().door, { timeout: 8000, polling: 8 });
console.log("t", await p.evaluate(() => window.__story.state().t));
await shot("half");
await b.close();
