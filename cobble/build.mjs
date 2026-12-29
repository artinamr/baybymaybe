// Builds the whole site into dist/: plain HTML, CSS inside each page, one small script and
// one that is fetched only when the moving parts are wanted.
//
//   node build.mjs            build
//   node build.mjs --watch    build, serve on :4400, build again on every change
//   node build.mjs --serve    build and serve
//
//   BASE_PATH=/cobble/   if it isn't served from the root of a domain
//   SITE_URL=https://…   the address it will live at (canonical, share card, sitemap)
//   NOINDEX=1            a preview: out of search, and with rules for its host (host/)
import { createHash } from "node:crypto";
import { cp, mkdir, readdir, readFile, rm, writeFile, watch } from "node:fs/promises";
import { createServer } from "node:http";
import { existsSync, readdirSync } from "node:fs";
import { gzipSync } from "node:zlib";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import * as esbuild from "esbuild";

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const at = (...p) => path.join(ROOT, ...p);
const BASE = `/${(process.env.BASE_PATH ?? "").replace(/^\/|\/$/g, "")}/`.replace("//", "/");
const URL_ = (process.env.SITE_URL ?? "https://www.cobble.video").replace(/\/$/, "");
const NOINDEX = process.env.NOINDEX === "1";
const args = new Set(process.argv.slice(2));
const DEV = args.has("--watch");
// The working copy has its own folder, so it can never be put online by mistake. These two are
// emptied before each build. Any other folder has to start out empty.
const OUT = process.env.OUT_DIR ? path.resolve(process.env.OUT_DIR) : DEV ? at("node_modules/.cache/dev") : at("dist");
if (process.env.OUT_DIR && existsSync(OUT) && readdirSync(OUT).length) { console.error(`${OUT} isn't empty, so nothing was built. Name a new folder.`); process.exit(1); }

const css = async (...names) => {
  const src = (await Promise.all(names.map((n) => readFile(at("src/css", n), "utf8")))).join("\n");
  const { code } = await esbuild.transform(src, { loader: "css", minify: true, target: ["chrome111", "safari16.4", "firefox121"] });
  // The addresses in the styles are written from the site's root.
  return code.trim().replace(/url\("?(fonts|img)\//g, (_, d) => `url(${BASE}${d}/`).replace(/url\((\/[^")]+)"\)/g, "url($1)");
};

/** Pictures and videos keep their names, so their addresses end in a mark made from what is in
 *  them. A browser, or a chat that has unfolded the link before, can hold on to them for as long
 *  as it likes and still never shows an old one with a new page. */
const mark = async () => {
  const all = createHash("sha256");
  for (const f of ["og.jpg", ...(await Promise.all(["img", "video"].map(async (d) => (await readdir(at("public", d))).sort().map((x) => `${d}/${x}`)))).flat()]) all.update(f).update(await readFile(at("public", f)));
  return all.digest("hex").slice(0, 8);
};

let n = 0;
async function build() {
  const t = performance.now();
  // Pages and copy are modules: a fresh query string loads the latest version of each one
  // when watching (esbuild bundles them first so what they import is fresh too).
  const bundled = await esbuild.build({ entryPoints: [at("src/pages/index.mjs")], bundle: true, format: "esm", platform: "node", write: false, logLevel: "silent" });
  const tmp = at("node_modules/.cache", `pages-${process.pid}-${n++}.mjs`);
  await mkdir(path.dirname(tmp), { recursive: true });
  await writeFile(tmp, bundled.outputFiles[0].text);
  const { pages, files } = await import(pathToFileURL(tmp).href);
  await rm(tmp);

  // Everything is made first and only then put in the folder, so a mistake leaves the last
  // good build where it was.
  const MARK = await mark(), media = new RegExp(`${BASE}(?:img|video)/[\\w-]+\\.(?:webp|mp4)|/og\\.jpg`, "g");
  const js = await esbuild.build({
    entryPoints: { main: at("src/js/main.js"), plain: at("src/js/plain.js") },
    bundle: true, format: "esm", splitting: true, minify: !DEV, sourcemap: DEV ? "inline" : false,
    target: ["chrome111", "safari16.4", "firefox121"],
    outdir: path.join(OUT, "js"), entryNames: "[name]-[hash]", chunkNames: "[name]-[hash]",
    define: { __BASE__: JSON.stringify(BASE), __MARK__: JSON.stringify(MARK), __DEV__: String(DEV) }, loader: { ".glsl": "text" },
    metafile: true, write: false, logLevel: "warning",
  });
  if (!DEV && js.warnings.length) throw new Error(js.warnings.map((w) => `${w.location?.file}:${w.location?.line} ${w.text}`).join("\n"));
  const chunk = (name) => {
    const hit = Object.entries(js.metafile.outputs).find(([f, o]) => o.entryPoint && path.basename(f).startsWith(`${name}-`));
    if (!hit) throw new Error(`no script called ${name}`);
    return `${BASE}js/${path.basename(hit[0])}`;
  };

  const styles = { home: await css("base.css", "home.css", "dock.css"), plain: await css("base.css", "plain.css") };
  const ctx = { url: URL_, base: BASE, noindex: NOINDEX, css: styles, script: (name) => `<script type="module" src="${chunk(name)}"></script>` };
  const made = new Map();
  for (const p of pages(ctx)) {
    const html = p.html.replaceAll("{{base}}", BASE).replace(media, `$&?${MARK}`);
    const left = html.match(/\{\{\w+\}\}|undefined|\[object Object\]/);
    if (left) throw new Error(`${p.file}: "${left[0]}" left in the page`);
    made.set(p.file, html);
  }
  for (const f of js.outputFiles) made.set(`js/${path.basename(f.path)}`, f.contents);
  const sizes = [...made].map(([f, body]) => [f, body.length, gzipSync(body).length]);
  for (const [f, text] of Object.entries(files(ctx))) made.set(f, text);

  await rm(OUT, { recursive: true, force: true });
  await mkdir(OUT, { recursive: true });
  // Google’s proof that a site is Cobble’s belongs on Cobble’s own address only.
  await cp(at("public"), OUT, { recursive: true, filter: (f) => !(NOINDEX && /google\w+\.html$/.test(f)) });
  for (const [f, body] of made) {
    await mkdir(path.dirname(path.join(OUT, f)), { recursive: true });
    await writeFile(path.join(OUT, f), body);
  }
  if (!args.has("--quiet")) {
    for (const [f, a, b] of sizes) console.log(`${f.padEnd(34)}${(a / 1024).toFixed(1).padStart(8)} KB ${(b / 1024).toFixed(1).padStart(8)} KB gz`);
  }
  console.log(`built in ${Math.round(performance.now() - t)} ms → ${path.relative(process.cwd(), OUT) || "."}`);
}

const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".ico": "image/x-icon", ".woff2": "font/woff2", ".mp4": "video/mp4", ".txt": "text/plain; charset=utf-8", ".xml": "application/xml", ".webmanifest": "application/manifest+json", ".json": "application/json" };
/** Serves dist/ the way a static host does: gzip, byte ranges for the video, the 404 page. */
export function serve(dir = OUT, port = 4400) {
  const answer = async (req, res) => {
    let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
    if (BASE !== "/" && p.startsWith(BASE)) p = p.slice(BASE.length - 1);
    let f = path.join(dir, path.normalize(p));
    if (!f.startsWith(dir)) return res.writeHead(403).end();
    if (f.endsWith(path.sep) || (existsSync(f) && !path.extname(f))) f = path.join(f, "index.html");
    let code = 200;
    if (!existsSync(f)) { f = path.join(dir, "404.html"); code = 404; }
    const type = TYPES[path.extname(f)] ?? "application/octet-stream";
    const body = await readFile(f);
    const head = { "content-type": type, "cache-control": DEV || type.startsWith("text/html") ? "no-cache" : "public, max-age=31536000", "accept-ranges": "bytes" };
    const range = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range ?? "");
    if (range) {
      const a = +range[1], b = range[2] ? Math.min(+range[2], body.length - 1) : body.length - 1;
      return res.writeHead(206, { ...head, "content-range": `bytes ${a}-${b}/${body.length}`, "content-length": b - a + 1 }).end(body.subarray(a, b + 1));
    }
    if (/text|javascript|json|xml|svg/.test(type) && /gzip/.test(req.headers["accept-encoding"] ?? "")) return res.writeHead(code, { ...head, "content-encoding": "gzip", vary: "accept-encoding" }).end(gzipSync(body));
    res.writeHead(code, { ...head, "content-length": body.length }).end(body);
  };
  // A bad address, or a file that is being built again right now, is no reason to stop.
  const server = createServer((req, res) => { answer(req, res).catch(() => { if (!res.headersSent) res.writeHead(500); res.end(); }); });
  server.listen(port, () => console.log(`http://localhost:${port}${BASE}`));
  return server;
}

if (!process.env.SERVE_ONLY) await build();         // tests/serve.mjs serves what is there
if (args.has("--watch") || args.has("--serve")) serve(OUT, Number(process.env.PORT ?? 4400));
if (DEV) {
  // One build at a time; a change during one starts another when it is done.
  let timer, busy = false, more = false;
  const go = async () => { if (busy) { more = true; return; } busy = true; await build().catch((e) => console.error(e.message)); busy = false; if (more) { more = false; go(); } };
  const again = () => { clearTimeout(timer); timer = setTimeout(go, 80); };
  // Folder by folder: watching a whole tree at once loses a file when an editor saves it by
  // putting a new one in its place. (A new folder is noticed after a restart.)
  const dirs = (d) => [d, ...readdirSync(d, { withFileTypes: true }).filter((e) => e.isDirectory()).flatMap((e) => dirs(path.join(d, e.name)))];
  for (const d of ["src", "public"].flatMap((x) => dirs(at(x)))) (async () => { for await (const _ of watch(d)) again(); })();
}
