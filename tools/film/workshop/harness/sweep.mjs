// node sweep.mjs <query> <P,P,...> [mx,my] : stills at each P
import { open, sleep } from "./chrome.mjs";
const q = process.argv[2] || "";
const Ps = (process.argv[3] || "1.7").split(",").map(Number);
const m = process.argv[4] ? process.argv[4].split(",").map(Number) : null;
const [w, h, dpr] = (process.argv[5] || "1920,1080,1").split(",").map(Number);
const tag = process.argv[6] || "s";
const { b, p } = await open({ w, h, dpr });
await p.goto(`http://127.0.0.1:3141/?at=${Ps[0]}${q ? "&" + q : ""}`);
await p.waitForFunction("window.READY || window.FAILED", { timeout: 60000 });
if (m) await p.mouse.move(m[0] * w, m[1] * h);
for (const P of Ps) {
  await p.evaluate((P) => window.__story.jump(P), P);
  const t0 = Date.now();
  let s;
  for (;;) {
    await sleep(60);
    s = await p.evaluate(() => window.__story.state());
    if ((s.kind === "film" && Math.abs(s.shown - s.wanted) < 1 && !s.fading) || s.kind === "tape" || Date.now() - t0 > 8000) break;
  }
  await sleep(700);
  await p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/${tag}-${P}.png` });
  console.log(P, "sharp after", Date.now() - t0 - 700, "ms", s.kind, s.shown.toFixed(1), s.wanted.toFixed(1), "canvas", s.canvas.join("x"), "cost", s.cost.toFixed(1));
}
await b.close();
