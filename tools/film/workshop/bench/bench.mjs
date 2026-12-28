import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import puppeteer from "file:///C:/Nerodyn/wt/story/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const ROOT = "C:/Nerodyn/story-film/player";
const srv = http.createServer((q, r) => {
  const f = path.join(ROOT, decodeURIComponent(new URL(q.url, "http://x").pathname));
  if (!fs.existsSync(f)) return r.writeHead(404).end();
  r.setHeader("content-type", f.endsWith(".html") ? "text/html" : "application/octet-stream");
  fs.createReadStream(f).pipe(r);
}).listen(3142);
const tests = JSON.parse(process.argv[2]);
const b = await puppeteer.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: true, protocolTimeout: 600000, args: ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--window-size=1920,1080"], defaultViewport: { width: 1920, height: 1080, deviceScaleFactor: 1 } });
const p = await b.newPage();
p.on("pageerror", (e) => console.log("ERROR", e.message));
await p.goto("http://127.0.0.1:3142/bench/bench.html");
await p.waitForFunction("window.ready");
for (const [file, codec, opts] of tests) {
  const r = await p.evaluate((f, c, o) => window.bench(f, c, o), file, codec, opts);
  const { cs, coded, ...rest } = r;
  console.log(JSON.stringify(opts), JSON.stringify(rest));
  if (opts.show) console.log(JSON.stringify({ cs, coded }));
}
await b.close();
srv.close();
process.exit(0);
