// Is the sound there again once the film was made anew (all of it broke while nobody looked)? An ear at the loudspeaker.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const base = process.argv[2] || "http://127.0.0.1:3147";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--no-sandbox", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1440,810"], defaultViewport: { width: 1440, height: 810 } });
const front = await b.newPage();
const page = await b.newPage();
const errs = [];
page.on("pageerror", (e) => errs.push(e.message));
await page.evaluateOnNewDocument(() => {
  const plug = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (to, ...rest) {
    if (to instanceof AudioDestinationNode) {
      const ear = (window.__ear ??= this.context.createAnalyser());
      if (ear.context === this.context) plug.call(this, ear);
      window.__plugs = (window.__plugs ?? 0) + 1;
    }
    return plug.call(this, to, ...rest);
  };
  Object.defineProperty(navigator, "audioSession", { value: { type: "auto" }, configurable: true });
});
await page.bringToFront();
await page.goto(`${base}/story/`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story, { timeout: 60000 });
await sleep(1500);
const buttons = await page.$$(".st-door-go button, .st-door button");
console.log("buttons", await Promise.all(buttons.map((h) => h.evaluate((e) => e.textContent.trim()))));
await buttons[0].click();
const loud = () =>
  page.evaluate(async () => {
    const ear = window.__ear;
    if (!ear) return null;
    const v = new Float32Array(ear.fftSize);
    let sum = 0, n = 0;
    const till = performance.now() + 3000;
    while (performance.now() < till) {
      ear.getFloatTimeDomainData(v);
      for (const x of v) sum += x * x;
      n += v.length;
      await new Promise((r) => setTimeout(r, 40));
    }
    return { rms: +(Math.sqrt(sum / n) * 1000).toFixed(2), ctx: ear.context.state, plugs: window.__plugs, sound: window.__story?.state().sound, session: navigator.audioSession.type, P: +window.__story?.state().Ps.toFixed(2), codec: window.__story?.state().codec };
  });
await sleep(9000);
await page.evaluate(() => window.__story.jump(9.2));
await sleep(2500);
console.log("before", JSON.stringify(await loud()));
await front.bringToFront();
await sleep(1500);
console.log("hidden", await page.evaluate(() => document.visibilityState), JSON.stringify(await page.evaluate(() => window.__ear.context.state)));
await page.evaluate(() => window.__story.player.fall(new Error("broken on purpose")));
await sleep(4000);
await page.bringToFront();
await page.waitForFunction(() => window.__story, { timeout: 30000 });
await sleep(2500);
console.log("after", JSON.stringify(await loud()));
console.log("errors", errs);
await b.close();
