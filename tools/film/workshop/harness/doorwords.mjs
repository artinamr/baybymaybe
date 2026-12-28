// doorwords.mjs <base> <tag> [w,h,dpr] [nofont]: the start screen with its words, with Inter or before it has come.
import { open, sleep } from "./chrome.mjs";
const [, , base, tag, size = "1440,810,1", nofont = ""] = process.argv;
const [w, h, dpr = 1] = size.split(",").map(Number);
const { b, p } = await open({ w, h, dpr });
if (process.env.MOBILE) await p.setViewport({ width: w, height: h, deviceScaleFactor: dpr, isMobile: true, hasTouch: true });
if (nofont) {
  await p.setRequestInterception(true);
  p.on("request", (r) => (r.resourceType() === "font" ? r.abort() : r.continue()));
}
await p.goto(`${base}/story/`, { waitUntil: "load" });
if (process.env.CSS) await p.addStyleTag({ content: process.env.CSS });
await p.waitForFunction(() => document.documentElement.hasAttribute("data-st-lit"), { timeout: 30000 }).catch(() => console.log("not lit"));
await sleep(800);
console.log(JSON.stringify(await p.evaluate(() => [...document.querySelectorAll(".st-door-in, .st-door-k, .st-door-t, .st-door-l, .st-door-go, .st-door-how, .st-door-read")].map((n) => { const r = n.getBoundingClientRect(); const c = getComputedStyle(n); return [n.className, Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height), c.fontFamily.slice(0, 50), c.fontSize]; }))));
await p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/${tag}.jpg`, type: "jpeg", quality: 88 });
await b.close();
