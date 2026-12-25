// Is the film smooth to the eye? The page is played frame by frame (24 a second,
// the words' own animations stepped in time with the film) and each picture is
// compared with the one before. A cut, a flash, a layer that snaps on or off is
// a frame that differs far more from the last than its neighbours do: JOLT.
// usage: node tools/qa/story-jolts.mjs <base> [from=0.1] [to=28.8] [seconds a screen=4] [W=640] [H=400]
// (serve a plain build of out/ first; halves of the film can run side by side.
// KEEP=<dir> keeps the frames either side of each jolt)
import fs from "node:fs";
import puppeteer from "puppeteer-core";

const [, , base = "http://localhost:3100", from = "0.1", to = "28.8", pace = "4", W = "640", H = "400"] = process.argv;
const win = process.platform === "win32";
const CHROME = process.env.CHROME || (win ? "C:/Program Files/Google/Chrome/Application/chrome.exe" : "/opt/pw-browsers/chromium");
const GL = win ? ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
const keep = process.env.KEEP;
if (keep) fs.mkdirSync(keep, { recursive: true });
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, protocolTimeout: 600000, args: ["--no-sandbox", ...GL], defaultViewport: { width: +W, height: +H } });
const page = await browser.newPage();
await page.goto(`${base}/story/?at=${from}&freeze=1`, { waitUntil: "domcontentloaded", timeout: 300000 });
await page.waitForFunction(() => window.__story?.frames() > 2, { timeout: 300000, polling: 300 });
await new Promise((r) => setTimeout(r, 1200));
await page.evaluate((P) => {
  const w = window.__story.world;
  const update = w.update.bind(w);
  const render = w.render.bind(w);
  w.update = w.render = () => {};
  let T = 20;
  const seen = new WeakSet();
  const pen = Object.assign(document.createElement("canvas"), { width: 160, height: 100 }).getContext("2d", { willReadFrequently: true });
  let last = null;
  const film = (P, draw) => {
    T += 1 / 24;
    update({ dt: 1 / 24, time: T, P, pointer: { x: 0, y: 0, has: false } });
    if (draw) render(T);
  };
  for (let i = 0; i < 40; i++) film(P, i % 8 === 7);
  window.__frame = (P) =>
    new Promise((done) => {
      window.__story.jump(P);
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          for (const a of document.getAnimations()) {
            if (!seen.has(a)) {
              seen.add(a);
              a.pause();
              a.currentTime = 0;
            }
            const end = a.effect.getComputedTiming().endTime;
            const t = (a.currentTime || 0) + 1000 / 24;
            if (t >= end && isFinite(end)) a.finish();
            else a.currentTime = t;
          }
          film(P, true);
          done();
        })
      );
    });
  window.__differs = async (shot) => {
    pen.drawImage(await createImageBitmap(await (await fetch("data:image/jpeg;base64," + shot)).blob()), 0, 0, 160, 100);
    const d = pen.getImageData(0, 0, 160, 100).data;
    let sum = 0;
    if (last) for (let i = 0; i < d.length; i += 4) sum += Math.abs(d[i] - last[i]) + Math.abs(d[i + 1] - last[i + 1]) + Math.abs(d[i + 2] - last[i + 2]);
    last = d;
    return sum / (160 * 100 * 3);
  };
}, +from);
const diffs = [];
const shots = [];
const step = 1 / (24 * +pace);
let jolts = 0;
for (let P = +from; P <= +to; P += step) {
  await page.evaluate((P) => window.__frame(P), P);
  const shot = await page.screenshot({ encoding: "base64", type: "jpeg", quality: 90, captureBeyondViewport: false });
  diffs.push(await page.evaluate((s) => window.__differs(s), shot));
  shots.push(shot);
  if (shots.length > 3) shots.shift();
  const [a, b, c] = diffs.slice(-3);
  if (diffs.length > 3 && b > 1.2 && b > 1.7 * ((a + c) / 2)) {
    jolts++;
    console.log(`JOLT P ${(P - step).toFixed(3)}  ${b.toFixed(1)} between ${a.toFixed(1)} and ${c.toFixed(1)}`);
    if (keep) shots.forEach((s, i) => fs.writeFileSync(`${keep}/${(P - step).toFixed(3)}-${i}.jpg`, Buffer.from(s, "base64")));
  }
}
await browser.close();
console.log(`${diffs.length} frames, ${jolts} jolt(s); mean change ${(diffs.reduce((a, b) => a + b, 0) / diffs.length).toFixed(2)}, most ${Math.max(...diffs).toFixed(1)}`);
process.exit(jolts ? 1 : 0);
