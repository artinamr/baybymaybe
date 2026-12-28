// What this machine's Chrome can decode, and the graphics limits it reports.
import http from "node:http";
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const srv = http.createServer((q, r) => (r.setHeader("content-type", "text/html"), r.end("<!doctype html><title>probe</title>"))).listen(3149);
const browser = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1536,864"], defaultViewport: { width: 1536, height: 864, deviceScaleFactor: 1.25 } });
const page = await browser.newPage();
await page.goto("http://localhost:3149/");
const out = await page.evaluate(async () => {
  const o = { ua: navigator.userAgent, cores: navigator.hardwareConcurrency, mem: navigator.deviceMemory, secure: isSecureContext };
  const gl = document.createElement("canvas").getContext("webgl2");
  const dbg = gl.getExtension("WEBGL_debug_renderer_info");
  o.renderer = gl.getParameter(dbg ? dbg.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
  o.maxTex = gl.getParameter(gl.MAX_TEXTURE_SIZE);
  o.layers = gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS);
  o.ext = gl.getSupportedExtensions();
  o.codecs = {};
  for (const codec of ["avc1.640028", "avc1.64002a", "avc1.640032", "avc1.640033", "av01.0.08M.08", "av01.0.09M.08", "av01.0.12M.08", "vp09.00.40.08", "hvc1.1.6.L123.B0"])
    for (const hw of ["prefer-hardware", "prefer-software", "no-preference"]) {
      try {
        const s = await VideoDecoder.isConfigSupported({ codec, codedWidth: 1920, codedHeight: 1152, hardwareAcceleration: hw, optimizeForLatency: true });
        o.codecs[`${codec} ${hw}`] = s.supported;
      } catch (e) {
        o.codecs[`${codec} ${hw}`] = String(e);
      }
    }
  o.media = {};
  for (const [n, c] of [["av1", 'video/mp4; codecs="av01.0.08M.08"'], ["h264", 'video/mp4; codecs="avc1.640028"']])
    o.media[n] = await navigator.mediaCapabilities.decodingInfo({ type: "file", video: { contentType: c, width: 1920, height: 1152, bitrate: 4e6, framerate: 156 } }).then((i) => ({ supported: i.supported, smooth: i.smooth, powerEfficient: i.powerEfficient }));
  return o;
});
console.log(JSON.stringify(out, null, 1));
await browser.close();
srv.close();
