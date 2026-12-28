// SCRATCH: film the old live film frame by frame, all on the card: the picture
// with its mark, its depth in the 72 rows underneath, straight into the
// browser's own hardware encoder.   node capture2.mjs [from] [to] [name]
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const ROOT = "C:/Nerodyn/story-film/player/old-out";
const OUT = "C:/Nerodyn/story-film/player/live";
fs.mkdirSync(OUT, { recursive: true });
const FPS = 60, SECONDS = 160, N = SECONDS * FPS;
const from = +(process.argv[2] ?? 0), to = +(process.argv[3] ?? N), name = process.argv[4] ?? "live";
const LEN = 29.6;
const pace = (P) => (P > 5.0 && P < 5.7 ? 6.2 : P > 5.7 && P < 7.0 ? 7.0 : P > 16.36 && P < 16.94 ? 11.0 : P > 15.0 && P < 17.4 ? 7.4 : P > 9.0 && P < 9.6 ? 6.4 : P > 11.0 && P < 12.0 ? 6.4 : P > 26.4 && P < 27.6 ? 6.6 : 5.4);
const M = 2960, h = LEN / M;
const raw = Array.from({ length: M + 1 }, (_, i) => pace(i * h));
const soft = raw.map((_, i) => {
  let s = 0, w = 0;
  for (let k = -40; k <= 40; k++) {
    const g = Math.exp(-(k * k) / 512);
    s += raw[Math.min(M, Math.max(0, i + k))] * g;
    w += g;
  }
  return s / w;
});
const T = [0];
for (let i = 1; i <= M; i++) T.push(T[i - 1] + ((soft[i - 1] + soft[i]) / 2) * h);
const k = SECONDS / T[M];
for (let i = 0; i <= M; i++) T[i] *= k;
const Pof = (t) => {
  let a = 0, b = M;
  while (b - a > 1) {
    const m = (a + b) >> 1;
    if (T[m] <= t) a = m;
    else b = m;
  }
  return (a + (t - T[a]) / (T[b] - T[a])) * h;
};
const map = [];
for (let i = 0; i <= M; i += 20) map.push([+(i * h).toFixed(3), +T[i].toFixed(4)]);
const W = 1920, H = 1080;
const file = fs.openSync(`${OUT}/${name}.h264`, "w");
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2" };
let bytes = 0;
const srv = http.createServer((q, r) => {
  const u = new URL(q.url, "http://x");
  if (q.method === "POST") {
    const parts = [];
    q.on("data", (d) => parts.push(d));
    q.on("end", () => {
      const b = Buffer.concat(parts);
      fs.writeSync(file, b);
      bytes += b.length;
      r.end("ok");
    });
    return;
  }
  let f = path.join(ROOT, decodeURIComponent(u.pathname));
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
  if (!fs.existsSync(f)) return r.writeHead(404).end();
  r.setHeader("content-type", types[path.extname(f)] ?? "application/octet-stream");
  fs.createReadStream(f).pipe(r);
}).listen(3141);
const browser = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 7200000, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1920,1080"], defaultViewport: { width: W, height: H, deviceScaleFactor: 1 } });
const page = await browser.newPage();
page.on("pageerror", (e) => console.log("ERROR", e.message));
page.on("console", (m) => /^FRAME|^NOTE/.test(m.text()) && console.log(m.text().slice(0, 300)));
await page.goto(`http://127.0.0.1:3141/story/?at=0&freeze=1&hud=0&scale=1&q=high`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.frames() > 2, { timeout: 180000, polling: 300 });
await new Promise((r) => setTimeout(r, 2500));
const Ps = Array.from({ length: to - from }, (_, i) => Pof((from + i) / FPS));
const t0 = Date.now();
const out = await page.evaluate(async (Ps, from, W, H, FPS) => {
  const w = window.__story.world;
  const update = w.update.bind(w), render = w.render.bind(w);
  w.update = w.render = () => {};
  const r = w.gl, gl = r.getContext(), c = gl.canvas;
  if (c.width !== W || c.height !== H) return { error: `canvas ${c.width}x${c.height}` };
  const none = { x: 0, y: 0, has: false };
  const spots = {}, focus = [];
  const v = w.camera.position.clone();
  const box = (x, y, bw, bh, a) => {
    gl.scissor(x, H - y - bh, bw, bh);
    gl.clearColor(a, a, a, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
  };
  const SEG = [0x77, 0x24, 0x5d, 0x6d, 0x2e, 0x6b, 0x7b, 0x25, 0x7f, 0x6f];
  const digit = (d, x, y, s) => {
    const t = Math.round(s * 0.16), b = Math.round(s * 0.5), m = SEG[d];
    if (m & 1) box(x, y, b, t, 0.92);
    if (m & 2) box(x, y, t, b, 0.92);
    if (m & 4) box(x + b - t, y, t, b, 0.92);
    if (m & 8) box(x, y + b - (t >> 1), b, t, 0.92);
    if (m & 16) box(x, y + b, t, b, 0.92);
    if (m & 32) box(x + b - t, y + b, t, b, 0.92);
    if (m & 64) box(x, y + 2 * b - t, b, t, 0.92);
  };
  const mark = (n) => {
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.enable(gl.SCISSOR_TEST);
    gl.colorMask(true, true, true, true);
    box(632, 20, 656, 118, 0.04);
    const g = n ^ (n >> 1);
    box(640, 28, 32, 32, 1);
    for (let i = 0; i < 14; i++) box(640 + 40 * (i + 1), 28, 32, 32, (g >> (13 - i)) & 1);
    box(640 + 40 * 15, 28, 32, 32, 0);
    String(n).padStart(4, "0").split("").forEach((d, i) => digit(+d, 640 + i * 44, 72, 58));
    String(Math.round((n / FPS) * 100)).padStart(5, "0").split("").forEach((d, i) => digit(+d, 900 + i * 44 + (i > 2 ? 16 : 0), 72, 58));
    box(900 + 3 * 44 - 4, 72 + 48, 10, 10, 0.92);
    gl.disable(gl.SCISSOR_TEST);
  };
  // The depth, as a grey picture over the whole canvas (white 1.5 m, black 60 m, a log scale between).
  const sh = (t, s) => {
    const o = gl.createShader(t);
    gl.shaderSource(o, s);
    gl.compileShader(o);
    if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o));
    return o;
  };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, `#version 300 es
void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);gl_Position=vec4(p,0.,1.);}`));
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, `#version 300 es
precision highp float;uniform sampler2D t;uniform vec2 nf;out vec4 o;
void main(){ivec2 s=textureSize(t,0);ivec2 p=ivec2(gl_FragCoord.xy/vec2(${W}.,${H}.)*vec2(s));
vec4 q=texelFetch(t,p,0);float d=dot(q,vec4(1.,1./256.,1./65536.,1./16777216.))*(255./256.)*(256./255.);
float z=nf.x*nf.y/(nf.y-(nf.y-nf.x)*min(d,0.99999));
float e=1.-log(max(1.5,z)/1.5)/log(40.);o=vec4(vec3(clamp(e,0.,1.)),1.);}`));
  gl.linkProgram(prog);
  const vao = gl.createVertexArray();
  const uNF = gl.getUniformLocation(prog, "nf");
  const depth = () => {
    const tex = r.properties.get(w.post.depthRT.texture).__webglTexture;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, W, H);
    gl.useProgram(prog);
    gl.bindVertexArray(vao);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.disable(gl.CULL_FACE);
    gl.disable(gl.SCISSOR_TEST);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.uniform2f(uNF, w.camera.near, w.camera.far);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindVertexArray(null);
    r.resetState();
  };
  const cv = new OffscreenCanvas(W, 1152);
  const ctx = cv.getContext("2d", { alpha: false });
  ctx.imageSmoothingQuality = "medium";
  const got = [];
  let size = 0, err = null;
  const enc = new VideoEncoder({
    output: (ch) => {
      const b = new Uint8Array(ch.byteLength);
      ch.copyTo(b);
      got.push(b);
      size += b.length;
    },
    error: (e) => (err = e),
  });
  const cfg = { codec: "avc1.640033", width: W, height: 1152, framerate: 60, avc: { format: "annexb" }, hardwareAcceleration: "prefer-hardware", latencyMode: "quality", bitrateMode: "quantizer" };
  let qp = true;
  const s = await VideoEncoder.isConfigSupported(cfg).catch(() => ({ supported: false }));
  if (!s.supported) {
    qp = false;
    delete cfg.bitrateMode;
    cfg.bitrate = 120e6;
  }
  console.log("NOTE quantizer mode " + qp);
  enc.configure(cfg);
  for (let i = 0; i < 30; i++) update({ dt: 1 / 60, time: 20 + from / FPS - 0.5 + i / 60, P: Ps[0], pointer: none });
  let mark0 = performance.now();
  let posts = Promise.resolve();
  for (let i = 0; i < Ps.length; i++) {
    const n = from + i;
    update({ dt: 1 / FPS, time: 20 + n / FPS, P: Ps[i], pointer: none });
    w.grade.grain = 0;
    render(20 + n / FPS);
    mark(n);
    ctx.drawImage(c, 0, 0);
    depth();
    for (let k = 0; k < 4; k++) ctx.drawImage(c, 0, k * 272, 1920, k === 3 ? 264 : 272, k * 480, 1080, 480, k === 3 ? 66 : 68);
    const f = new VideoFrame(cv, { timestamp: Math.round((n * 1e6) / 60), duration: 16667 });
    enc.encode(f, qp ? { keyFrame: i % 60 === 0, avc: { quantizer: 14 } } : { keyFrame: i % 60 === 0 });
    f.close();
    if (n % 6 === 0) {
      const t = +(n / FPS).toFixed(3);
      const at = v.copy(w.cam.at).project(w.camera);
      focus.push([t, +((at.x + 1) / 2).toFixed(4), +((1 - at.y) / 2).toFixed(4)]);
      for (const p of w.parts) {
        if (Ps[i] < p.on[0] || Ps[i] > p.on[1]) continue;
        let x0 = 9, y0 = 9, x1 = -9, y1 = -9, front = 0;
        const fwd = w.cam.at.clone().sub(w.camera.position);
        for (let q = 0; q < 8; q++) {
          v.set(q & 1 ? p.box.max.x : p.box.min.x, q & 2 ? p.box.max.y : p.box.min.y, q & 4 ? p.box.max.z : p.box.min.z);
          if (v.clone().sub(w.camera.position).dot(fwd) <= 0) continue;
          front++;
          v.project(w.camera);
          x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y);
        }
        if (front < 8 || x1 < -1 || x0 > 1 || y1 < -1 || y0 > 1) continue;
        const c01 = (q) => +Math.max(0, Math.min(1, q)).toFixed(3);
        const dist = w.camera.position.distanceTo(p.box.getCenter(v.clone()));
        (spots[p.id + "|" + w.parts.indexOf(p)] ??= []).push([t, c01((x0 + 1) / 2), c01((1 - y1) / 2), c01((x1 + 1) / 2), c01((1 - y0) / 2), +dist.toFixed(1)]);
      }
    }
    while (enc.encodeQueueSize > 4) await new Promise((ok) => setTimeout(ok, 1));
    if (err) return { error: String(err) };
    if (i % 30 === 29) {
      if (got.length) {
        const parts = got.splice(0);
        posts = posts.then(() => fetch("/__bits", { method: "POST", body: new Blob(parts) })).then((q) => q.text());
        await posts;
      }
      await new Promise((ok) => setTimeout(ok, 0));
    }
    if (n % 120 === 119) {
      const now = performance.now();
      console.log(`FRAME ${n}: ${((now - mark0) / 120).toFixed(1)} ms a frame, ${(size / 120 / 1024).toFixed(0)} KB a frame`);
      mark0 = now;
      size = 0;
    }
  }
  await enc.flush();
  await fetch("/__bits", { method: "POST", body: new Blob(got.splice(0)) }).then((q) => q.text());
  return { spots, focus, qp };
}, Ps, from, W, H, FPS);
if (out.error) console.log(out.error);
fs.closeSync(file);
fs.writeFileSync(`${OUT}/${name}.json`, JSON.stringify({ fps: FPS, seconds: SECONDS, from, map, ...out }));
await browser.close();
srv.close();
console.log(`${to - from} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s, ${(bytes / 1e6).toFixed(0)} MB`);
process.exit(0);
