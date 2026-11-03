// The home page without WebGL, and a link straight to Work: the intro still
// finishes, no errors, and the Work covers load (p1-load made them lazy and
// loads them on the stage's arrival or at intro:run).
// usage: node tools/qa/nowebgl.mjs <base>
// Prints one line per case (no WebGL at /, then the GPU at /#work and at /);
// read them: it does not exit nonzero.
import puppeteer from "file:///C:/Nerodyn/baybymaybe/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";

const base = process.argv[2];
const chrome = "C:/Program Files/Google/Chrome/Application/chrome.exe";

async function check(label, args, path) {
  const browser = await puppeteer.launch({ executablePath: chrome, headless: true, args: ["--no-sandbox", ...args] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 160)); });
  const t0 = Date.now();
  await page.goto(base + path, { waitUntil: "load", timeout: 120000 });
  const done = await page.waitForFunction(() => document.documentElement.dataset.intro === "done", { timeout: 60000 }).then(() => true).catch(() => false);
  const tDone = Date.now() - t0;
  // covers: wait up to 15 s for all three to be complete with pixels
  const covers = await page.waitForFunction(() => {
    const imgs = [...document.querySelectorAll(".work-media img")];
    return imgs.length > 0 && imgs.every((i) => i.complete && i.naturalWidth > 0) ? imgs.map((i) => `${i.loading}:${i.naturalWidth}`).join(" ") : false;
  }, { timeout: 15000 }).then((h) => h.jsonValue()).catch(async () => "NOT LOADED: " + (await page.evaluate(() => [...document.querySelectorAll(".work-media img")].map((i) => `${i.loading}:${i.complete}:${i.naturalWidth}`).join(" "))));
  const gl = await page.evaluate(() => !!document.querySelector("canvas"));
  console.log(`${label} ${path}: intro done ${done} (${tDone} ms), canvas ${gl}, covers ${covers}, errors ${errs.length ? errs.join(" | ") : "none"}`);
  await browser.close();
}

await check("no-webgl", ["--disable-webgl", "--disable-3d-apis"], "/");
await check("gpu", ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], "/#work");
await check("gpu", ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], "/");
