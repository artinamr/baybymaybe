// node laycost.mjs <base> : what it costs to lay a piece of a lamp's picture on the card (the page's thread; the graphics chip), piece by piece
import { open, sleep } from "../harness/chrome.mjs";
const { b, p } = await open({ w: 1440, h: 900, args: ["--enable-webgl-draft-extensions"] });
p.on("pageerror", (e) => console.log("ERR", String(e)));
await p.goto(`${process.argv[2]}/story/?at=0&freeze=1&hud=0`);
await p.waitForFunction("window.__story", { timeout: 60000 });
await p.evaluate(() => window.__story.jump(3.75));
for (let i = 0; i < 100; i++) { const s = await p.evaluate(() => window.__story.state().lamp); if (s && s.ready === s.at && s.at >= 0) break; await sleep(100); }
await sleep(500);
const r = await p.evaluate(async () => {
  const pl = window.__story.player, { pic, lamps } = pl, gl = pic.gl, doc = lamps.doc;
  const ext = gl.getExtension("EXT_disjoint_timer_query_webgl2");
  const file = lamps.have.get(lamps.on).file;
  const t0 = performance.now();
  const img = await createImageBitmap(file, { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const unpack = performance.now() - t0;
  const cpu = [], qs = [];
  for (let k = 0; k < 3; k++)
    for (let row = 0; row < 3240; row += 270) {
      await new Promise((r) => requestAnimationFrame(r));
      const q = gl.createQuery();
      gl.beginQuery(ext.TIME_ELAPSED_EXT, q);
      const a = performance.now();
      pic.lay(lamps.lit, img, Math.floor(row / 810), row % 810, 270, doc);
      cpu.push(performance.now() - a);
      gl.endQuery(ext.TIME_ELAPSED_EXT);
      qs.push(q);
    }
  const gpu = [];
  for (const q of qs) { for (let i = 0; i < 300 && !gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE); i++) await new Promise((r) => setTimeout(r, 5)); gpu.push(gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6); }
  const f = (v) => { v = [...v].sort((a, b) => a - b); return `min ${v[0].toFixed(2)} median ${v[v.length >> 1].toFixed(2)} most ${v.at(-1).toFixed(2)}`; };
  return `opened beside the page in ${unpack.toFixed(0)} ms; a piece: page ${f(cpu)} ms, chip ${f(gpu)} ms`;
});
console.log(r);
await b.close();
