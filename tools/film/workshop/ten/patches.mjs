// patches.mjs [EXE=edge] : each of patches-*.* as the browser hands it to the card, against what it should be
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
import { open } from "../harness/chrome.mjs";
const D = "C:/Nerodyn/story-film/player/ten/";
const srv = http.createServer((q, r) => { const f = path.join(D, path.basename(decodeURIComponent(q.url.split("?")[0]))); if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { "content-type": f.endsWith("html") ? "text/html" : "application/octet-stream" }); fs.createReadStream(f).pipe(r); }).listen(0);
await new Promise((r) => srv.once("listening", r));
const exe = process.env.EXE === "edge" ? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" : undefined;
const { b, p } = await open({ w: 1280, h: 720, ...(exe ? { exe } : {}) });
const at = JSON.parse(fs.readFileSync(D + "patches.json", "utf8"));
const files = process.argv.slice(2).length ? process.argv.slice(2) : fs.readdirSync(D).filter((f) => /^patches-/.test(f));
try {
  await p.goto(`http://localhost:${srv.address().port}/page.html`);
  for (const f of files) {
    const r = await p.evaluate(async (file, at, hw) => {
      const s = await load(file);
      const frame = await new Promise((res, rej) => { let one; const dec = new VideoDecoder({ output: (f) => { if (!one) { one = f; res(f); } else f.close(); }, error: rej }); dec.configure({ codec: CODEC[s.kind](s.bits), codedWidth: 1920, codedHeight: 1152, ...(hw ? { hardwareAcceleration: hw } : {}) }); s.u.slice(0, 8).forEach((d, i) => dec.decode(new EncodedVideoChunk({ type: i ? "delta" : "key", timestamp: i * 1000, data: d }))); dec.flush().catch(rej); });
      const gl = document.createElement("canvas").getContext("webgl2");
      const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, frame);
      const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      const q = new Uint8Array(4 * 64); const out = at.map(([x, y]) => { gl.readPixels(x - 4, y - 4, 8, 8, gl.RGBA, gl.UNSIGNED_BYTE, q); return [0, 1, 2].map((c) => { let s = 0; for (let i = 0; i < 64; i++) s += q[i * 4 + c]; return s / 64; }); });
      const back = { format: frame.format, space: JSON.stringify(frame.colorSpace.toJSON()), out }; frame.close(); return back;
    }, f, at, process.env.HW || null).catch((e) => ({ err: e.message }));
    if (r.err) { console.log(f, r.err); continue; }
    console.log(`\n${f}: ${r.format} ${r.space}`);
    const off = r.out.map((o, i) => o.map((v, c) => v - at[i][2 + c]));
    console.log("  greys:   " + off.slice(0, 10).map((o, i) => `${at[i][2].toFixed(0)}:${o.map((v) => v.toFixed(1)).join("/")}`).join("  "));
    console.log("  colours: " + off.slice(10).map((o, i) => `(${at[10 + i].slice(2).map((v) => v.toFixed(0)).join(",")}):${o.map((v) => v.toFixed(1)).join("/")}`).join("  "));
  }
} finally { await b.close(); srv.close(); }
