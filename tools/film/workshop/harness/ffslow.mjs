// What keeps Firefox from drawing in the first seconds: each frame's time, what was handed over by then, and how long the calls themselves took.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , base = "http://127.0.0.1:3151", query = "set=full&codec=h264", loads = "5", prefs = "{}"] = process.argv;
const b = await puppeteer.launch({ browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true, extraPrefsFirefox: JSON.parse(prefs), defaultViewport: { width: 1440, height: 810 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 100000);
const p = await b.newPage();
await p.evaluateOnNewDocument(() => {
  const L = (window.__L = []), T = (window.__T = { video: 0, ms: 0, calls: {} });
  const G = WebGL2RenderingContext.prototype;
  for (const k of ["texImage2D", "readPixels", "getProgramParameter", "getShaderParameter", "linkProgram", "clientWaitSync", "getSyncParameter", "finish", "texSubImage2D", "getUniformLocation"]) {
    const was = G[k];
    G[k] = function (...a) {
      const t = performance.now();
      const r = was.apply(this, a);
      const d = performance.now() - t;
      const c = (T.calls[k] ??= [0, 0]);
      c[0]++; c[1] += d;
      if (k === "texImage2D" && a.some((x) => x instanceof VideoFrame)) { T.video++; T.ms += d; }
      return r;
    };
  }
  const f = (t) => { L.push([t, T.video, window.__story?.frames() ?? 0]); requestAnimationFrame(f); };
  requestAnimationFrame(f);
});
for (let k = 0; k < +loads; k++) {
  const P = ["7.49", "2.06", "15.38"][k % 3];
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&${query}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.fading && Math.abs(s.shown - s.wanted) < 0.1; }, { timeout: 25000, polling: 60 }).catch(() => console.log("not there"));
  console.log(k, P, await p.evaluate(() => {
    const L = window.__L, T = window.__T;
    const gaps = L.slice(1).map((l, i) => [l[0] - L[i][0], L[i][0], L[i][1], l[1], l[2]]).filter((g) => g[0] > 120);
    const s = window.__story?.state();
    return `there after ${L.at(-1)[0].toFixed(0)} ms (${s?.codec}, ${s?.canvas}); ${T.video} pictures, ${(T.ms / T.video).toFixed(1)} ms each in the call; frames that took long: ${gaps.map((g) => `${g[0].toFixed(0)} at ${g[1].toFixed(0)} (pictures ${g[2]} to ${g[3]}, frame ${g[4]})`).join(", ")}; calls: ${Object.entries(T.calls).filter(([, c]) => c[1] > 20).map(([k, c]) => `${k} ${c[0]}x ${c[1].toFixed(0)} ms`).join(", ")}`;
  }));
}
clearTimeout(enough);
await b.close();
process.exit(0);
