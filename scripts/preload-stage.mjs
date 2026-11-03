// After `next build` (the static export): preload the 3D stage from the home
// page's <head>. StageCanvas is a client-only dynamic import, so the browser
// only asked for its chunks after hydration (on the live site ~0.7 s after
// everything else) and the stone waits for them.
//
// The stage chunk is found by the glass's GLSL (MARKER), which lives only
// there. The dynamic import that loads it names ALL the chunks it needs, as a
// list of "static/chunks/<name>.js" strings in one of the page's own scripts:
// every chunk in that list the page does not already load is preloaded (until
// round 30 only the marker chunk was, and the import's other chunk cost one
// more round trip after hydration). If the marker or the list is missing, the
// shader or the toolchain changed: the build fails rather than silently
// losing the preload.
import fs from "node:fs";
import path from "node:path";

const out = path.resolve("out");
const dir = path.join(out, "_next", "static", "chunks");
const html = path.join(out, "index.html");
const MARKER = "obsNoise";

if (!fs.existsSync(dir) || !fs.existsSync(html)) {
  console.log("preload-stage: no static export found, skipped");
  process.exit(0);
}
const fail = (msg) => {
  console.error(`preload-stage: ${msg}`);
  process.exit(1);
};
const base = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
let page = fs.readFileSync(html, "utf8");
const read = (f) => fs.readFileSync(path.join(dir, f), "utf8");
const all = fs.readdirSync(dir).filter((f) => f.endsWith(".js"));

// The chunks the page loads itself (its <script src> tags).
const own = [...page.matchAll(/<script src="[^"]*\/_next\/static\/chunks\/([^"/]+\.js)"/g)].map((m) => m[1]);
const stage = all.filter((f) => read(f).includes(MARKER));
if (!stage.length) fail(`no chunk contains "${MARKER}" (the glass's GLSL): update MARKER`);
if (stage.some((f) => own.includes(f))) {
  console.log("preload-stage: the stage chunk is already loaded by the page, nothing added");
  process.exit(0);
}

// The dynamic import's own list of chunks, found in the page's scripts.
const LIST = /\[("static\/chunks\/[^"]+\.js"(?:,"static\/chunks\/[^"]+\.js")*)\]/g;
const need = [];
for (const f of own) {
  if (!fs.existsSync(path.join(dir, f))) continue;
  for (const m of read(f).matchAll(LIST)) {
    const list = m[1].split(",").map((s) => s.slice(1, -1).replace("static/chunks/", ""));
    if (!list.some((c) => stage.includes(c))) continue;
    for (const c of list) if (!need.includes(c)) need.push(c);
  }
}
if (!need.length) fail(`no chunk list in the page's scripts names ${stage.join(", ")}: the dynamic import's format changed`);
const chunks = need.filter((f) => !own.includes(f) && !page.includes(`/chunks/${f}"`));
if (!chunks.length) {
  console.log("preload-stage: every chunk of the stage is already loaded or preloaded, nothing added");
  process.exit(0);
}
// Low priority, and after the page's own scripts: the browser fetches them in
// that order (and an HTTP/2 server sends the higher priorities first), so the
// scripts the page hydrates with come in before the stage's ~400 KB (three.js
// among them) and React hydrates while the stage is still downloading. As a
// High preload at the top of the head the stage went first, and hydration
// (which starts the stage's import) waited for all of it.
const links = chunks.map((f) => `<link rel="preload" as="script" fetchPriority="low" href="${base}/_next/static/chunks/${f}"/>`).join("");
const head = page.indexOf("</head>");
let at = -1;
for (const m of page.matchAll(/<script src="[^"]*\/_next\/static\/chunks\/[^"]+" async=""><\/script>/g)) if (m.index < head) at = m.index + m[0].length;
if (at < 0) at = head;
if (at < 0) fail("no </head> in index.html");
page = page.slice(0, at) + links + page.slice(at);
fs.writeFileSync(html, page);
console.log(`preload-stage: ${chunks.join(", ")}`);
