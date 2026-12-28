// Does the lens ever run into the dark? The whole film is stepped through and
// how much of each frame is black is measured: a dark thing sweeping past the
// lens fills the picture for a frame or two and reads as a cut.
//
//   node tools/qa/story-dark.mjs http://localhost:3300 [from] [to] [step]
import puppeteer from "puppeteer-core";
const [B = "http://localhost:3300", A = "0.2", Z = "28.4", STEP = "0.02"] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/opt/pw-browsers/chromium", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const page = await browser.newPage();
await page.setViewport({ width: 384, height: 216, deviceScaleFactor: 1 });
page.on("pageerror", (e) => console.log("ERROR", e.message));
await page.goto(`${B}/story/?at=${A}&freeze=1&hud=0`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story, { timeout: 180000, polling: 200 });
const log = await page.evaluate(async ([a, z, st]) => {
  const w = window.__story.world;
  const cv = document.querySelector("canvas[data-engine]");
  const gl = cv.getContext("webgl2");
  const px = new Uint8Array(cv.width * cv.height * 4);
  const out = [];
  let t = 10;
  for (let P = a; P <= z; P += st) {
    t += 1 / 30;
    w.update({ dt: 1 / 30, time: t, P, pointer: { x: 0, y: 0, has: false } });
    w.render(t);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.readPixels(0, 0, cv.width, cv.height, gl.RGBA, gl.UNSIGNED_BYTE, px);
    let n = 0;
    let s = 0;
    for (let i = 0; i < px.length; i += 4) {
      const l = px[i] * 0.21 + px[i + 1] * 0.72 + px[i + 2] * 0.07;
      s += l;
      if (l < 9) n++;
    }
    out.push([+P.toFixed(2), +((n * 4) / px.length).toFixed(3), +((s * 4) / px.length).toFixed(1)]);
    if (out.length % 40 === 0) await new Promise((r) => setTimeout(r, 0));
  }
  return out;
}, [Number(A), Number(Z), Number(STEP)]);
await browser.close();
// A bump: much darker than it was a moment before and will be a moment after.
let bad = 0;
const R = Math.max(2, Math.round(0.24 / Number(STEP)));
for (let i = R; i < log.length - R; i++) {
  const [P, n, m] = log[i];
  const before = Math.min(...log.slice(i - R, i - R + 3).map((l) => l[1]));
  const after = Math.min(...log.slice(i + R - 2, i + R + 1).map((l) => l[1]));
  if (n - Math.max(before, after) > 0.16) {
    bad++;
    console.log(`P ${P}: ${Math.round(n * 100)}% black (${Math.round(before * 100)}% before, ${Math.round(after * 100)}% after), mean ${m}`);
  }
}
const most = [...log].sort((a, b) => b[1] - a[1]).slice(0, 5);
console.log(`${A} to ${Z}: ${log.length} frames, ${bad} dark sweeps; the darkest ${most.map((l) => `${l[0]} (${Math.round(l[1] * 100)}%)`).join(", ")}`);
if (process.env.ALL) console.log(log.map((l) => l.join(" ")).join("\n"));
process.exit(bad ? 1 : 0);
