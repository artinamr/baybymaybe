// Copies the text of the privacy, terms, support and delete-my-data pages from
// the live site, word for word, into src/legal/. Only the markup is simplified
// (class names and framework comments go). Run it again whenever the founders
// change a legal page, then rebuild.
//
// usage: node tools/legal.mjs                     (reads https://cobble.video)
//        node tools/legal.mjs <folder of saved page-<name>.html files>
import fs from "node:fs";
import path from "node:path";

const out = new URL("../src/legal/", import.meta.url).pathname;
fs.mkdirSync(out, { recursive: true });
const from = process.argv[2];

for (const name of ["privacy", "terms", "support", "delete-data"]) {
  const page = from
    ? fs.readFileSync(path.join(from, `page-${name}.html`), "utf8")
    : await (await fetch(`https://cobble.video/${name}`)).text();
  const main = page.match(/<main[^>]*>([\s\S]*?)<\/main>/)?.[1];
  if (!main) throw new Error(`${name}: no <main> found, nothing written`);
  const title = main.match(/<h1[^>]*>([\s\S]*?)<\/h1>/)[1];
  const updated = main.match(/Last updated:\s*(?:<!-- -->)?\s*([^<]+)</)?.[1]?.trim() ?? "";
  // everything after the title and the date
  let body = main.slice(main.indexOf("</h1>") + 5).replace(/^\s*<p[^>]*>Last updated:[\s\S]*?<\/p>/, "");
  body = body
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/ (?:class|style|data-[\w-]+)="[^"]*"/g, "")
    .replace(/^\s*<div>([\s\S]*)<\/div>\s*$/, "$1")
    .replace(/(<\/(?:p|h2|h3|ul|ol|nav|li|div)>)/g, "$1\n")
    .trim();
  const words = (h) => h.replace(/<!--[\s\S]*?-->/g, "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
  const was = words(main.slice(main.indexOf("</h1>") + 5).replace(/^\s*<p[^>]*>Last updated:[\s\S]*?<\/p>/, ""));
  if (was !== words(body)) throw new Error(`${name}: the words changed on the way, nothing written`);
  fs.writeFileSync(path.join(out, `${name}.json`), JSON.stringify({ title, updated, body }, null, 1) + "\n");
  console.log(`${name}: ${was.split(" ").length} words, updated ${updated || "(no date)"}`);
}
