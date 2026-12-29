// hold.mjs <files...> : after how many pictures handed over does each one come out (a decoder that keeps some back?), and how fast, from a key frame on
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
import { open } from "../harness/chrome.mjs";
const D = "C:/Nerodyn/story-film/player/ten/";
const srv = http.createServer((q, r) => { const f = path.join(D, path.basename(decodeURIComponent(q.url.split("?")[0]))); if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { "content-type": f.endsWith("html") ? "text/html" : "application/octet-stream" }); fs.createReadStream(f).pipe(r); }).listen(0);
await new Promise((r) => srv.once("listening", r));
const { b, p } = await open({ w: 1280, h: 720 });
try {
  await p.goto(`http://localhost:${srv.address().port}/page.html`);
  for (const f of process.argv.slice(2)) {
    const r = await p.evaluate(async (file, late) => {
      const s = streams[file] ?? (await load(file));
      const out = [];
      const dec = new VideoDecoder({ output: (f) => { out.push([f.timestamp / 1000, performance.now()]); f.close(); }, error: (e) => out.push(["error " + e]) });
      dec.configure({ codec: CODEC[s.kind](s.bits), codedWidth: 1920, codedHeight: 1152, ...(late ? { optimizeForLatency: true } : {}) });
      // one at a time: is each given back without another?
      const wait = (ms) => new Promise((r) => setTimeout(r, ms));
      const held = [];
      for (let i = 0; i < 12; i++) { dec.decode(new EncodedVideoChunk({ type: i ? "delta" : "key", timestamp: i * 1000, data: s.u[i] })); await wait(60); held.push(i + 1 - out.length); }
      await dec.flush(); const all = out.length;
      // a leap: a key frame and the fifteen after it, at once; when do they come?
      const times = [];
      for (let k = 0; k < 5; k++) {
        out.length = 0; const t0 = performance.now();
        for (let i = 0; i < 24; i++) dec.decode(new EncodedVideoChunk({ type: i ? "delta" : "key", timestamp: i * 1000, data: s.u[i] }));
        for (let w = 0; w < 100 && out.length < 16; w++) await wait(4);
        times.push([0, 7, 15].map((i) => out[i] ? Math.round(out[i][1] - t0) : null)); await dec.flush();
      }
      dec.close(); return { held: held.join(" "), all, times: times.map((t) => t.join("/")).join("  ") };
    }, f, !!process.env.LATE).catch((e) => e.message);
    console.log(f, JSON.stringify(r));
  }
} finally { await b.close(); srv.close(); }
