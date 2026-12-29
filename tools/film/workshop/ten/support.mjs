// support.mjs: which codecs a browser says it decodes with WebCodecs, and whether by the card.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const EXES = { chrome: "C:/Program Files/Google/Chrome/Application/chrome.exe", edge: "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" };
for (const [name, executablePath] of Object.entries(EXES)) {
  const b = await puppeteer.launch({ executablePath, headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--no-first-run"] });
  try {
    const p = await b.newPage();
    await p.goto("http://localhost:3146/robots.txt");
    const r = await p.evaluate(async () => {
      const L = { "h264 high 8 bit": "avc1.64002a", "h264 high 10": "avc1.6e002a", "av1 8 bit": "av01.0.09M.08", "av1 10 bit": "av01.0.09M.10", "hevc 8 bit": "hvc1.1.6.L123.B0", "hevc 10 bit": "hvc1.2.4.L123.B0", "vp9 10 bit": "vp09.02.41.10" };
      const out = [navigator.userAgent.match(/(Edg|Chrome)\/[\d.]+/g).join(" ")];
      for (const [k, codec] of Object.entries(L)) {
        const ask = async (h) => { try { return (await VideoDecoder.isConfigSupported({ codec, codedWidth: 1920, codedHeight: 1152, ...(h ? { hardwareAcceleration: h } : {}) })).supported; } catch (e) { return String(e).slice(0, 40); } };
        let i = {};
        try { i = await navigator.mediaCapabilities.decodingInfo({ type: "file", video: { contentType: `video/mp4; codecs="${codec}"`, width: 1920, height: 1152, bitrate: 6e6, framerate: 60 } }); } catch {}
        out.push(`${k.padEnd(16)} decoder ${await ask()}; by the card ${await ask("prefer-hardware")}, by the processor ${await ask("prefer-software")}; smooth ${i.smooth}, efficient ${i.powerEfficient}`);
      }
      return out;
    });
    console.log(name + ": " + r.join("\n  "));
  } finally { await b.close(); }
}
