// The moments between two pictures, through the page's own shaders, held against the truly drawn picture between them.
//   node between/shader.mjs [places] [w,h]      (coded.py first)
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { open } from "../harness/chrome.mjs";
const W = "C:/Nerodyn/wt/story", HERE = "C:/Nerodyn/story-film/player/between";
const ts = createRequire(W + "/package.json")("typescript");
const PLACES = (process.argv[2] || "1.5,43.8,47.4,68.8,81.3,88.6,90.5,99.2,117.6,130,142.6,152").split(",").map(Number);
const [CW, CH] = (process.argv[3] || "1920,1080").split(",").map(Number);
const MODEL = { 1.5: 3.2, 43.8: 5.5, 47.4: 2.8, 68.8: 5.7, 81.3: 3.7, 88.6: 15.5, 90.5: 11.0, 99.2: 5.6, 117.6: 3.2, 130: 4.4, 142.6: 4.3, 152: 3.0 };
const mod = (file) =>
  ts.transpileModule(fs.readFileSync(file, "utf8"), { compilerOptions: { target: "ES2022", module: "ESNext", jsx: "react-jsx" }, fileName: file }).outputText
    .replace(/process\.env\.NEXT_PUBLIC_BASE_PATH/g, '""').replace(/from "(\.[^"]*)"/g, 'from "$1.js"').replace(/from "@\/([^"]*)"/g, 'from "/m/$1.js"');
const HTML = `<!doctype html><meta charset="utf-8"><title>between</title><body style="margin:0;background:#222">
<script type="module">
import { Picture } from "/m/components/story/film/picture.js";
import { Camera, noStep } from "/m/components/story/film/camera.js";
const doc = { fps: 60, size: [1920, 1080], coded: [1920, 1152], depth: { y: 1084, w: 480, h: 270, rows: 68, near: 0.7, far: 90, curve: "log" }, moves: { per: 60, top: 256 }, streams: [] };
const canvas = document.createElement("canvas");
document.body.append(canvas);
const pic = new Picture(canvas, doc, { slots: 3, size: [1920, 1080], most: [1920, 1080] });
pic.size(${CW}, ${CH});
pic.built(true);
pic.grow(3);
const keys = new Float32Array(await (await fetch("/cam")).arrayBuffer());
const cam = await Camera.load({ camera: { file: "x", keys: keys.length / 9, up: "z" } }, { whole: async () => new Blob([keys.buffer]) }, null);
const get = async (n) => createImageBitmap(await (await fetch("/coded/" + n + ".png")).blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
const [a, c, b] = pic.slots;
const I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
const look = (o) => ({ a, b, mix: 0, moved: false, go: new Float32Array([...I, ...I]), wide2: [1, 1], steps: 1, was: 0, fx: 0.5, fy: 0.5, even: 1, tall: 1, px: 0, py: 0, lx: 0.5, ly: 0.5, lamp: 0, dust: 0, paper: 0, time: 0, still: true, plain: false, hang: new Float32Array(18), wide: 0, fine: null, clear: 0, lit: null, truth: 0, held: new Float32Array(4), lens: new Float32Array(3), keep: 0, hush: 0, ...o });
const name = (t) => String(Math.round(t * 1000)).padStart(6, "0");
const seen = (l) => { pic.draw(l, null); return pic.read(0, 0, ${CW}, ${CH}); };
const off = (p, q) => { let s = 0, m = 0; for (let i = 0; i < p.length; i++) { if (i % 4 === 3) continue; const d = p[i] - q[i]; s += d * d; m = Math.max(m, Math.abs(d)); } return [Math.sqrt(s / (p.length * 0.75)), m]; };
const png = async (d) => { const k = new OffscreenCanvas(${CW}, ${CH}); k.getContext("2d").putImageData(new ImageData(new Uint8ClampedArray(d.buffer), ${CW}, ${CH}), 0, 0); const v = new Uint8Array(await (await k.convertToBlob()).arrayBuffer()); let s = ""; for (let i = 0; i < v.length; i += 32768) s += String.fromCharCode(...v.subarray(i, i + 32768)); return btoa(s); };
window.go = async (t, f, pics) => {
  const n = [t, t + 1 / 120, t + 1 / 60];
  for (const [s, x] of [[a, n[0]], [c, n[1]], [b, n[2]]]) { const img = await get(name(x)); pic.frame(s, img, doc); img.close(); }
  const [ab, ba] = [cam.step(n[0], n[2], noStep()), cam.step(n[2], n[0], noStep())];
  const go = new Float32Array([...ab.m, ...ba.m]);
  const wide2 = [ab.fx, ab.tx];
  const truth = seen(look({ a: c, b: c }));
  const moved = seen(look({ mix: f, moved: true, go, wide2 }));
  const fade = seen(look({ mix: f }));
  // (And at the very ends it must be the pictures themselves.)
  const [w0, w1] = [seen(look({})), seen(look({ a: b, b }))];
  const e0 = seen(look({ mix: 1e-6, moved: true, go, wide2 })), e1 = seen(look({ mix: 1 - 1e-6, moved: true, go, wide2 }));
  const err = pic.gl.getError();
  return { fade: off(fade, truth), moved: off(moved, truth), e0: off(e0, w0), e1: off(e1, w1), err, png: pics ? { moved: await png(moved), fade: await png(fade), truth: await png(truth) } : null };
};
window.cost = async () => {
  const go = new Float32Array([...cam.step(68.8, 68.8 + 1 / 60, noStep()).m, ...cam.step(68.8 + 1 / 60, 68.8, noStep()).m]);
  const r = {};
  for (let k = 0; k < 3; k++) for (const [n, l] of [["whole", look({})], ["faded", look({ mix: 0.5 })], ["moved", look({ mix: 0.5, moved: true, go, wide2: [0.62, 0.62] })], ["whole, dust and lean", look({ px: 0.4, py: 0.3, lamp: 1 })], ["moved, dust and lean", look({ mix: 0.5, moved: true, go, wide2: [0.62, 0.62], px: 0.4, py: 0.3, lamp: 1 })]])
    (r[n] ??= []).push(await pic.cost(l, null, 1920, 1080));
  return r;
};
window.READY = true;
</script>`;
const meta = JSON.parse(fs.readFileSync("C:/Nerodyn/story-film/film.meta.json", "utf8"));
const keys = Buffer.from(new Float32Array((Array.isArray(meta.camera) ? meta.camera : meta.camera.keys).flat()).buffer);
const srv = http.createServer((q, r) => {
  const p = decodeURIComponent(new URL(q.url, "http://x").pathname);
  const send = (type, body) => (r.writeHead(200, { "content-type": type, "cache-control": "no-store" }), r.end(body));
  if (p === "/") return send("text/html", HTML);
  if (p === "/cam") return send("application/octet-stream", keys);
  if (p.startsWith("/coded/")) return send("image/png", fs.readFileSync(HERE + p));
  if (p.startsWith("/m/")) {
    const base = path.join(W, p.slice(3).replace(/\.js$/, ""));
    const f = [base + ".ts", base + ".tsx"].find((x) => fs.existsSync(x));
    if (f) return send("text/javascript", mod(f));
  }
  r.writeHead(404).end();
});
await new Promise((ok) => srv.listen(3149, "127.0.0.1", ok));
const { b, p } = await open();
p.on("console", (m) => ["error", "warn"].includes(m.type()) && console.log("console:", m.text().slice(0, 600)));
p.on("pageerror", (e) => console.log("page error:", String(e).slice(0, 1500)));
try {
  await p.setViewport({ width: Math.min(CW, 1600), height: 900 });
  await p.goto("http://127.0.0.1:3149/");
  await p.waitForFunction("window.READY", { timeout: 60000 });
  console.log("   t      faded   moved   (model)   at 0: worst   at 1: worst");
  let worse = 0;
  for (const t of PLACES) {
    const r = await p.evaluate((t) => window.go(t, 0.5, true), t);
    fs.mkdirSync(`${HERE}/seen`, { recursive: true });
    for (const [k, v] of Object.entries(r.png)) fs.writeFileSync(`${HERE}/seen/${String(Math.round(t * 1000)).padStart(6, "0")}-${k}.png`, Buffer.from(v, "base64"));
    worse = Math.max(worse, r.moved[0] - (MODEL[t] ?? 99));
    console.log(`${t.toFixed(1).padStart(6)}  ${r.fade[0].toFixed(2).padStart(6)}  ${r.moved[0].toFixed(2).padStart(6)}   (${MODEL[t]})   ${r.e0[0].toFixed(3)} ${r.e0[1]}    ${r.e1[0].toFixed(3)} ${r.e1[1]}${r.err ? "   GL error " + r.err : ""}`);
  }
  console.log(`at most ${worse.toFixed(2)} worse than the model`);
  const c = await p.evaluate(() => window.cost());
  for (const [k, v] of Object.entries(c)) console.log(`${k}: ${v.map((x) => x.toFixed(2)).join(", ")} ms at 1920 x 1080`);
} finally {
  await b.close();
  srv.close();
}
