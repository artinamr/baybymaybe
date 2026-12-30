// The numbered film in Firefox: is the picture on the screen the one the player says it is? Leaps, and loads.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , base = "http://127.0.0.1:3146", codec = "h264", loads = "8", leaps = "12"] = process.argv;
const b = await puppeteer.launch({ browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true, defaultViewport: { width: 1440, height: 810 } });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 110000);
const p = await b.newPage();
let bad = 0, n = 0;
const look = () => p.evaluate(async () => {
  const S = window.__story, q = S.player;
  const number = () => {
    const [W, H] = S.reel.doc.size, c = q.context, cv = c.canvas;
    const at = (i) => { const [x, y] = q.place((656 + 40 * i) / W, 44 / H); const px = new Uint8Array(4); c.readPixels(Math.round(x), cv.height - 1 - Math.round(y), 1, 1, c.RGBA, c.UNSIGNED_BYTE, px); return (px[0] + px[1] + px[2]) / 3; };
    const lit = at(0), dark = at(15);
    if (lit < 110 || lit - dark < 70) return -1;
    let n = 0, b = 0;
    for (let i = 1; i < 15; i++) { b ^= at(i) > (lit + dark) / 2 ? 1 : 0; n = (n << 1) | b; }
    return n;
  };
  const seen = await new Promise((r) => { q.probe = () => { q.probe = null; r([number(), S.state()]); }; });
  const s = seen[1];
  return { n: seen[0], shown: s.shown, wanted: s.wanted, kind: s.kind, codec: s.codec };
});
const there = () => p.waitForFunction(() => { const s = window.__story?.state(); return s && s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 0.1 && window.__story.frames() > 20; }, { timeout: 20000, polling: 40 }).then(() => true, () => false);
const check = async (what) => {
  const ok = await there();
  const s = await look();
  n++;
  if (!ok || Math.abs(s.n - s.shown) > 1) { bad++; console.log(`${what}: on the screen ${s.n}, it says ${s.shown.toFixed(2)}, wanted ${s.wanted.toFixed(2)} (${s.kind}, ${s.codec})${ok ? "" : ", never settled"}`); }
};
for (let k = 0; k < +loads; k++) {
  const P = (0.4 + ((k * 7.77) % 28)).toFixed(3);
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=full&codec=${codec}&k=${k}`, { waitUntil: "domcontentloaded" });
  await check(`load ${k} at ${P}`);
}
for (let k = 0; k < +leaps; k++) {
  const P = 0.4 + ((k * 11.13) % 28);
  await p.evaluate((P) => window.__story.jump(P), P);
  await new Promise((r) => setTimeout(r, 250));
  await check(`leap ${k} to ${P.toFixed(2)}`);
}
console.log(`${n} looks, ${bad} wrong`);
clearTimeout(enough);
await b.close();
process.exit(0);
