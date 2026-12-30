// siting.mjs <base> <out folder> <stream name> <frame of the stream>: one picture of the film decoded in the browser, as RGBA in a texture, the strip's rows read back; and its stream up to that picture, for ffmpeg.
import { open } from "../harness/chrome.mjs";
import fs from "node:fs";
const [, , base, out, name, frame_, exe] = process.argv;
fs.mkdirSync(out, { recursive: true });
const { b: browser, p: page } = await open({ w: 800, h: 500, dpr: 1, ...(exe ? { exe } : {}) });
await page.goto(`${base}/story/?at=3&freeze=1&hud=0`, { waitUntil: "domcontentloaded" });
await page.waitForFunction(() => window.__story?.state().kind === "film", { timeout: 60000 });
const r = await page.evaluate(async (name, k) => {
  const { doc } = window.__story.reel;
  const s = doc.streams.find((s) => s.name === name);
  const i = s.chunks.findIndex((c, i) => k >= c[2] && (!s.chunks[i + 1] || k < s.chunks[i + 1][2]));
  const buf = await (await fetch(`/story/${s.chunks[i][0]}`)).arrayBuffer();
  const v = new DataView(buf);
  const first = v.getUint32(4, true), count = v.getUint32(8, true), at0 = v.getUint32(12, true);
  const units = [];
  let at = at0;
  for (let j = 0; j < count; j++) {
    const n = v.getUint32(16 + 4 * j, true);
    const size = n & 0x7fffffff;
    units.push([new Uint8Array(buf, at, size), n >>> 31]);
    at += size;
  }
  let from = k - first;
  while (!units[from][1]) from--;
  const c = document.createElement("canvas");
  const gl = c.getContext("webgl2");
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  const [W, H] = s.coded ?? doc.coded;
  let done;
  const got = new Promise((ok) => (done = ok));
  const dec = new VideoDecoder({ output: (f) => (f.timestamp === k * 1000 ? done(f) : f.close()), error: (e) => done(String(e)) });
  dec.configure({ codec: s.codec, codedWidth: W, codedHeight: H });
  let raw = 0;
  for (let j = from; j <= k - first; j++) {
    dec.decode(new EncodedVideoChunk({ type: units[j][1] ? "key" : "delta", timestamp: (first + j) * 1000, data: units[j][0] }));
    raw += units[j][0].length;
  }
  const all = new Uint8Array(raw);
  raw = 0;
  for (let j = from; j <= k - first; j++) { all.set(units[j][0], raw); raw += units[j][0].length; }
  dec.flush();
  const f = await got;
  if (typeof f === "string") return f;
  const what = { format: f.format, cs: f.colorSpace.toJSON(), coded: [f.codedWidth, f.codedHeight], n: k - first - from };
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, f);
  f.close();
  const fb = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  const y0 = (s.size ?? doc.size)[1];
  const px = new Uint8Array(W * (H - y0) * 4);
  gl.readPixels(0, y0, W, H - y0, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const b64 = (v) => { let t = ""; for (let i = 0; i < v.length; i += 32768) t += String.fromCharCode(...v.subarray(i, i + 32768)); return btoa(t); };
  return { what, W, H, y0, px: b64(px), all: b64(all) };
}, name, Number(frame_));
if (typeof r === "string") console.log("no:", r);
else {
  console.log(JSON.stringify(r.what), r.W, r.H, r.y0);
  fs.writeFileSync(`${out}/${name}.rgba`, Buffer.from(r.px, "base64"));
  fs.writeFileSync(`${out}/${name}.raw`, Buffer.from(r.all, "base64"));
  fs.writeFileSync(`${out}/${name}.json`, JSON.stringify({ ...r.what, W: r.W, H: r.H, y0: r.y0 }));
}
await browser.close();
