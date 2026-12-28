// SCRATCH: film the old live film (three.js) frame by frame, to have footage
// with the real story, words, places and motion to build the player on.
//   node capture.mjs [from frame] [to frame] [name]
// Writes <name>.mkv (picture), <name>.depth.mkv (480x270 grey, white = near)
// and <name>.json (map, focus, spots).
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";

const FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe";
const ROOT = "C:/Nerodyn/story-film/player/old-out";
const OUT = "C:/Nerodyn/story-film/player/live";
fs.mkdirSync(OUT, { recursive: true });
const FPS = 60;
const SECONDS = 160;
const N = SECONDS * FPS;
const [from = 0, to = N, name = "live"] = [process.argv[2], process.argv[3], process.argv[4]].map((v, i) => (v === undefined ? undefined : i < 2 ? +v : v));

/* ---- film time: the story's own pace, smoothed, 160 seconds in all ---- */
const LEN = 29.6;
const pace = (P) => (P > 5.0 && P < 5.7 ? 6.2 : P > 5.7 && P < 7.0 ? 7.0 : P > 16.36 && P < 16.94 ? 11.0 : P > 15.0 && P < 17.4 ? 7.4 : P > 9.0 && P < 9.6 ? 6.4 : P > 11.0 && P < 12.0 ? 6.4 : P > 26.4 && P < 27.6 ? 6.6 : 5.4);
const M = 2960;
const h = LEN / M;
const raw = Array.from({ length: M + 1 }, (_, i) => pace(i * h));
const soft = raw.map((_, i) => {
  let s = 0, w = 0;
  for (let k = -40; k <= 40; k++) {
    const j = Math.min(M, Math.max(0, i + k));
    const g = Math.exp(-(k * k) / (2 * 16 * 16));
    s += raw[j] * g;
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

/* ---- one server: the old site, and the frames coming back ---- */
const W = 1920, H = 1080;
const enc = (args) => {
  const p = spawn(FF, ["-hide_banner", "-loglevel", "error", "-y", ...args], { stdio: ["pipe", "inherit", "inherit"] });
  p.stdin.on("error", (e) => console.log("pipe", e.message));
  return p;
};
const pic = enc(["-f", "rawvideo", "-pix_fmt", "rgba", "-s", `${W}x${H}`, "-r", `${FPS}`, "-i", "-", "-vf", "vflip,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=nv12", "-c:v", "h264_amf", "-usage", "transcoding", "-quality", "speed", "-rc", "cqp", "-qp_i", "14", "-qp_p", "14", "-g", "30", "-bf", "0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", `${OUT}/${name}.mkv`]);
const dep = enc(["-f", "rawvideo", "-pix_fmt", "gray", "-s", "480x270", "-r", `${FPS}`, "-i", "-", "-c:v", "ffv1", "-level", "3", "-g", "1", `${OUT}/${name}.depth.mkv`]);
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2" };
const waiting = new Map();
let nextWrite = from;
const write = (s, b) => new Promise((ok) => (s.write(b) ? ok() : s.once("drain", ok)));
let writing = false;
async function flushFrames() {
  if (writing) return;
  writing = true;
  while (waiting.has(nextWrite)) {
    const { body, res } = waiting.get(nextWrite);
    waiting.delete(nextWrite);
    await write(pic.stdin, body.subarray(0, W * H * 4));
    await write(dep.stdin, body.subarray(W * H * 4));
    res.end("ok");
    nextWrite++;
  }
  writing = false;
}
const srv = http
  .createServer((q, r) => {
    const u = new URL(q.url, "http://x");
    if (q.method === "POST") {
      const parts = [];
      q.on("data", (d) => parts.push(d));
      q.on("end", () => {
        waiting.set(+u.searchParams.get("n"), { body: Buffer.concat(parts), res: r });
        void flushFrames();
      });
      return;
    }
    let f = path.join(ROOT, decodeURIComponent(u.pathname));
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
    if (!fs.existsSync(f)) return r.writeHead(404).end();
    r.setHeader("content-type", types[path.extname(f)] ?? "application/octet-stream");
    fs.createReadStream(f).pipe(r);
  })
  .listen(3141);

const browser = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 3600000, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1920,1080", "--disable-frame-rate-limit", "--disable-gpu-vsync"], defaultViewport: { width: W, height: H, deviceScaleFactor: 1 } });
const page = await browser.newPage();
page.on("pageerror", (e) => console.log("ERROR", e.message));
page.on("console", (m) => /error|warn|FRAME/i.test(m.type() + m.text()) && console.log(m.text().slice(0, 200)));
await page.goto(`http://127.0.0.1:3141/story/?at=0&freeze=1&hud=0&scale=1&q=high`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.frames() > 2, { timeout: 180000, polling: 300 });
await new Promise((r) => setTimeout(r, 2500));
const Ps = Array.from({ length: to - from }, (_, i) => Pof((from + i) / FPS));
const t0 = Date.now();
const out = await page.evaluate(
  async (Ps, from, W, H, FPS) => {
    const w = window.__story.world;
    const update = w.update.bind(w);
    const render = w.render.bind(w);
    w.update = w.render = () => {};
    const r = w.gl;
    const gl = r.getContext();
    const c = gl.canvas;
    if (c.width !== W || c.height !== H) return { error: `canvas ${c.width}x${c.height}` };
    const none = { x: 0, y: 0, has: false };
    const spots = {};
    const focus = [];
    const v = w.camera.position.clone();
    const box = (x, y, bw, bh, a) => {
      gl.scissor(x, H - y - bh, bw, bh);
      gl.clearColor(a, a, a, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
    };
    const SEG = [0x77, 0x24, 0x5d, 0x6d, 0x2e, 0x6b, 0x7b, 0x25, 0x7f, 0x6f];
    const digit = (d, x, y, s) => {
      const t = Math.round(s * 0.16), b = Math.round(s * 0.5);
      const m = SEG[d];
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
      const cs = Math.round((n / FPS) * 100);
      const s = String(cs).padStart(5, "0");
      s.split("").forEach((d, i) => digit(+d, 900 + i * 44 + (i > 2 ? 16 : 0), 72, 58));
      box(900 + 3 * 44 - 4, 72 + 48, 10, 10, 0.92);
      gl.disable(gl.SCISSOR_TEST);
    };
    const RT = w.post.depthRT;
    const dw = RT.width, dh = RT.height;
    const dbuf = new Uint8Array(dw * dh * 4);
    const near = w.camera.near, far = w.camera.far;
    // (Get the springs and slow things going.)
    for (let i = 0; i < 30; i++) update({ dt: 1 / 60, time: 20 + from / FPS - 0.5 + i / 60, P: Ps[0], pointer: none });
    const flying = [];
    let tU = 0, tR = 0, tP = 0;
    for (let i = 0; i < Ps.length; i++) {
      const n = from + i;
      let a = performance.now();
      update({ dt: 1 / FPS, time: 20 + n / FPS, P: Ps[i], pointer: none });
      w.grade.grain = 0;
      render(20 + n / FPS);
      mark(n);
      let b = performance.now();
      tU += b - a;
      const body = new Uint8Array(W * H * 4 + 480 * 270);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, body.subarray(0, W * H * 4));
      r.readRenderTargetPixels(RT, 0, 0, dw, dh, dbuf);
      r.resetState();
      a = performance.now();
      tR += a - b;
      // Depth: metres, then a log scale from 1.5 m (white) to 60 m (black), the nearest of each 2x2, right way up.
      const D = body.subarray(W * H * 4);
      const U0 = 1 / 1, U1 = 1 / 256, U2 = 1 / 65536, U3 = 1 / 16777216;
      for (let y = 0; y < 270; y++) {
        const sy = Math.min(dh - 2, dh - 2 - y * 2);
        for (let x = 0; x < 480; x++) {
          let m = 1;
          for (let q = 0; q < 4; q++) {
            const o = ((sy + (q >> 1)) * dw + x * 2 + (q & 1)) * 4;
            const d = (dbuf[o] * U0 + dbuf[o + 1] * U1 + dbuf[o + 2] * U2 + dbuf[o + 3] * U3) / 255;
            if (d < m) m = d;
          }
          const z = (near * far) / (far - (far - near) * Math.min(m, 0.99999));
          const e = 1 - Math.log(Math.max(1.5, z) / 1.5) / Math.log(40);
          D[y * 480 + x] = Math.max(0, Math.min(255, Math.round(e * 255)));
        }
      }
      if (n % 6 === 0) {
        const t = +(n / FPS).toFixed(3);
        const at = v.copy(w.cam.at).project(w.camera);
        focus.push([t, +((at.x + 1) / 2).toFixed(4), +((1 - at.y) / 2).toFixed(4)]);
        for (const p of w.parts) {
          if (Ps[i] < p.on[0] || Ps[i] > p.on[1]) continue;
          let x0 = 9, y0 = 9, x1 = -9, y1 = -9, front = 0;
          for (let q = 0; q < 8; q++) {
            v.set(q & 1 ? p.box.max.x : p.box.min.x, q & 2 ? p.box.max.y : p.box.min.y, q & 4 ? p.box.max.z : p.box.min.z);
            const ahead = v.clone().sub(w.camera.position).dot(w.cam.at.clone().sub(w.camera.position)) > 0;
            if (!ahead) continue;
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
      b = performance.now();
      tP += b - a;
      flying.push(fetch(`/__frame?n=${n}`, { method: "POST", body }).then((q) => q.text()));
      if (flying.length > 2) await flying.shift();
      if (n % 60 === 59) console.log(`FRAME ${n} update+draw ${(tU / (i + 1)).toFixed(1)} read ${(tR / (i + 1)).toFixed(1)} depth ${(tP / (i + 1)).toFixed(1)} ms`);
    }
    await Promise.all(flying);
    return { spots, focus };
  },
  Ps,
  from,
  W,
  H,
  FPS
);
if (out.error) console.log(out.error);
fs.writeFileSync(`${OUT}/${name}.json`, JSON.stringify({ fps: FPS, seconds: SECONDS, map, ...out }));
await browser.close();
await Promise.all([pic, dep].map((p) => new Promise((ok) => (p.on("close", ok), p.stdin.end()))));
srv.close();
console.log(`${to - from} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
process.exit(0);
