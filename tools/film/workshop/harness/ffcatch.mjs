// The same place again and again in Firefox, each time in a page of its own: when one isn't like the others, keep a picture of it, of a usual one, and say what is in the texture.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const [, , base = "http://127.0.0.1:3151", P = "2.06", codec = "av1", times = "10", fresh = "0"] = process.argv;
const open = () => puppeteer.launch({ browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true, defaultViewport: { width: 1440, height: 810 } });
let b = await open();
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 112000);
let usual = null, tex = null, caught = 0;
const look = (p) => p.evaluate(() => {
  const { player } = window.__story, gl = player.context, c = gl.canvas;
  const fields = (px, W, H, ch) => {
    const out = [];
    for (let j = 0; j < 18; j++) for (let i = 0; i < 32; i++) {
      const s = [0, 0, 0]; let n = 0;
      for (let y = Math.round((j * H) / 18); y < Math.round(((j + 1) * H) / 18); y += 3) for (let x = Math.round((i * W) / 32); x < Math.round(((i + 1) * W) / 32); x += 3, n++) for (let q = 0; q < ch; q++) s[q] += px[(y * W + x) * 4 + q];
      out.push(...s.slice(0, ch).map((v) => v / n));
    }
    return out;
  };
  const screen = fields(player.read(0, 0, c.width, c.height), c.width, c.height, 3);
  const s = window.__story.state();
  const slot = player.proj.held.get(Math.round(s.shown));
  let texture = null;
  if (slot) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, slot.fy);
    const px = new Uint8Array(slot.w * slot.h * 4);
    gl.readPixels(0, 0, slot.w, slot.h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    texture = fields(px, slot.w, slot.h, 1);
  }
  const small = {};
  for (const [k, v] of Object.entries(s)) if (v === null || ["number", "string", "boolean"].includes(typeof v)) small[k] = typeof v === "number" ? +v.toFixed(3) : v;
  const uni = {};
  (window.__P ?? []).forEach((pr, i) => {
    if (!gl.isProgram(pr)) return;
    const n = gl.getProgramParameter(pr, gl.ACTIVE_UNIFORMS);
    for (let k = 0; k < n; k++) {
      const a = gl.getActiveUniform(pr, k);
      const v = gl.getUniform(pr, gl.getUniformLocation(pr, a.name));
      uni[`${i} ${a.name}`] = typeof v === "number" ? +v.toFixed(4) : typeof v === "boolean" ? v : [...v].map((x) => +x.toFixed(4)).join(" ");
    }
  });
  const sum = {};
  if (slot) for (const [k, fb, w, h] of [["c", slot.fc, slot.w >> 1, slot.h >> 1], ["d", slot.fd, slot.dw, slot.dh], ["m", slot.fm, slot.dw, slot.dh]]) {
    if (!fb) continue;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    const px = new Uint8Array(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    let a = 0; for (let i = 0; i < px.length; i++) a = (a * 31 + px[i]) >>> 0;
    sum[k] = a;
  }
  return { uni, sum, screen, texture, s: small, dpr: devicePixelRatio, in: [innerWidth, innerHeight], canvas: [c.width, c.height] };
});
const apart = (a, b, ch) => { let m = 0, at = 0, s = 0; a.forEach((v, i) => { const d = Math.abs(v - b[i]); s += d; if (d > m) (m = d), (at = Math.floor(i / ch)); }); return `most ${m.toFixed(1)} at ${at % 32}, ${Math.floor(at / 32)}, average ${(s / a.length).toFixed(2)}`; };
const most = (a, b) => Math.max(...a.map((v, i) => Math.abs(v - b[i])));
for (let k = 0; k < +times; k++) {
  if (fresh === "1" && k) { await b.close(); b = await open(); }
  const p = await b.newPage();
  await p.evaluateOnNewDocument(() => {
    window.__P = [];
    const was = WebGL2RenderingContext.prototype.linkProgram;
    WebGL2RenderingContext.prototype.linkProgram = function (pr) { window.__P.push(pr); return was.call(this, pr); };
  });
  p.on("pageerror", (e) => console.log("PAGE ERROR", e.message));
  await p.goto(`${base}/story/?at=${P}&freeze=1&hud=0&set=full&codec=${codec}`, { waitUntil: "domcontentloaded" });
  const ok = await p.waitForFunction(() => { const s = window.__story?.state(); return s && ["film", "still"].includes(s.kind) && !s.fading && Math.abs(s.shown - s.wanted) < 0.1 && window.__story.frames() > 20; }, { timeout: 30000, polling: 60 }).then(() => true, () => false);
  await new Promise((r) => setTimeout(r, 900));
  const r = await look(p);
  if (!usual) { usual = r; console.log(k, "the first", JSON.stringify({ dpr: r.dpr, in: r.in, canvas: r.canvas })); }
  const odd = most(r.screen, usual.screen) > 1.5;
  if (k) console.log(k, ok ? "" : "NEVER THERE", odd ? "ODD" : "like the first", "screen", apart(r.screen, usual.screen, 3), "| texture", apart(r.texture, usual.texture, 1));
  if (odd) {
    console.log("  uniforms that differ:", Object.keys(r.uni).filter((q) => r.uni[q] !== usual.uni[q]).map((q) => `${q}: ${r.uni[q]} (${usual.uni[q]})`).join("; "));
    console.log("  textures:", JSON.stringify(r.sum), JSON.stringify(usual.sum));
  }
  if (odd && caught < 1) {
    caught++;
    await p.screenshot({ path: "C:/Nerodyn/story-film/player/shots/caught.png" });
    console.log("  its state", JSON.stringify(r.s), "\n  the first's", JSON.stringify(usual.s));
    console.log("  frames held round it:", await p.evaluate(() => { const q = window.__story.player; return JSON.stringify([...q.proj.held.keys()].sort((a, b) => a - b).slice(0, 80)); }));
  }
  await p.close();
}
clearTimeout(enough);
await b.close();
process.exit(0);
