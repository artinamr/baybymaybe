// Fetches recordings, one at a time, into a work folder outside the repository.
// usage: node tools/sound/get.mjs <folder> <list.txt> [...]
//   A line of a list is `vcsl <path>` or `vsco <path>` (a file of one of the two CC0 libraries, as their own trees name
//   it), or `<name> <url>` (anything else). `#` at the start of a line: a remark. What is there already is left alone.
import fs from "node:fs";
import path from "node:path";

const LIBS = {
  vcsl: "https://raw.githubusercontent.com/sgossner/VCSL/master/",
  vsco: "https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/",
};
const [dir, ...lists] = process.argv.slice(2);
if (!dir || !lists.length) {
  console.error("usage: node tools/sound/get.mjs <folder> <list.txt> [...]");
  process.exit(2);
}
let [got, had, bytes] = [0, 0, 0];
for (const list of lists)
  for (const line of fs.readFileSync(list, "utf8").split(/\r?\n/)) {
    const m = line.trim().match(/^([^\s#]\S*)\s+(.+)$/);
    if (!m) continue;
    const [, a, b] = m;
    const lib = LIBS[a];
    const file = path.join(dir, lib ? path.join(a, b.replaceAll("/", "~")) : a);
    if (fs.existsSync(file)) {
      had++;
      continue;
    }
    const url = lib ? lib + b.split("/").map(encodeURIComponent).join("/") : b;
    for (let k = 0; ; k++) {
      try {
        const r = await fetch(url, { headers: { "user-agent": "curl/8" } });
        if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
        const d = Buffer.from(await r.arrayBuffer());
        fs.mkdirSync(path.dirname(file), { recursive: true });
        fs.writeFileSync(`${file}.part`, d);
        fs.renameSync(`${file}.part`, file);
        got++;
        bytes += d.length;
        break;
      } catch (e) {
        if (k === 2) {
          console.error(`FAILED ${a} ${b}: ${e.message}`);
          process.exitCode = 1;
          break;
        }
        await new Promise((done) => setTimeout(done, 1500));
      }
    }
  }
console.log(`${got} fetched (${(bytes / 1e6).toFixed(0)} MB), ${had} were there`);
