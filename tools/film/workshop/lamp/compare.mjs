// node compare.mjs <base> <picture number,...> [x,y x,y ...] : the page's lamp at these places of the picture, and the same picture without it, for compare.py
import fs from "node:fs";
import zlib from "node:zlib";
import { open, sleep } from "../harness/chrome.mjs";
const [, , base, nums, ...at] = process.argv;
const places = (at.length ? at : ["0.44,0.50", "0.80,0.35", "0.20,0.75"]).map((s) => s.split(",").map(Number));
const OUT = "C:/Nerodyn/story-film/player/lamp/cmp/";
fs.mkdirSync(OUT, { recursive: true });
const { b, p } = await open({ w: 1440, h: 810, dpr: 1 });
p.on("pageerror", (e) => console.log("ERR", String(e)));
p.on("console", (c) => ["error", "warning"].includes(c.type()) && console.log(c.text()));
await p.goto(`${base}/story/?at=0&freeze=1&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
await p.addStyleTag({ content: "::-webkit-scrollbar{display:none} html{scrollbar-gutter:auto!important;scrollbar-width:none}" });
await sleep(300);
await p.evaluate(() => { const r = window.__story.reel; r.dust = () => 0; r.give = () => 0; });
for (const num of nums.split(",").map(Number)) {
  const P = await p.evaluate((n) => { const s = window.__story; s.jump(s.reel.P(n / 60)); return s.reel.P(n / 60); }, num);
  let s;
  for (let i = 0; i < 150; i++) {
    s = await p.evaluate(() => window.__story.state());
    if (s.kind === "film" && !s.fading && s.lamp && s.lamp.at >= 0 && s.lamp.ready === s.lamp.at) break;
    await sleep(100);
  }
  if (!(s.lamp?.ready === s.lamp?.at && s.lamp?.at >= 0)) { console.log(num, "no lamp here", JSON.stringify(s.lamp), s.kind, "cost", s.cost); continue; }
  const grab = async (name) => {
    const r = await p.evaluate(() => {
      const { player } = window.__story; const [w, h] = player.state().canvas; const a = player.read(0, 0, w, h);
      let t = ""; for (let i = 0; i < a.length; i += 32768) t += String.fromCharCode(...a.subarray(i, i + 32768));
      return { w, h, a: btoa(t), view: player.pic.view, lamp: player.state().lamp, held: [...player.looks[player.li].held], lens: [...player.looks[player.li].lens], shown: player.state().shown };
    });
    fs.writeFileSync(`${OUT}${name}.rgba.gz`, zlib.gzipSync(Buffer.from(r.a, "base64"), { level: 1 }));
    fs.writeFileSync(`${OUT}${name}.json`, JSON.stringify({ w: r.w, h: r.h, view: r.view, lamp: r.lamp, held: r.held, lens: r.lens, shown: r.shown, num, P }));
    return r;
  };
  await p.evaluate(() => document.dispatchEvent(new PointerEvent("pointerleave")));
  await sleep(200);
  const n0 = String(num).padStart(5, "0");
  const r = await grab(`${n0}-base`);
  for (const [k, [x, y]] of places.entries()) {
    const v = r.view;
    await p.mouse.move((((x - v.cx) / v.hx) * 0.5 + 0.5) * r.w, (((y - v.cy) / v.hy) * 0.5 + 0.5) * r.h);
    await sleep(900);
    const q = await grab(`${n0}-${k}`);
    fs.writeFileSync(`${OUT}${n0}-${k}.at`, `${x},${y}`);
    console.log(num, x, y, "truth", q.lamp.truth, "held", q.held.map((a) => +a.toFixed(3)).join(" "), "lens", q.lens.map((a) => +a.toFixed(3)).join(" "));
  }
}
await b.close();
