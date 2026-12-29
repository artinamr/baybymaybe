// server.mjs <dir> <port> <log file>: the page as GitHub Pages serves it, with a probe in it that reports to /log
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import zlib from "node:zlib";
const [, , dir, port, log] = process.argv; const ROOT = path.resolve(dir);
const T = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".avif": "image/avif", ".ico": "image/x-icon", ".woff2": "font/woff2", ".mp4": "video/mp4" };
http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split("?")[0]);
  if (u === "/log") { let b = ""; q.on("data", (d) => (b += d)); q.on("end", () => { fs.appendFileSync(log, b + "\n"); r.writeHead(204).end(); }); return; }
  let f = u === "/probe.js" ? path.resolve("probe.js") : path.join(ROOT, u);
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
  if (!fs.existsSync(f)) { fs.appendFileSync(log, JSON.stringify({ tag: "server", k: "404", v: u }) + "\n"); r.writeHead(404).end("no"); return; }
  const type = T[path.extname(f).toLowerCase()] ?? "application/octet-stream"; const h = { "Content-Type": type, "Cache-Control": "max-age=600", "Accept-Ranges": "bytes" };
  let b = fs.readFileSync(f);
  if (u.startsWith("/story") && f.endsWith("index.html")) b = Buffer.from(b.toString("utf8").replace("<head>", '<head><script src="/probe.js"></script>'));
  const p = /^bytes=(\d+)-(\d*)$/.exec(q.headers.range ?? "");
  if (p) { const a = +p[1], e = Math.min(b.length - 1, p[2] ? +p[2] : b.length - 1); r.writeHead(206, { ...h, "Content-Range": `bytes ${a}-${e}/${b.length}`, "Content-Length": e - a + 1 }); return void r.end(b.subarray(a, e + 1)); }
  if (/^text|json|svg/.test(type) && /gzip/.test(q.headers["accept-encoding"] ?? "")) { b = zlib.gzipSync(b); h["Content-Encoding"] = "gzip"; }
  h["Content-Length"] = b.length; r.writeHead(200, h); r.end(b);
}).listen(+port, () => console.log("up on", port));
