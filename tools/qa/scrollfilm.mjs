// The home film IN MOTION: a real wheel scroll from one film time to another,
// recorded with a CDP screencast (springs, reveals and lens alive), plus the
// frame gaps and the film time of every frame. Judge transitions from these,
// never only from frozen stills.
//
// usage: [DPR=1.5] node tools/qa/scrollfilm.mjs <base> <outDir> <fromF> <toF> [screens per second=0.55] [W=1440] [H=900] [every nth frame=1]
// then:  python tools/qa/sheet.py sheet.png 6 400 <outDir>/*.jpg
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import fs from "node:fs";
import path from "node:path";

const [, , base, outDir, from, to, speed = "0.55", W = "1440", H = "900", nth = "1"] = process.argv;
if (!to) throw new Error("usage: scrollfilm.mjs <base> <outDir> <fromF> <toF> [screens/s] [W] [H] [nth]");
fs.mkdirSync(outDir, { recursive: true });
const browser = await puppeteer.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
  args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${W},${H}`],
  defaultViewport: { width: +W, height: +H, deviceScaleFactor: +(process.env.DPR || 1), isMobile: +W < 600, hasTouch: +W < 600 },
});
try {
  const page = await browser.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message.slice(0, 300)));
  await page.goto(`${base}/?at=${from}`, { waitUntil: "load", timeout: 60000 });
  await page.waitForFunction(() => document.documentElement.dataset.intro === "done" && window.__nd, { timeout: 40000 });
  await page.waitForFunction(() => document.documentElement.dataset.lens === "1", { timeout: 25000 }).catch(() => errs.push("lens never ready"));
  await page.evaluate((f) => window.__nd.jump(f), +from);
  await new Promise((r) => setTimeout(r, 1200));
  await page.evaluate(() => {
    const log = (window.__log = []);
    let last = performance.now();
    const tick = (t) => {
      log.push([Date.now(), t - last, window.__nd.sceneState.S, (window.__cv ??= document.querySelector("#stage canvas"))?.width]);
      last = t;
      window.__raf = requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
  const cdp = await page.createCDPSession();
  const shots = [];
  cdp.on("Page.screencastFrame", (e) => {
    shots.push({ t: e.metadata.timestamp * 1000, data: e.data });
    cdp.send("Page.screencastFrameAck", { sessionId: e.sessionId }).catch(() => {});
  });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 80, maxWidth: +W, maxHeight: +H, everyNthFrame: +nth });
  await page.mouse.move(+W * 0.6, +H * 0.5);
  const [y0, y1] = await page.evaluate((a, b) => [a, b].map((f) => window.__nd.pageS(f) * window.innerHeight), +from, +to);
  const step = 50; // ms between wheel ticks
  const px = (+speed * +H * step) / 1000;
  for (let y = y0; y < y1; y += px) {
    await page.mouse.wheel({ deltaY: px });
    await new Promise((r) => setTimeout(r, step));
  }
  await new Promise((r) => setTimeout(r, 700));
  await cdp.send("Page.stopScreencast");
  const log = await page.evaluate(() => (cancelAnimationFrame(window.__raf), window.__log));
  const at = (t) => log.reduce((a, b) => (Math.abs(b[0] - t) < Math.abs(a[0] - t) ? b : a));
  shots.forEach((s, i) => fs.writeFileSync(path.join(outDir, `${String(i).padStart(4, "0")}_F${at(s.t)[2].toFixed(2)}.jpg`), Buffer.from(s.data, "base64")));
  const gaps = log.slice(2).map((l) => l[1]).sort((a, b) => a - b);
  const q = (p) => gaps[Math.floor(gaps.length * p)]?.toFixed(1);
  console.log(`${shots.length} shots, ${gaps.length} frames: median ${q(0.5)} ms, p95 ${q(0.95)}, p99 ${q(0.99)}, worst ${gaps.at(-1).toFixed(0)}`);
  console.log("over 34 ms:", log.slice(2).filter((l) => l[1] > 34).map((l) => `F${l[2].toFixed(2)}:${l[1].toFixed(0)}`).join(" ") || "none");
  const sizes = log.filter((l, i) => i && l[3] !== log[i - 1][3]).map((l) => `F${l[2].toFixed(2)}:${l[3]}px`);
  console.log("canvas resized:", sizes.join(" ") || "never", `(${log[0][3]}px at the start)`);
  console.log("errors:", errs.length ? [...new Set(errs)].join("\n") : "none");
} finally {
  await browser.close();
}
