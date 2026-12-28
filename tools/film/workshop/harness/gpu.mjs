// GPU time of each pass at a size, with timer queries
import { open, sleep } from "./chrome.mjs";
const [w, h] = (process.argv[2] || "1920,1080").split(",").map(Number);
const { b, p } = await open({ w, h, args: ["--enable-webgl-draft-extensions", "--disable-frame-rate-limit"] });
await p.goto(`http://127.0.0.1:3141/?at=1.7&freeze=1&scale=1`);
await p.waitForFunction("window.READY || window.FAILED", { timeout: 60000 });
await sleep(1500);
const r = await p.evaluate(async () => {
  const pl = window.__story.player;
  const pic = pl.pic;
  const gl = pic.gl;
  const ext = gl.getExtension("EXT_disjoint_timer_query_webgl2");
  if (!ext) return "no timers";
  const run = async (name, fn, n = 12) => {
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
    return [name, +v[0].toFixed(2), +v[n >> 1].toFixed(2), +v[n - 1].toFixed(2)];
  };
  const l = pic.drawn;
  const base = { ...l };
  const out = [["pass", "min", "median", "max"], ["canvas", pic.w, pic.h, 0]];
  out.push(await run("whole, plain", () => pic.draw({ ...base, mix: 0, b: base.a, px: 0, py: 0, lamp: 0, dust: 0 }, null)));
  out.push(await run("+ mix", () => pic.draw({ ...base, mix: 0.5, px: 0, py: 0, lamp: 0, dust: 0 }, null)));
  out.push(await run("+ parallax", () => pic.draw({ ...base, mix: 0.5, px: 0.5, py: 0.4, lamp: 0, dust: 0 }, null)));
  out.push(await run("+ lamp", () => pic.draw({ ...base, mix: 0.5, px: 0.5, py: 0.4, lamp: 1, dust: 0 }, null)));
  out.push(await run("+ dust", () => pic.draw({ ...base, mix: 0.5, px: 0.5, py: 0.4, lamp: 1, dust: 1 }, pl.motes)));
  out.push(await run("all, dissolving", () => pic.draw({ ...base, mix: 0.5, was: 0.5, px: 0.5, py: 0.4, lamp: 1, dust: 1 }, pl.motes)));
  return out;
});
console.log(Array.isArray(r) ? r.map((x) => x.join("\t")).join("\n") : r);
await b.close();
