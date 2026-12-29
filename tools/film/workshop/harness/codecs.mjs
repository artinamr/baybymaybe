// node codecs.mjs <base> "P,P" [w,h] [codec,codec..] : the same places of the film in each of its streams, as pixels on the page (shots/codec-<name>-<P>.png), and what the player says of them
import { open, sleep } from "./chrome.mjs";
const base = process.argv[2];
const Ps = process.argv[3].split(",").map(Number);
const [w, h] = (process.argv[4] || "1440,810").split(",").map(Number);
const names = (process.argv[5] || "h264,hevc,av1").split(",");
const { b, p } = await open({ w, h, dpr: 1 });
p.on("pageerror", (e) => console.log("ERROR", String(e)));
p.on("console", (c) => ["error", "warning"].includes(c.type()) && console.log(c.type(), c.text()));
for (const c of names) {
  await p.goto(`${base}/story/?at=${Ps[0]}&freeze=1&hud=0&set=full&codec=${c}`);
  await p.waitForFunction("window.__story || document.documentElement.dataset.st === 'nofilm'", { timeout: 60000 });
  for (const P of Ps) {
    await p.evaluate((P) => window.__story?.jump(P), P);
    for (let i = 0; i < 100; i++) {
      await sleep(100);
      const s = await p.evaluate(() => window.__story?.state());
      if (s && s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 0.51) break;
    }
    await sleep(700);
    const s = await p.evaluate(() => window.__story?.state());
    console.log(`${c} at ${P}: ${s.codec}${s.hard ? " (card)" : ""} ${s.kind}, picture ${s.shown?.toFixed(2)} of ${s.wanted?.toFixed(2)}, decodes ${s.fps?.toFixed(0)} a second, ${s.errors} errors, ${s.memory?.textures} MB`);
    await p.screenshot({ path: `C:/Nerodyn/story-film/player/shots/codec-${c}-${P}.png` });
  }
}
await b.close();
