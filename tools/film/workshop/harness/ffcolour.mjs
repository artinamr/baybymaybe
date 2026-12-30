// What Firefox's decoded pictures are like (format, colours' space), and what its own way to the card makes of a violet.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const FF = "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe";
const base = process.argv[2] ?? "http://127.0.0.1:3147", P = process.argv[3] ?? "19.01", codec = process.argv[4] ?? "h264", set = process.argv[5] ?? "full";
const b = await puppeteer.launch({ browser: "firefox", executablePath: FF, headless: true, defaultViewport: { width: 1440, height: 810, deviceScaleFactor: 1 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 60000);
const p = await b.newPage();
p.on("pageerror", (e) => console.log("error", e.message));
await p.evaluateOnNewDocument(() => {
  window.__kinds = {};
  const was = WebGL2RenderingContext.prototype.texImage2D;
  WebGL2RenderingContext.prototype.texImage2D = function (...a) {
    const f = a.find((x) => x instanceof VideoFrame);
    if (f) {
      const c = f.colorSpace;
      const k = `texImage2D ${f.format} ${f.codedWidth}x${f.codedHeight} ${JSON.stringify(c.toJSON())}`;
      window.__kinds[k] = (window.__kinds[k] ?? 0) + 1;
    }
    return was.apply(this, a);
  };
  const copy = VideoFrame.prototype.copyTo;
  VideoFrame.prototype.copyTo = function (...a) {
    const k = `copyTo ${this.format} ${this.codedWidth}x${this.codedHeight} ${JSON.stringify(this.colorSpace.toJSON())}`;
    window.__kinds[k] = (window.__kinds[k] ?? 0) + 1;
    return copy.apply(this, a);
  };
});
await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=${set}&codec=${codec}`, { waitUntil: "domcontentloaded" });
await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.draft && !s.fading && Math.abs(s.shown - s.wanted) < 0.1; }, { timeout: 40000, polling: 60 }).catch(() => console.log("not there"));
await new Promise((r) => setTimeout(r, 800));
console.log(await p.evaluate(() => {
  const { player } = window.__story;
  const [W, H] = [player.context.canvas.width, player.context.canvas.height];
  const px = player.read(Math.round((18.5 / 32) * W), Math.round((10.5 / 18) * H), 8, 8);
  const g = player.context;
  const d = g.getExtension("WEBGL_debug_renderer_info");
  return JSON.stringify({ kinds: window.__kinds, violet: [...px.slice(0, 4)], codec: window.__story.state().codec, gl: g.getParameter(g.RENDERER) }, null, 1);
}));
clearTimeout(enough);
await b.close();
process.exit(0);
