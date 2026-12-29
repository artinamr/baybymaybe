// node gpu.mjs <base> <w,h> [picture] : the graphics time of the picture without a lamp, with the simple one, with the true one (min, median, max of some)
import { open, sleep } from "../harness/chrome.mjs";
const [w, h] = (process.argv[3] || "1440,900").split(",").map(Number);
const num = +(process.argv[4] || 1307);
const { b, p } = await open({ w, h, args: ["--enable-webgl-draft-extensions", "--disable-frame-rate-limit"] });
p.on("pageerror", (e) => console.log("ERR", String(e)));
await p.goto(`${process.argv[2]}/story/?at=0&freeze=1&hud=0&scale=1`);
await p.waitForFunction("window.__story", { timeout: 60000 });
await p.evaluate((n) => { const s = window.__story; s.jump(s.reel.P(n / 60)); }, num);
await p.mouse.move(w * 0.44, h * 0.5);
for (let i = 0; i < 200; i++) {
  const s = await p.evaluate(() => window.__story.state());
  if (s.kind === "film" && !s.fading && s.lamp && s.lamp.at >= 0 && s.lamp.ready === s.lamp.at) break;
  await sleep(100);
}
await sleep(600);
const r = await p.evaluate(async () => {
  const pl = window.__story.player;
  const pic = pl.pic;
  const gl = pic.gl;
  const ext = gl.getExtension("EXT_disjoint_timer_query_webgl2");
  if (!ext) return "no timers";
  const run = async (name, fn, n = 25) => {
    const qs = [];
    for (let i = 0; i < n; i++) {
      const q = gl.createQuery();
      gl.beginQuery(ext.TIME_ELAPSED_EXT, q);
      fn();
      gl.endQuery(ext.TIME_ELAPSED_EXT);
      qs.push(q);
      gl.flush();
      await new Promise((r) => setTimeout(r, 25));
    }
    const v = [];
    for (const q of qs) {
      for (let i = 0; i < 200 && !gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE); i++) await new Promise((r) => setTimeout(r, 5));
      v.push(gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6);
    }
    v.sort((a, b) => a - b);
    return [name.padEnd(34), +v[0].toFixed(2), +v[n >> 1].toFixed(2), +v[n - 1].toFixed(2)];
  };
  const l = pic.drawn;
  const s = pl.state();
  const base = { ...l, keep: 0.9 };
  const out = [["canvas", ...s.canvas, "truth", l.truth, "still", s.still ? JSON.stringify(s.still.seen ?? "") : "", "steps", pic.casts[0]?.w, pic.casts[0]?.h]];
  const lit = { ...base, truth: 1, lamp: 1 };
  for (let k = 0; k < 2; k++) {
    out.push(await run("no lamp, no dust", () => pic.draw({ ...base, truth: 0, lamp: 0, dust: 0 }, null)));
    out.push(await run("the simple lamp, dust", () => pic.draw({ ...base, truth: 0, lamp: 1, dust: 1 }, pl.motes)));
    out.push(await run("the true lamp, dust", () => pic.draw({ ...lit, dust: 1 }, pl.motes)));
    out.push(await run("(its shadows alone)", () => pic.shadows(lit, lit.lit)));
  }
  return out;
});
console.log(Array.isArray(r) ? r.map((x) => x.join("\t")).join("\n") : r);
await b.close();
