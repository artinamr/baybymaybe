// node harness/quiet.mjs <base> "P,P,.." <tag> [x,y;x,y..] : what the page lays over the film, at rests: the film alone, with everything but a hand,
// and with a hand at these places; how much each adds (of 255: in the mean, at most over a square of 24), and how much of it moves by itself.
import { open, sleep } from "./chrome.mjs";
import fs from "node:fs";
const [, , base, list, tag, spots = "0.62,0.52"] = process.argv;
const Ps = list.split(",").map(Number);
const hands = spots.split(";").map((s) => s.split(",").map(Number));
const [w, h] = (process.env.SIZE ?? "1440,810").split(",").map(Number);
const { b, p } = await open({ w, h, dpr: 1 });
const errs = [];
p.on("pageerror", (e) => errs.push(String(e)));
await p.goto(`${base}/?at=${Ps[0]}&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
await p.evaluate(() => {
  const { reel } = window.__story;
  window.own = { dust: reel.dust.bind(reel), lamp: reel.lamp.bind(reel), give: reel.give.bind(reel) };
  // (The film itself stands for this: by day it would drift, and what differs were two moments of the film, not what lies over it.)
  reel.creep = () => 0;
  window.quiet = (on) => { for (const k of ["dust", "lamp", "give"]) reel[k] = on ? () => 0 : window.own[k]; };
});
const read = () => p.evaluate((w, h) => { const a = window.__story.player.read(0, 0, w, h); let s = ""; for (let i = 0; i < a.length; i += 32768) s += String.fromCharCode(...a.subarray(i, i + 32768)); return btoa(s); }, w, h).then((s) => Buffer.from(s, "base64"));
const diff = (a, c) => {
  let sum = 0; const n = 24, W = Math.floor(w / n), H = Math.floor(h / n), box = new Float64Array(W * H);
  let most1 = 0;
  for (let y = 0; y < H * n; y++) for (let x = 0; x < W * n; x++) {
    const i = (y * w + x) * 4; const d = (Math.abs(a[i] - c[i]) * 0.3 + Math.abs(a[i + 1] - c[i + 1]) * 0.59 + Math.abs(a[i + 2] - c[i + 2]) * 0.11);
    sum += d; box[Math.floor(y / n) * W + Math.floor(x / n)] += d; if (d > most1) most1 = d;
  }
  return { mean: sum / (W * H * n * n), box: Math.max(...box) / n / n, one: most1 };
};
const f = (d) => `${d.mean.toFixed(2)} (a square ${d.box.toFixed(1)}, a point ${d.one.toFixed(0)})`;
const out = [];
for (const P of Ps) {
  await p.mouse.move(-5, -5).catch(() => {});
  await p.evaluate((P) => { document.dispatchEvent(new MouseEvent("mouseleave")); window.dispatchEvent(new PointerEvent("pointerout")); window.quiet(true); window.__story.jump(P); }, P);
  for (let i = 0; i < 80; i++) { const s = await p.evaluate(() => window.__story.state()); if (s.kind === "film" && !s.fading && Math.abs(s.shown - s.wanted) < 0.6) break; await sleep(60); }
  await sleep(2600);
  const shot = async (name) => p.screenshot({ path: `shots/${tag}-${P}-${name}.png` });
  const a = await read(); const a2 = await read(); await shot("alone");
  await p.evaluate(() => window.quiet(false));
  await sleep(2500);
  const c = await read(); await shot("page"); await sleep(700); const c2 = await read();
  out.push(`P ${P}: by itself ${f(diff(a, c))}; and in 0.7 s it changes by ${f(diff(c, c2))} (the film alone: ${f(diff(a, a2))})`);
  for (const [i, m] of hands.entries()) {
    await p.mouse.move(m[0] * w - 30, m[1] * h); await p.mouse.move(m[0] * w, m[1] * h, { steps: 4 });
    await sleep(2400);
    const d = await read(); await shot(`hand${i || ""}`);
    const s = await p.evaluate(() => window.__story.state());
    out.push(`     a hand at ${m}: ${f(diff(a, d))}  lamp ${JSON.stringify(s.lamp && { truth: +s.lamp.truth.toFixed(2) })}`);
  }
}
console.log(out.join("\n"));
console.log(errs.length ? errs.slice(0, 5).join("\n") : "no errors");
await b.close();
