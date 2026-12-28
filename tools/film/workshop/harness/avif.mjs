import fs from "node:fs";
import { open } from "./chrome.mjs";
const D = "C:/Nerodyn/story-film/player/avif/";
const { cols, kinds } = JSON.parse(fs.readFileSync(D + "chart.json", "utf8"));
const { b, p } = await open({ w: 600, h: 600 });
await p.goto("http://127.0.0.1:3144/m/components/story/film/ease.js");
for (const k of [...kinds, "chart"]) {
  const f = k === "chart" ? "chart.png" : k + ".avif";
  const b64 = fs.readFileSync(D + f).toString("base64");
  const r = await p.evaluate(async (b64, type, cols) => {
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const img = await createImageBitmap(new Blob([bytes], { type }), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
    const gl = new OffscreenCanvas(8, 8).getContext("webgl2");
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    const d = new Uint8Array(512 * 512 * 4);
    gl.readPixels(0, 0, 512, 512, gl.RGBA, gl.UNSIGNED_BYTE, d);
    const out = [0, 0, 0], grey = [0, 0, 0, 0];
    cols.forEach((c, i) => {
      const x0 = (i % 8) * 64 + 16, y0 = Math.floor(i / 8) * 64 + 16;
      const m = [0, 0, 0];
      for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) for (let j = 0; j < 3; j++) m[j] += d[((y0 + y) * 512 + x0 + x) * 4 + j] / 1024;
      const e = m.map((v, j) => v - c[j]);
      const y = e[0] * 0.2126 + e[1] * 0.7152 + e[2] * 0.0722;
      out[0] += y / cols.length; out[1] += (e[2] - y) / 1.8556 / cols.length; out[2] += (e[0] - y) / 1.5748 / cols.length;
      if (c[0] === c[1] && c[1] === c[2]) { grey[3]++; for (let j = 0; j < 3; j++) grey[j] += e[j]; }
    });
    return { off: out.map((v) => +v.toFixed(3)), greys: grey.slice(0, 3).map((v) => +(v / grey[3]).toFixed(3)) };
  }, b64, k === "chart" ? "image/png" : "image/avif", cols);
  console.log("Chrome", k, "light, Cb, Cr off by", JSON.stringify(r.off), " greys (r, g, b) off by", JSON.stringify(r.greys));
}
await b.close();
