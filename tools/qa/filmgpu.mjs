// GPU time per pass along the home film (timer queries, ?perf=1), in one page
// load: jump to each film time, let it run, read the medians. About 2 s a
// point (perfab.mjs reloads the page for each and compares two variants).
//
// usage: node tools/qa/filmgpu.mjs <base> "F,F,..." [dpr=1.5] [W=1440] [H=900]
// (Needs window.__nd: a development build, or the `at` parameter it passes.)
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";

const [, , base, list, dpr = "1.5", W = "1440", H = "900"] = process.argv;
if (!list) throw new Error('usage: filmgpu.mjs <base> "F,F,..." [dpr] [W] [H]');
const times = list.split(",").map(Number);
const browser = await puppeteer.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: true,
  args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", `--window-size=${W},${H}`],
  defaultViewport: { width: +W, height: +H, deviceScaleFactor: +dpr, isMobile: +W < 600, hasTouch: +W < 600 },
});
try {
  const page = await browser.newPage();
  await page.goto(`${base}/?at=${times[0]}&perf=1`, { waitUntil: "load", timeout: 60000 });
  await page.waitForFunction(() => document.documentElement.dataset.intro === "done" && window.__nd && window.__perf, { timeout: 40000 });
  await page.waitForFunction(() => document.documentElement.dataset.lens === "1", { timeout: 25000 }).catch(() => console.log("(lens never ready)"));
  for (const F of times) {
    await page.evaluate((f) => window.__nd.jump(f), F);
    await new Promise((r) => setTimeout(r, 700));
    const r = await page.evaluate(async () => {
      window.__perf.gpu = {};
      let n = 0;
      const t0 = performance.now();
      while (performance.now() - t0 < 1000) {
        await new Promise(requestAnimationFrame);
        n++;
      }
      const out = {};
      let sum = 0;
      for (const [k, a] of Object.entries(window.__perf.gpu ?? {})) sum += out[k] = a.sum / Math.max(1, a.n);
      return { out, sum, fps: (n * 1000) / (performance.now() - t0), S: window.__nd.sceneState.S, px: document.querySelector("#stage canvas")?.width };
    });
    console.log(`F${F.toFixed(2)} (${r.S.toFixed(2)}) ${r.sum.toFixed(1).padStart(5)} ms  ${r.fps.toFixed(0)} fps  ${r.px}px  ` + Object.entries(r.out).map(([k, v]) => `${k} ${v.toFixed(1)}`).join("  "));
  }
} finally {
  await browser.close();
}
