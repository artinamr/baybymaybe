// What a browser says of itself about the film's streams.
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const which = process.argv[2] ?? "firefox";
const b = await puppeteer.launch(which === "firefox" ? { browser: "firefox", executablePath: "C:/Nerodyn/tools/browsers/firefox/win64-stable_162.0.2/core/firefox.exe", headless: true } : { browser: "chrome", executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"] });
const enough = setTimeout(async () => { console.log("time's up"); await b.close(); process.exit(1); }, 40000);
const p = await b.newPage();
await p.goto("http://127.0.0.1:3151/story/film.json");
console.log(which, "\n" + await p.evaluate(async () => {
  const out = [];
  for (const [name, codec, type] of [["av1", "av01.0.12M.10", "video/mp4; codecs=\"av01.0.12M.10\""], ["h264", "avc1.64002a", "video/mp4; codecs=\"avc1.64002a\""], ["hevc", "hev1.2.4.L153.B0", "video/mp4; codecs=\"hev1.2.4.L153.B0\""]])
    for (const [w, h] of [[1920, 1152], [1280, 768]]) {
      const c = await navigator.mediaCapabilities.decodingInfo({ type: "file", video: { contentType: type, width: w, height: h, bitrate: 6e6, framerate: 60 } }).catch((e) => ({ err: e.message }));
      const r = {};
      for (const hw of ["prefer-hardware", "prefer-software", "no-preference"]) r[hw] = (await VideoDecoder.isConfigSupported({ codec, codedWidth: w, codedHeight: h, hardwareAcceleration: hw }).catch((e) => ({ supported: e.message }))).supported;
      out.push(`${name} ${w}: ${JSON.stringify({ supported: c.supported, smooth: c.smooth, efficient: c.powerEfficient, err: c.err })} ${JSON.stringify(r)}`);
    }
  return out.join("\n");
}));
clearTimeout(enough);
await b.close();
process.exit(0);
