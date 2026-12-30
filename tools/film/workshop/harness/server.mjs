// The player on its own, straight from its TypeScript (no site build): http://127.0.0.1:3141/
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const W = "C:/Nerodyn/wt/story";
const require = createRequire(W + "/package.json");
const ts = require("typescript");
const cache = new Map();
const HTML = `<!doctype html><meta charset="utf-8"><title>film</title>
<style>html,body{margin:0;background:#050507;color:#fff;font:14px sans-serif}#st-stage{position:fixed;inset:0;background:#050507}
.st-film{position:absolute;inset:0;touch-action:pan-y}.st-film canvas,.st-film video{position:absolute;inset:0;display:block;width:100%;height:100%;object-fit:cover}
.st-track{height:calc(29.6 * var(--st-vh, 100vh));pointer-events:none}.after{height:200vh;background:#f6f5f2}</style>
<div id="st-stage"><div class="st-film"></div></div><div class="st-track"></div><div class="after"></div>
<script type="module">
import { run } from "/m/components/story/film/run.js";
import { film, events } from "/m/components/story/store.js";
document.documentElement.dataset.st = "door";
const q = new URLSearchParams(location.search);
film.reduced = q.has("reduced");
window.T0 = performance.now();
events.on("ready", () => { window.READY = performance.now() - window.T0; if (!q.has("door")) { film.started = true; document.documentElement.dataset.st = "film"; events.emit("start"); } });
events.on("failed", () => { window.FAILED = true; });
window.film = film; window.events = events;
window.stop = run(document.querySelector(".st-film"));
</script>`;
function mod(file) {
  const st = fs.statSync(file).mtimeMs;
  const c = cache.get(file);
  if (c && c.st === st) return c.js;
  let js = ts.transpileModule(fs.readFileSync(file, "utf8"), { compilerOptions: { target: "ES2022", module: "ESNext", jsx: "react-jsx" }, fileName: file }).outputText;
  js = js.replace(/process\.env\.NEXT_PUBLIC_FILM_BASE/g, JSON.stringify(process.env.FILM_BASE || "")).replace(/process\.env\.NEXT_PUBLIC_BASE_PATH/g, '""')
    .replace(/from "(\.[^"]*)"/g, 'from "$1.js"')
    .replace(/from "@\/([^"]*)"/g, 'from "/m/$1.js"')
    .replace(/from "lenis"/g, 'from "/lenis.mjs"');
  cache.set(file, { st, js });
  return js;
}
const port = Number(process.argv[2] || 3141);
const FILM = process.argv[3] || path.join(W, "public"); // the folder that holds story/film.json
http.createServer((q, r) => {
  const p = decodeURIComponent(new URL(q.url, "http://x").pathname);
  const send = (type, body) => (r.writeHead(200, { "content-type": type, "cache-control": "no-store" }), r.end(body));
  try {
    if (p === "/" || p === "/story/") return send("text/html", HTML);
    if (p === "/favicon.ico") return r.writeHead(204).end();
    if (p === "/lenis.mjs") return send("text/javascript", fs.readFileSync(W + "/node_modules/lenis/dist/lenis.mjs"));
    if (p.startsWith("/m/")) {
      const base = path.join(W, p.slice(3).replace(/\.js$/, ""));
      const f = [base + ".ts", base + ".tsx"].find((x) => fs.existsSync(x));
      return f ? send("text/javascript", mod(f)) : r.writeHead(404).end();
    }
    if (p.startsWith("/story/")) {
      const f = path.join(FILM, p);
      if (!fs.existsSync(f)) return r.writeHead(404).end();
      const type = f.endsWith(".json") ? "application/json" : f.endsWith(".mp4") ? "video/mp4" : f.endsWith(".avif") ? "image/avif" : "application/octet-stream";
      const size = fs.statSync(f).size;
      const m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || "");
      if (m) {
        const a = +m[1], b = m[2] ? +m[2] : size - 1;
        r.writeHead(206, { "content-type": type, "content-range": `bytes ${a}-${b}/${size}`, "content-length": b - a + 1, "accept-ranges": "bytes" });
        return fs.createReadStream(f, { start: a, end: b }).pipe(r);
      }
      r.writeHead(200, { "content-type": type, "content-length": size, "accept-ranges": "bytes", "cache-control": f.endsWith(".json") ? "no-cache" : "public, max-age=600" });
      return fs.createReadStream(f).pipe(r);
    }
    r.writeHead(404).end();
  } catch (e) {
    r.writeHead(500).end(String(e));
    console.error(e);
  }
}).listen(port, "127.0.0.1", () => console.log("harness on", port));
