// upload.mjs <files...> : decoded pictures a second, each taken over by WebGL and split into three textures as the player does (EXE=edge, HW=, ROUNDS=6, TURNS=3)
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
import { open } from "../harness/chrome.mjs"; import { execFileSync } from "node:child_process";
const D = "C:/Nerodyn/story-film/player/ten/";
const srv = http.createServer((q, r) => { const f = path.join(D, path.basename(decodeURIComponent(q.url.split("?")[0]))); if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) return r.writeHead(404).end(); r.writeHead(200, { "content-type": f.endsWith("html") ? "text/html" : "application/octet-stream" }); fs.createReadStream(f).pipe(r); }).listen(0);
await new Promise((r) => srv.once("listening", r));
const exe = process.env.EXE === "edge" ? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" : undefined;
const { b, p } = await open({ w: 1280, h: 720, ...(exe ? { exe } : {}) });
const load = () => { try { return execFileSync("node", ["C:/Nerodyn/story-film/player/harness/load.mjs"]).toString().trim(); } catch { return "?"; } };
try {
  await p.goto(`http://localhost:${srv.address().port}/page.html`);
  console.log(load());
  await p.evaluate((n) => (window.NOUP = n), !!process.env.NOUP);
  const all = {};
  for (let i = 0; i < +(process.env.TURNS ?? 3); i++) for (const f of process.argv.slice(2)) {
    const r = await p.evaluate(async (file, rounds, keys, hw) => {
      const s = streams[file] ?? (await load(file));
      const G = (window.G ??= (() => {
        const gl = document.createElement("canvas").getContext("webgl2");
        const sh = (t, x) => { const o = gl.createShader(t); gl.shaderSource(o, x); gl.compileShader(o); return o; };
        const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, "#version 300 es\nvoid main(){vec2 q=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(q*2.-1.,0,1);}")); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, "#version 300 es\nprecision highp float;uniform sampler2D s;out vec4 o;void main(){o=vec4(dot(texelFetch(s,ivec2(gl_FragCoord.xy),0).rgb,vec3(.2126,.7152,.0722)));}")); gl.linkProgram(p); gl.useProgram(p);
        const src = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, src); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        const fbs = [[1920, 1080, gl.R8], [960, 540, gl.RG8], [480, 270, gl.R8]].map(([w, h, f]) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, f, w, h); const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { fb, w, h }; });
        const q = gl.getExtension("EXT_disjoint_timer_query_webgl2");
        return { gl, src, fbs, q };
      })());
      const { gl, src, fbs, q } = G;
      let got = 0, cpu = 0, worst = 0, wake = null, err = null, t0; const qs = [];
      const dec = new VideoDecoder({ output: (f) => {
        const a = performance.now();
        if (window.NOUP) { f.close(); got++; wake?.(); return; } const time = q && got % 16 === 8 ? gl.createQuery() : null; if (time) gl.beginQuery(q.TIME_ELAPSED_EXT, time);
        gl.bindTexture(gl.TEXTURE_2D, src); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, f);
        for (const { fb, w, h } of fbs) { gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, w, h); gl.drawArrays(gl.TRIANGLES, 0, 3); }
        if (time) { gl.endQuery(q.TIME_ELAPSED_EXT); qs.push(time); }
        f.close(); const d = performance.now() - a; cpu += d; worst = Math.max(worst, d); got++; if (got % 8 === 0) gl.flush(); wake?.();
      }, error: (e) => { err = String(e); wake?.(); } });
      dec.configure({ codec: CODEC[s.kind](s.bits), codedWidth: 1920, codedHeight: 1080, ...(hw ? { hardwareAcceleration: hw } : {}) });
      const total = s.u.length * rounds; t0 = performance.now();
      for (let i = 0; i < total && !err; i++) { while (i - got > 14 && !err) await new Promise((r) => (wake = r)); const k = i % s.u.length; dec.decode(new EncodedVideoChunk({ type: k % keys ? "delta" : "key", timestamp: i * 1000, data: s.u[k] })); }
      if (!err) await dec.flush().catch((e) => (err = String(e)));
      const one = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one);
      const ms = performance.now() - t0; if (dec.state !== "closed") dec.close();
      await new Promise((r) => setTimeout(r, 60));
      const g = qs.map((x) => (gl.getQueryParameter(x, gl.QUERY_RESULT_AVAILABLE) ? gl.getQueryParameter(x, gl.QUERY_RESULT) / 1e6 : null)).filter((x) => x !== null).sort((a, b) => a - b); qs.forEach((x) => gl.deleteQuery(x));
      return { err, fps: Math.round(got / ms * 1000), cpu: +(cpu / got).toFixed(2), worst: +worst.toFixed(1), card: g.length ? +g[g.length >> 1].toFixed(2) : null };
    }, f, +(process.env.ROUNDS ?? 6), /av1|hevc/.test(f) ? +(process.env.GOP ?? 32) : 24, process.env.HW || null).catch((e) => ({ err: e.message }));
    (all[f] ??= []).push(r);
  }
  for (const [f, a] of Object.entries(all)) console.log(f.padEnd(36), a.map((r) => r.err ?? `${r.fps}/s (script ${r.cpu} ms, worst ${r.worst}; card ${r.card} ms)`).join("   "));
  console.log(load());
} finally { await b.close(); srv.close(); }
