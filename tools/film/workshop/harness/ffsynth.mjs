// A picture made by hand (I420, NV12; 709, limited) through Firefox's (or Chrome's) way to a texture: is it the same as a decoded one's?
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const which = process.argv[2] ?? "firefox";
const b = await puppeteer.launch(which === "firefox" ? { browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true } : { browser: "chrome", executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 40000);
const p = await b.newPage();
await p.goto("http://127.0.0.1:3147/story/film.json");
console.log(which, await p.evaluate(() => {
  const c = document.createElement("canvas");
  const gl = c.getContext("webgl2");
  const t = gl.createTexture(), f = gl.createFramebuffer();
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  const out = [];
  const space = { primaries: "bt709", transfer: "bt709", matrix: "bt709", fullRange: false };
  for (const kind of ["I420", "NV12"])
    for (const [w, h] of [[64, 64], [1920, 1152]])
      for (const [Y, U, V] of [[92, 202, 131], [128, 90, 150], [126, 128, 128]]) {
        const n = w * h, d = new Uint8Array((n * 3) / 2);
        d.fill(Y, 0, n);
        if (kind === "I420") { d.fill(U, n, n * 1.25); d.fill(V, n * 1.25); }
        else for (let i = n; i < n * 1.5; i += 2) { d[i] = U; d[i + 1] = V; }
        let v;
        try {
          v = new VideoFrame(d, { format: kind, codedWidth: w, codedHeight: h, timestamp: 0, colorSpace: space });
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, v);
          gl.bindFramebuffer(gl.FRAMEBUFFER, f);
          gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
          const px = new Uint8Array(4);
          gl.readPixels(30, 30, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
          const [y, u, r] = [(Y - 16) * 255 / 219, (U - 128) * 255 / 224, (V - 128) * 255 / 224];
          out.push(`${kind} ${w}: ${Y},${U},${V} -> ${[...px.slice(0, 3)]}, should be ${[y + 1.5748 * r, y - 0.1873 * u - 0.4681 * r, y + 1.8556 * u].map((x) => x.toFixed(1))} (${v.format})`);
        } catch (e) { out.push(`${kind} ${w}: ${e.message}`); }
        v?.close();
      }
  return out.join("\n");
}));
clearTimeout(enough);
await b.close();
process.exit(0);
