// How quick Firefox without a window is with next to nothing to draw: one WebGL canvas as large as the film's, cleared each frame.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const b = await puppeteer.launch({ browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true, defaultViewport: { width: 1440, height: 810, deviceScaleFactor: 1 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 60000);
const p = await b.newPage();
await p.goto("http://127.0.0.1:3147/story/film.json");
for (const [w, h] of [[64, 64], [1440, 810]])
  console.log(w, h, await p.evaluate(async (w, h) => {
    document.body.replaceChildren();
    const c = document.createElement("canvas");
    c.width = w; c.height = h; c.style.cssText = `position:fixed;left:0;top:0;width:${w}px;height:${h}px`;
    document.body.append(c);
    const gl = c.getContext("webgl2", { alpha: false, antialias: false });
    const L = [];
    await new Promise((done) => {
      let n = 0;
      const f = (t) => { L.push(t); gl.clearColor((n % 60) / 60, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); if (++n < 240) requestAnimationFrame(f); else done(); };
      requestAnimationFrame(f);
    });
    const g = L.slice(1).map((t, i) => t - L[i]).sort((a, b) => a - b);
    return `gaps median ${g[g.length >> 1].toFixed(1)}, p95 ${g[Math.floor(g.length * 0.95)].toFixed(1)}`;
  }, w, h));
clearTimeout(enough);
await b.close();
process.exit(0);
