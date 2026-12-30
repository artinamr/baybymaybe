// What a browser's way does to grey: the depth strip's still parts, as they come (before anything is given back).
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , which = "firefox", base = "http://127.0.0.1:3151", P = "7.49", codec = "av1"] = process.argv;
const b = await puppeteer.launch(which === "firefox" ? { browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true, defaultViewport: { width: 1440, height: 810 } } : { browser: "chrome", executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"], defaultViewport: { width: 1440, height: 810 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 60000);
const p = await b.newPage();
await p.evaluateOnNewDocument(() => {
  window.__peeks = [];
  const was = WebGL2RenderingContext.prototype.readPixels;
  WebGL2RenderingContext.prototype.readPixels = function (x, y, w, h, f, t, a, ...m) {
    was.call(this, x, y, w, h, f, t, a, ...m);
    if (w >= 1200 && h > 20 && h < 60) window.__peeks.push({ x, y, w, h, a: a.slice() });
  };
});
await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=full&codec=${codec}`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.fading && Math.abs(s.shown - s.wanted) < 0.1; }, { timeout: 40000, polling: 60 }).catch(() => console.log("not there"));
await new Promise((r) => setTimeout(r, 800));
console.log(which, codec, await p.evaluate(() => window.__peeks.slice(0, 4).map(({ y, w, h, a }) => {
  let n = 0; const s = [0, 0, 0], hist = {};
  for (let i = 0; i < a.length; i += 4) {
    const [r, g, b] = [a[i], a[i + 1], a[i + 2]];
    if (g < 10 || g > 245 || Math.abs(g - r) > 4 || Math.abs(g - b) > 4) continue;
    n++; s[0] += r - g; s[1] += b - g; s[2] += g;
    const k = `${r - g},${b - g}`; hist[k] = (hist[k] ?? 0) + 1;
  }
  const top = Object.entries(hist).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k, c]) => `(${k}) ${((c / n) * 100).toFixed(0)}%`);
  return `rows ${y}..${y + h}: ${((n / (w * h)) * 100).toFixed(0)}% nearly grey, red off by ${(s[0] / n).toFixed(2)}, blue by ${(s[1] / n).toFixed(2)}; ${top.join(" ")}`;
}).join("\n")));
clearTimeout(enough);
await b.close();
process.exit(0);
