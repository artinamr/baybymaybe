// Is there ever a frame with nothing in it? The page's own frames are run one
// after another on a clock this script keeps (so a slow machine, a fast one
// and one that changes its mind can all be played here), and straight after
// each frame, before the browser shows it, the film's canvas is read back.
//
//   node tools/qa/story-black.mjs http://localhost:3300 [from] [to] [WxH] [dpr]
//
// Reports every frame shown black (or far darker than the one before and the
// one after it), and every size the canvas was given.
import puppeteer from "puppeteer-core";
const [B = "http://localhost:3300", A = "2", Z = "6", WH = "640x400", D = "1.5"] = process.argv.slice(2);
const [W, H] = WH.split("x").map(Number);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/opt/pw-browsers/chromium", headless: true, protocolTimeout: 600000, args: ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", `--window-size=${W},${H}`] });
const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: Number(D) });
page.on("pageerror", (e) => console.log("ERROR", e.message));
await page.evaluateOnNewDocument(() => {
  // A canvas given a size is emptied; if nothing is drawn on it before the browser next shows the page, it shows black.
  window.__empty = 0;
  let bare = false;
  for (const k of ["width", "height"]) {
    const d = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, k);
    Object.defineProperty(HTMLCanvasElement.prototype, k, { ...d, set(v) { if (this.dataset.engine) bare = true; d.set.call(this, v); } });
  }
  for (const k of ["drawArrays", "drawElements"]) {
    const f = WebGL2RenderingContext.prototype[k];
    WebGL2RenderingContext.prototype[k] = function (...a) {
      if (this.canvas.dataset?.engine && !this.getParameter(this.DRAW_FRAMEBUFFER_BINDING)) (bare = false), (window.__drew = true);
      return f.apply(this, a);
    };
  }
  window.__shown = () => { if (bare) window.__empty++; bare = false; };
  const real = window.requestAnimationFrame.bind(window);
  let list = [];
  let id = 1;
  let now = 0;
  const T = (window.__t = { gap: 16.7, log: [], on: false, n: 0, P0: 0, P1: 0, len: 1 });
  performance.now = () => now;
  let px = new Uint8Array(4);
  window.requestAnimationFrame = (f) => (list.push([id, f]), id++);
  window.cancelAnimationFrame = (i) => (list = list.filter((l) => l[0] !== i));
  const tick = () => {
    real(tick);
    window.__shown();
    now += typeof T.gap === "function" ? T.gap(T.n) : T.gap;
    const run = list;
    list = [];
    for (const [, f] of run) f(now);
    if (!T.on) return;
    const cv = document.querySelector("canvas[data-engine]") || document.querySelector("canvas");
    if (!cv) return;
    // (Its own pixels, as they stand now: that is what the browser is about to show. Copying the
    // canvas on to another one hands back the last picture instead, and never sees an empty one.)
    const gl = cv.getContext("webgl2");
    const was = gl.getParameter(gl.READ_FRAMEBUFFER_BINDING);
    if (px.length !== cv.width * cv.height * 4) px = new Uint8Array(cv.width * cv.height * 4);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
    gl.readPixels(0, 0, cv.width, cv.height, gl.RGBA, gl.UNSIGNED_BYTE, px);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, was);
    const d = px;
    const step = 4 * 37;
    let n = 0;
    let s = 0;
    let top = 0;
    for (let i = 0; i < d.length; i += step) {
      n++;
      const l = d[i] * 0.21 + d[i + 1] * 0.72 + d[i + 2] * 0.07;
      s += l;
      if (l > top) top = l;
    }
    T.log.push([+(window.__story?.state().Ps ?? 0).toFixed(3), +(s / n).toFixed(2), Math.round(top), cv.width, cv.height]);
    T.n++;
  };
  real(tick);
});
await page.goto(`${B}/story/`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story, { timeout: 180000, polling: 300 });
const look = (log, name) => {
  if (process.env.DUMP) for (let i = 1; i < log.length; i++) if (log[i][3] !== log[i - 1][3]) console.log("   size changed:", JSON.stringify(log.slice(Math.max(0, i - 2), i + 3)));
  const bad = [];
  for (let i = 1; i < log.length - 1; i++) {
    const [P, m, top] = log[i];
    const a = log[i - 1][1];
    const b = log[i + 1][1];
    if ((top <= 6 && Math.min(a, b) > 1) || (m < 0.55 * Math.min(a, b) && Math.min(a, b) > 3)) bad.push(`${P} (${a} | ${m} | ${b})`);
  }
  const sizes = log.reduce((s, l) => (s.at(-1)?.[0] === `${l[3]}x${l[4]}` ? (s.at(-1)[1]++, s) : [...s, [`${l[3]}x${l[4]}`, 1]]), []);
  console.log(`${name}: ${log.length} frames, ${bad.length} black${bad.length ? `: ${bad.slice(0, 12).join(", ")}` : ""}`);
  if (process.env.DUMP) console.log(`   mean light ${log.filter((_, i) => i % 20 === 0).map((l) => l[1]).join(" ")}`);
  console.log(`   canvas ${sizes.map((s) => `${s[0]} (${s[1]})`).join(" → ")}`);
};
await page.evaluate(() => void (window.__empty = 0));
// 1. behind the door
const only = process.env.ONLY;
const grab = async (name, frames, gap) => {
  if (only && !name.includes(only)) return;
  await page.evaluate((g) => {
    window.__t.log = [];
    window.__t.n = 0;
    window.__t.gap = new Function("n", `return ${g}`);
    window.__t.on = true;
  }, gap);
  await page.waitForFunction((n) => window.__t.log.length >= n, { timeout: 500000, polling: 200 }, frames);
  look(await page.evaluate(() => ((window.__t.on = false), window.__t.log)), name);
};
await grab("behind the door", 60, "26");
// 2. in the film, while the picture is drawn at one size after another (as it is when the machine slows)
await page.evaluate(() => [...document.querySelectorAll("button")].find((b) => /silence/i.test(b.textContent))?.click());
for (const [P, name] of [[A, "drawn at other sizes"], [Z, "drawn at other sizes, further on"]]) {
  if (only && !name.includes(only)) continue;
  await page.evaluate((P) => {
    window.__story.jump(P);
    const to = window.__story.world.post;
    const sizes = [1, 0.84, 0.72, 0.6, 0.9];
    window.__sizes = setInterval(() => to.setScale(sizes[(window.__k = (window.__k ?? 0) + 1) % 5]), 400);
  }, Number(P));
  await grab(name, 90, "n % 40 < 20 ? 16.7 : 30");
  await page.evaluate(() => (clearInterval(window.__sizes), window.__story.world.post.setScale(1)));
}
// 3. the window given another size, again and again, as it is when an edge of it is dragged
if (!only || "the window resized".includes(only)) {
  await page.evaluate((P) => window.__story.jump(P), Number(A));
  await page.evaluate(() => ((window.__t.log = []), (window.__t.n = 0), (window.__t.gap = 16.7), (window.__t.on = true)));
  for (let i = 0; i < 10; i++) {
    await page.setViewport({ width: W - i * 14, height: H - (i % 3) * 20, deviceScaleFactor: Number(D) });
    await new Promise((r) => setTimeout(r, 700));
  }
  look(await page.evaluate(() => ((window.__t.on = false), window.__t.log)), "the window resized");
}
const empty = await page.evaluate(() => window.__empty);
console.log(`shown empty after a change of size: ${empty}`);
await browser.close();
