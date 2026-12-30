// A static server for a Next export, with gzip like GitHub Pages (so byte
// comparisons look like the live site's), directory index.html, and the
// export's 404.html for unknown paths. Cache-Control: no-store.
// It re-reads every file per request, so a rebuild needs no restart.
// usage: node tools/qa/serve.mjs <dir> <port> [--nogzip] [--noranges] [--keep] [--over <dir>]
//   e.g. node tools/qa/serve.mjs out 3100   (run it in the background)
// --over: a file that is there is served instead of the export's own. With
// `--over public`, a film encoded after the build (tools/film/encode.py) plays
// without another one.
// --keep: browsers may keep what they get for ten minutes, as GitHub Pages says
// (only then do they also keep a page that was left, for whoever goes back).
// --noranges: a request for a part of a file is answered with all of it, as
// some hosts do.
// (Round 30's copy lived in C:/Nerodyn/wt/bin; this one is the same script.
// tools/qa/serve-out.mjs is the older server without gzip.)
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const [, , dirArg, portArg, ...flags] = process.argv;
const ROOT = path.resolve(dirArg || "out");
const PORT = +(portArg || 3100);
const GZIP = !flags.includes("--nogzip");
const RANGES = !flags.includes("--noranges");
const CACHE = flags.includes("--keep") ? "max-age=600" : "no-store";
const OVER = flags.includes("--over") ? path.resolve(flags[flags.indexOf("--over") + 1]) : null;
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
  if (OVER) {
    const o = path.join(OVER, p);
    if (o.startsWith(OVER) && fs.existsSync(o) && fs.statSync(o).isFile()) return o;
  }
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
    const headers = { "Content-Type": type, "Cache-Control": CACHE, "Access-Control-Allow-Origin": "*" };
    const part = RANGES && /^bytes=(\d+)-(\d*)$/.exec(req.headers.range || "");
    if (part && status === 200) {
      const size = fs.statSync(file).size;
      const a = +part[1];
      const b = Math.min(size - 1, part[2] ? +part[2] : size - 1);
      res.writeHead(206, { ...headers, "Accept-Ranges": "bytes", "Content-Range": `bytes ${a}-${b}/${size}`, "Content-Length": b - a + 1 });
      if (req.method === "HEAD") return void res.end();
      return void fs.createReadStream(file, { start: a, end: b }).on("error", () => res.destroy()).pipe(res);
    }
    if (type.startsWith("video/") && RANGES) headers["Accept-Ranges"] = "bytes";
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
