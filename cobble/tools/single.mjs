// The whole home page as one file you can send to someone and open with a double click.
// For looking at, not for putting online: it is about ten times the size of the real page.
//
// usage: npm run single      → preview/cobble.html
import { mkdir, readFile, readdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as esbuild from "esbuild";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const at = (...p) => path.join(ROOT, ...p);
const LIVE = "https://www.cobble.video/";           // where the links to the other pages go
const TYPE = { ".webp": "image/webp", ".png": "image/png", ".svg": "image/svg+xml", ".ico": "image/x-icon", ".woff2": "font/woff2", ".mp4": "video/mp4" };
const base64 = async (f) => (await readFile(at("public", f))).toString("base64");
const data = async (f) => `data:${TYPE[path.extname(f)]};base64,${await base64(f)}`;
const swap = async (s, re, fn) => { const hits = [...s.matchAll(re)]; const to = await Promise.all(hits.map((m) => fn(...m))); let i = 0; return s.replace(re, () => to[i++]); };

let html = await readFile(at("dist/index.html"), "utf8");
if (!html.includes('src="/js/main-')) throw new Error("build it for the root of a domain first: npm run single");
html = html.replace(/\.(webp|mp4)\?\w+/g, ".$1");           // nothing to keep apart in one file

// Pictures the styles and the script use are kept once, as variables, and both read them from there.
const scripts = (await Promise.all((await readdir(at("src/js"))).map((f) => readFile(at("src/js", f), "utf8")))).join("\n");
const asked = [...scripts.matchAll(/\b(?:image|picture)\("([\w-]+)"\)/g)].map((m) => `img/${m[1]}.webp`);
const kept = [...new Set([...[...html.matchAll(/url\(\/(img\/[\w-]+\.webp)\)/g)].map((m) => m[1]), ...asked])];
const name = (f) => `--f-${path.basename(f, ".webp")}`;
html = html.replace(/url\(\/(img\/[\w-]+\.webp)\)/g, (_, f) => `var(${name(f)})`);
html = await swap(html, /url\(\/(fonts\/[\w-]+\.woff2)\)/g, async (_, f) => `url(${await data(f)})`);
html = html.replace("<style>", `<style>:root{${(await Promise.all(kept.map(async (f) => `${name(f)}:url(${await data(f)})`))).join(";")}}`);

// Everything else goes where it is used.
html = html.replace(/<link rel="preload"[^>]*>\n?/g, "").replace(/<link rel="(?:canonical|apple-touch-icon)"[^>]*>\n?/g, "").replace(/<link rel="icon" href="\/favicon\.ico"[^>]*>\n?/, "").replace("</title>", "</title>\n<meta name=\"robots\" content=\"noindex\">");
html = html.replace(/ srcset="[^"]*" sizes="[^"]*"/g, "");
html = await swap(html, /(src|poster|href)="\/((?:img\/[\w-]+\.webp)|icon\.svg)"/g, async (_, a, f) => `${a}="${await data(f)}"`);
html = html.replace(/ (src|data-src)="\/(video\/[\w-]+\.mp4)"/g, (_, a, f) => ` data-file="${path.basename(f, ".mp4")}"${a === "data-src" ? ' data-src=""' : ""}`);
html = html.replace(/href="\/((?:privacy|terms|support|delete-data)?)"/g, (_, p) => (p ? `href="${LIVE}${p}"` : 'href="#top"'));

// One script instead of three.
const js = await esbuild.build({
  entryPoints: [at("src/js/main.js")], bundle: true, format: "esm", minify: true, write: false,
  target: ["chrome111", "safari16.4", "firefox121"], define: { __BASE__: JSON.stringify(LIVE), __DEV__: "false" }, loader: { ".glsl": "text" },
  plugins: [{ name: "inside", setup(b) { b.onLoad({ filter: /[\\/]pictures\.js$/ }, () => ({ contents: `export const picture = (name) => getComputedStyle(document.documentElement).getPropertyValue("--f-" + name).trim().replace(/^url\\(["']?|["']?\\)$/g, ""); export const film = (name) => window.cobbleFile(name);` })); } }],
});
const videos = (await readdir(at("public/video"))).filter((f) => f.endsWith(".mp4"));
const boot = `window.cobbleFile = (name) => {
  const s = atob(document.getElementById("file-" + name).textContent), b = new Uint8Array(s.length);
  for (let i = 0; i < b.length; i++) b[i] = s.charCodeAt(i);
  return URL.createObjectURL(new Blob([b], { type: "video/mp4" }));
};
for (const v of document.querySelectorAll("video[data-file]")) {
  const url = window.cobbleFile(v.dataset.file);
  if ("src" in v.dataset) v.dataset.src = url; else v.src = url;
}`;
html = html.replace(/<script type="module" src="\/js\/main-[^"]+"><\/script>\n?/, "");
const files = (await Promise.all(videos.map(async (f) => `<script type="text/plain" id="file-${path.basename(f, ".mp4")}">${await base64(`video/${f}`)}</script>`))).join("\n");
const end = `${files}\n<script>${boot}</script>\n<script type="module">${js.outputFiles[0].text.replace(/<\/script/g, "<\\/script")}</script>\n</body>`;
html = html.replace("</body>", () => end);

const left = html.replace(/base64,[A-Za-z0-9+/=]+/g, "").match(/(?:src|srcset|href|url\()=?"?\/(?!\/)[\w-]+/);
if (left) throw new Error(`"${left[0]}" would not load from a single file`);
await mkdir(at("preview"), { recursive: true });
await writeFile(at("preview/cobble.html"), html);
console.log(`preview/cobble.html  ${(html.length / 1048576).toFixed(1)} MB`);
