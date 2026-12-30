// One place, opened again and again in Firefox: is it always the same picture?
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , base = "http://127.0.0.1:3151", P = "7.49", codec = "h264", times = "7"] = process.argv;
const b = await puppeteer.launch({ browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true, defaultViewport: { width: 1440, height: 810 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 105000);
const p = await b.newPage();
let first = null;
for (let k = 0; k < +times; k++) {
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=full&codec=${codec}&k=${k}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.draft && !s.fading && Math.abs(s.shown - s.wanted) < 0.1 && window.__story.frames() > 20; }, { timeout: 40000, polling: 60 }).catch(() => console.log("not there"));
  const said = [];
  for (const wait of [300, 900, 2500]) {
    await new Promise((r) => setTimeout(r, wait));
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
      const s = window.__story.state();
      return { out, s: `${s.kind} ${s.shown.toFixed(1)}/${s.wanted.toFixed(1)} fade ${s.fading} draft ${s.draft} moved ${s.moved}`, W, H };
    });
    first ??= s.out;
    const d = s.out.map((v, i) => Math.abs(v - first[i]));
    said.push(`${Math.max(...d).toFixed(1)} (${s.s})`);
  }
  console.log(k, said.join(" | "));
}
clearTimeout(enough);
await b.close();
process.exit(0);
