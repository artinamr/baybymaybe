// A static server for a Next export, with gzip like GitHub Pages (so byte
// comparisons look like the live site's), directory index.html, and the
// export's 404.html for unknown paths. Cache-Control: no-store.
// It re-reads every file per request, so a rebuild needs no restart.
// usage: node tools/qa/serve.mjs <dir> <port> [--nogzip]
//   e.g. node tools/qa/serve.mjs out 3100   (run it in the background)
// (Round 30's copy lived in C:/Nerodyn/wt/bin; this one is the same script.
// tools/qa/serve-out.mjs is the older server without gzip.)
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const [, , dirArg, portArg, flag] = process.argv;
const ROOT = path.resolve(dirArg || "out");
const PORT = +(portArg || 3100);
const GZIP = flag !== "--nogzip";
const TYPES = {
  ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8", ".json": "application/json", ".txt": "text/plain; charset=utf-8", ".xml": "application/xml",
  ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".avif": "image/avif",
  ".gif": "image/gif", ".ico": "image/x-icon", ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".mp4": "video/mp4",
  ".webm": "video/webm", ".webmanifest": "application/manifest+json", ".glb": "model/gltf-binary", ".bin": "application/octet-stream",
  ".wasm": "application/wasm", ".pdf": "application/pdf",
};
const COMPRESSIBLE = /^(text\/|application\/(json|xml|manifest\+json|javascript)|image\/svg)/;

function resolveFile(urlPath) {
  let p = decodeURIComponent(urlPath.split("?")[0].split("#")[0]);
  p = path.normalize(p).replace(/^([/\\])+/, "");
  let f = path.join(ROOT, p);
  if (!f.startsWith(ROOT)) return null;
  try {
    const st = fs.statSync(f);
    if (st.isDirectory()) f = path.join(f, "index.html");
  } catch {
    if (fs.existsSync(f + ".html")) f = f + ".html";
  }
  return fs.existsSync(f) && fs.statSync(f).isFile() ? f : null;
}

http
  .createServer((req, res) => {
    let file = resolveFile(req.url || "/");
    let status = 200;
    if (!file) {
      status = 404;
      file = fs.existsSync(path.join(ROOT, "404.html")) ? path.join(ROOT, "404.html") : null;
      if (!file) {
        res.writeHead(404).end("not found");
        return;
      }
    }
    const type = TYPES[path.extname(file).toLowerCase()] || "application/octet-stream";
    const headers = { "Content-Type": type, "Cache-Control": "no-store", "Access-Control-Allow-Origin": "*" };
    const body = fs.readFileSync(file);
    if (GZIP && COMPRESSIBLE.test(type) && /\bgzip\b/.test(req.headers["accept-encoding"] || "")) {
      const z = zlib.gzipSync(body, { level: 6 });
      headers["Content-Encoding"] = "gzip";
      headers["Content-Length"] = z.length;
      headers["Vary"] = "Accept-Encoding";
      res.writeHead(status, headers);
      res.end(req.method === "HEAD" ? undefined : z);
    } else {
      headers["Content-Length"] = body.length;
      res.writeHead(status, headers);
      res.end(req.method === "HEAD" ? undefined : body);
    }
  })
  .listen(PORT, "127.0.0.1", () => console.log(`serving ${ROOT} on http://127.0.0.1:${PORT}${GZIP ? " (gzip)" : ""}`));
