// The story film on a machine with a graphics card: how long each part of a
// frame takes, how it plays in real time, whether any frame is shown black,
// and what it looks like there. (Run by .github/workflows/story-gpu.yml on
// GitHub's Macs and Windows machines; run it on your own with CHROME set.)
//
//   node tools/qa/story-gpu.mjs http://localhost:3300 out-dir [WxH] [dpr]
import fs from "node:fs";
import puppeteer from "puppeteer-core";
const [B = "http://localhost:3300", OUT = "gpu", WH = "1536x864", D = "1.25"] = process.argv.slice(2);
const [W, H] = WH.split("x").map(Number);
fs.mkdirSync(OUT, { recursive: true });
const FLAGS = (process.env.FLAGS ?? "").split(" ").filter(Boolean);
const only = process.env.ONLY ?? "";
const browser = await puppeteer.launch({ executablePath: process.env.CHROME, headless: process.env.HEADFUL ? false : true, protocolTimeout: 900000, args: ["--no-sandbox", "--ignore-gpu-blocklist", "--enable-gpu", "--enable-webgl-developer-extensions", "--enable-webgl-draft-extensions", `--window-size=${W},${H}`, ...FLAGS] });
const say = (...a) => console.log(...a);
const errors = [];
async function open(query) {
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H, deviceScaleFactor: Number(D) });
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => /error|warn/.test(m.type()) && errors.push(m.text().slice(0, 300)));
  await page.goto(`${B}/story/${query}`, { waitUntil: "domcontentloaded" });
  const t = Date.now();
  await page.waitForFunction(() => window.__story, { timeout: 400000, polling: 100 });
  return { page, ready: Date.now() - t };
}

/* 1. the card, and what each moment costs there */
{
  const { page, ready } = await open("?at=2&freeze=1&perf=1");
  say("card:", await page.evaluate(() => {
    const gl = document.querySelector("canvas[data-engine]").getContext("webgl2");
    const e = gl.getExtension("WEBGL_debug_renderer_info");
    return `${e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)} | timer ${!!gl.getExtension("EXT_disjoint_timer_query_webgl2")}`;
  }));
  say("film ready after", ready, "ms");
  if (!only || only.includes("cost")) {
    say("\nP      ms/frame   update  | by pass (ms)");
    for (const P of [0.4, 2.3, 3.5, 6.0, 7.0, 8.34, 10.2, 12.56, 14.4, 15.8, 16.2, 16.7, 17.7, 19.0, 20.5, 21.4, 22.6, 25.0, 26.9, 27.7]) {
      const r = await page.evaluate(async (P) => {
        const s = window.__story;
        const w = s.world;
        const gl = document.querySelector("canvas[data-engine]").getContext("webgl2");
        const px = new Uint8Array(4);
        const done = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        const f = { dt: 1 / 60, time: 10, P, pointer: { x: 0, y: 0, has: false } };
        for (let i = 0; i < 4; i++) { w.update({ ...f, time: 10 + i / 60 }); w.render(10); }
        done();
        const N = 24;
        let t = performance.now();
        for (let i = 0; i < N; i++) { w.update({ ...f, time: 10 + i / 60 }); w.render(10 + i / 60); }
        done();
        const all = (performance.now() - t) / N;
        t = performance.now();
        for (let i = 0; i < N; i++) w.update({ ...f, time: 10 + i / 60 });
        const upd = (performance.now() - t) / N;
        // Each pass alone, by timer where the card has one.
        const g = (window.__perf ??= {}).gpu;
        let by = null;
        if (g) {
          for (const k in g) delete g[k];
          for (let i = 0; i < 12; i++) { w.render(10); await new Promise(requestAnimationFrame); }
          await new Promise((r) => setTimeout(r, 120));
          w.post.timer?.poll();
          by = Object.fromEntries(Object.entries(g).map(([k, v]) => [k, +(v.sum / v.n).toFixed(2)]));
        }
        return { all: +all.toFixed(2), upd: +upd.toFixed(2), by };
      }, P);
      say(String(P).padEnd(6), String(r.all).padStart(7), String(r.upd).padStart(8), " |", r.by ? JSON.stringify(r.by) : "-");
    }
  }
  await page.close();
}

/* 2. in real time, as a reader has it: played from the door, every frame read back */
if (!only || only.includes("play")) {
  const { page } = await open("");
  await page.evaluate(() => {
    const cv = document.querySelector("canvas[data-engine]");
    const gl = cv.getContext("webgl2");
    const L = (window.__log = []);
    const buf = new Uint8Array(4 * 64);
    let last = performance.now();
    const tick = () => {
      requestAnimationFrame(tick);
      const now = performance.now();
      const was = gl.getParameter(gl.READ_FRAMEBUFFER_BINDING);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
      let s = 0;
      for (let i = 1; i <= 3; i++) {
        gl.readPixels(Math.floor((cv.width * i) / 4), Math.floor((cv.height * i) / 4), 8, 8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(256).subarray(0, 256));
      }
      gl.readPixels(Math.floor(cv.width * 0.6), Math.floor(cv.height * 0.3), 8, 2, gl.RGBA, gl.UNSIGNED_BYTE, buf);
      for (let i = 0; i < 64; i += 4) s += buf[i] + buf[i + 1] + buf[i + 2];
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, was);
      L.push([+(window.__story?.state().Ps ?? 0).toFixed(2), +(now - last).toFixed(1), s, cv.width]);
      last = now;
    };
    requestAnimationFrame(tick);
  });
  await new Promise((r) => setTimeout(r, 5000));
  const door = await page.evaluate(() => window.__log.splice(0));
  await page.evaluate(() => [...document.querySelectorAll("button")].find((b) => /silence/i.test(b.textContent))?.click());
  await new Promise((r) => setTimeout(r, 1500));
  const parts = [[0.4, "opening"], [2.2, "phone"], [6.0, "inbox"], [9.0, "desk"], [14.6, "the turn"], [19.0, "site"], [21.0, "3:12am"], [26.4, "six"]];
  const show = (name, log) => {
    const gaps = log.map((l) => l[1]).sort((a, b) => a - b);
    if (!gaps.length) return;
    let black = 0;
    for (let i = 1; i < log.length - 1; i++) if (log[i][2] === 0 && log[i - 1][2] > 60 && log[i + 1][2] > 60) black++;
    const w = [...new Set(log.map((l) => l[3]))];
    say(name.padEnd(10), `${log.length} frames, median ${gaps[gaps.length >> 1]} ms, 95% under ${gaps[Math.floor(gaps.length * 0.95)]}, longest ${gaps.at(-1)}, over 25 ms: ${gaps.filter((g) => g > 25).length}, black: ${black}, canvas width ${w.join(" > ")}`);
  };
  say("");
  show("the door", door);
  for (const [P, name] of parts) {
    await page.evaluate((P) => { window.__story.jump(P); }, P);
    await new Promise((r) => setTimeout(r, 400));
    await page.evaluate(() => { window.__log.length = 0; [...document.querySelectorAll("button")].find((b) => /play/i.test(b.textContent + b.ariaLabel))?.click(); });
    await new Promise((r) => setTimeout(r, name === "the turn" ? 12000 : 5000));
    show(name, await page.evaluate(() => { const l = window.__log.splice(0); [...document.querySelectorAll("button")].find((b) => /pause/i.test(b.textContent + b.ariaLabel))?.click(); return l; }));
  }
  await page.close();
}

/* 3. what it looks like there */
if (!only || only.includes("stills")) {
  const { page } = await open("?at=0.45&freeze=1");
  for (const P of [0.45, 2.3, 6.0, 8.34, 13.42, 16.2, 17.7, 20.5, 21.4, 27.72]) {
    await page.evaluate((P) => window.__story.jump(P), P);
    await new Promise((r) => setTimeout(r, 1600));
    await page.screenshot({ path: `${OUT}/${String(P).padStart(5, "0")}.jpg`, type: "jpeg", quality: 90, captureBeyondViewport: false });
  }
  await page.close();
}
say("\nerrors:", errors.length ? [...new Set(errors)].slice(0, 12) : "none");
await browser.close();
