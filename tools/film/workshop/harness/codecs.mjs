// The same places in Chrome from two streams of one film: how far apart are their colours?
import { open, sleep } from "./chrome.mjs";
const [, , base = "http://127.0.0.1:3151", a = "h264", b2 = "av1", places = "2.06,7.49,15.38"] = process.argv;
const { b, p } = await open({ w: 1440, h: 810 });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 90000);
const look = async (codec, P) => {
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=full&codec=${codec}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.draft && !s.fading && Math.abs(s.shown - s.wanted) < 0.1 && window.__story.frames() > 20; }, { timeout: 40000, polling: 60 }).catch(() => console.log("not there"));
  await sleep(900);
  return p.evaluate(() => {
    const { player } = window.__story;
    const [W, H] = [player.context.canvas.width, player.context.canvas.height];
    const px = player.read(0, 0, W, H);
    const out = [];
    for (let j = 0; j < 18; j++) for (let i = 0; i < 32; i++) {
      const s = [0, 0, 0]; let n = 0;
      for (let y = Math.round((j * H) / 18); y < Math.round(((j + 1) * H) / 18); y += 3) for (let x = Math.round((i * W) / 32); x < Math.round(((i + 1) * W) / 32); x += 3, n++) for (let k = 0; k < 3; k++) s[k] += px[(y * W + x) * 4 + k];
      out.push(s.map((v) => v / n));
    }
    return { out, codec: window.__story.state().codec, shown: window.__story.state().shown };
  });
};
for (const P of places.split(",")) {
  const [x, y] = [await look(a, P), await look(b2, P)];
  const d = x.out.map((v, i) => v.map((c, k) => y.out[i][k] - c));
  const mean = [0, 1, 2].map((k) => d.reduce((s, v) => s + v[k], 0) / d.length);
  const most = Math.max(...d.flat().map(Math.abs));
  const at = d.findIndex((v) => v.some((c) => Math.abs(c) === most));
  console.log(`P ${P}: ${y.codec} (picture ${y.shown}) against ${x.codec} (${x.shown}): red, green, blue ${mean.map((v) => v.toFixed(2)).join(", ")} in the mean; at most ${most.toFixed(1)} (${y.out[at].map((v) => v.toFixed(0))} for ${x.out[at].map((v) => v.toFixed(0))})`);
}
clearTimeout(enough);
await b.close();
process.exit(0);
