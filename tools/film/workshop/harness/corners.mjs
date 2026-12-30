// The last sheet's rounded corners: what stands behind them must be paper, also after the window has changed its size there.
import { open, sleep } from "./chrome.mjs";
import { execFileSync } from "node:child_process";
const base = process.argv[2] ?? "http://127.0.0.1:3147";
const { b, p } = await open({ w: 1280, h: 720, dpr: 1 });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 110000);
const dir = "C:/Nerodyn/story-film/player/shots/corners";
execFileSync("cmd", ["/c", "if not exist", dir.replaceAll("/", "\\"), "mkdir", dir.replaceAll("/", "\\")]);
const names = [];
async function shot(name) {
  const at = await p.evaluate(() => {
    const f = document.querySelector(".site-foot");
    const y = f.getBoundingClientRect().top + scrollY - innerHeight * 0.45;
    scrollTo(0, y);
    return [Math.round(y)];
  });
  await sleep(1400);
  const r = await p.evaluate(() => { const r = document.querySelector(".site-foot").getBoundingClientRect(); return [r.left, r.top, r.right, getComputedStyle(document.querySelector(".site-foot")).borderTopLeftRadius, innerWidth, innerHeight, window.__story.player.paper, scrollY]; });
  await p.screenshot({ path: `${dir}/${name}.png` });
  names.push([name, ...r]);
}
const film = async (url) => {
  await p.goto(url, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => window.__story?.frames() > 30 && window.__story.state().kind === "film", { timeout: 60000, polling: 60 });
  await sleep(800);
};
await film(`${base}/story/?at=28.4`);
await p.evaluate(() => window.__story.jump(29.6));
await sleep(2500);
await shot("wide");
await p.setViewport({ width: 1000, height: 640, deviceScaleFactor: 1 });
await sleep(900);
await shot("smaller");
await p.setViewport({ width: 1280, height: 900, deviceScaleFactor: 1 });
await sleep(900);
await shot("taller");
await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await film(`${base}/story/?at=28.4`);
await p.evaluate(() => window.__story.jump(29.6));
await sleep(2500);
await shot("phone");
await p.setViewport({ width: 844, height: 390, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await sleep(1200);
await shot("phone-turned");
await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await sleep(1200);
await shot("phone-back");
for (const n of names) console.log(JSON.stringify(n));
clearTimeout(enough);
await b.close();
process.exit(0);
