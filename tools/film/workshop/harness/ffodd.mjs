// The odd one out: many loads in Firefox, two streams in turn; the look that isn't like the others is kept as a picture, with what the player knew.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { writeFileSync } from "node:fs";
const [, , base = "http://127.0.0.1:3151", secs = "100"] = process.argv;
const t0 = Date.now();
const b = await puppeteer.launch({ browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true, defaultViewport: { width: 1440, height: 810 } });
const p = await b.newPage();
p.on("pageerror", (e) => console.log("PAGE ERROR", e.message, e.stack?.slice(0, 300)));
p.on("console", (m) => /error|warn/.test(m.type()) && console.log("console", m.type(), m.text().slice(0, 300)));
const first = {};
let n = 0, odd = 0;
for (let k = 0; Date.now() - t0 < +secs * 1000; k++) {
  const codec = k % 6 < 3 ? "av1" : "h264";
  const P = ["2.06", "7.49", "15.38"][k % 3];
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=full&codec=${codec}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.draft && !s.fading && Math.abs(s.shown - s.wanted) < 0.1 && window.__story.frames() > 20; }, { timeout: 7000, polling: 60 }).catch(async () => {
    const two = () => p.evaluate(async () => {
      const S = window.__story, q = S.player;
      const raf = await Promise.race([new Promise((r) => requestAnimationFrame(() => r("runs"))), new Promise((r) => setTimeout(() => r("doesn't come"), 1500))]);
      const reel = Object.values(q).filter((v) => v && typeof v === "object" && "inside" in v).map((r) => ({ inside: [...r.inside].slice(0, 16), landing: r.landing.size, run: r.run, strikes: r.strikes, mute: r.mute, flushing: r.flushing, epoch: r.epoch, queueSize: r.dec?.decodeQueueSize, state: r.dec?.state, held: [...r.held.keys()].slice(0, 3).concat([...r.held.keys()].slice(-3)), x: r.x, out: r.out }));
      const s = S.state();
      return JSON.stringify({ frames: S.frames(), raf, visible: document.visibilityState, focus: document.hasFocus(), shown: s.shown, kind: s.kind, wanted: s.wanted, reel });
    });
    console.log("not there:", await two());
    await new Promise((r) => setTimeout(r, 1500));
    console.log("a little later:", await two());
  });
  await new Promise((r) => setTimeout(r, 900));
  const s = await p.evaluate(() => {
    const { player } = window.__story;
    const [W, H] = [player.context.canvas.width, player.context.canvas.height];
    const px = player.read(0, 0, W, H);
    const out = [];
    for (let j = 0; j < 18; j++) for (let i = 0; i < 32; i++) {
      let v = 0, n = 0;
      for (let y = Math.round((j * H) / 18); y < Math.round(((j + 1) * H) / 18); y += 3) for (let x = Math.round((i * W) / 32); x < Math.round(((i + 1) * W) / 32); x += 3, n++) v += px[(y * W + x) * 4 + 1];
      out.push(v / n);
    }
    window.__px = [px, W, H];
    return { out, s: window.__story.state() };
  });
  n++;
  const key = codec + P;
  first[key] ??= s.out;
  const d = s.out.map((v, i) => Math.abs(v - first[key][i]));
  const most = Math.max(...d);
  if (most > 1.5) {
    odd++;
    console.log(`${key} (load ${k}): off by ${most.toFixed(1)} at field ${d.indexOf(most) % 32}, ${Math.floor(d.indexOf(most) / 32)}, ${(d.reduce((a, c) => a + c, 0) / d.length).toFixed(2)} on average`, JSON.stringify(s.s).slice(0, 700));
    const data = await p.evaluate(() => { const [px, W, H] = window.__px; const c = document.createElement("canvas"); c.width = W; c.height = H; c.getContext("2d").putImageData(new ImageData(new Uint8ClampedArray(px.buffer), W, H), 0, 0); return c.toDataURL("image/png").split(",")[1]; });
    writeFileSync(`C:/Nerodyn/story-film/player/shots/odd-${odd}.png`, Buffer.from(data, "base64"));
  }
}
console.log(`${n} loads, ${odd} odd`);
await b.close();
process.exit(0);
