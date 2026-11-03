// Would the files you changed add (or drop) a Tailwind utility in the site's
// global CSS? Tailwind v4 scans every file in the project that .gitignore
// does not exclude (Markdown, tools/ and untracked files included) and makes
// a rule for every word that happens to be a utility's name, comments and
// prose too: in round 30 one word in a code comment added a rule to every
// page's stylesheet (CLAUDE.md, gotcha 18). This answers it in seconds, with
// no build: the same scanner the build uses (@tailwindcss/oxide, over the
// project root) and the same compiler (@tailwindcss/node, on app/globals.css),
// run on the project as it was at <rev> and as it is now.
//
// usage: node tools/qa/twcheck.mjs [rev=HEAD] [css=app/globals.css]
//   (run from the repo root; compares the working tree, untracked files
//   included, with <rev>). Exit 1 if the generated CSS would change.
// Read-only: writes nothing.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const [, , rev = "HEAD", cssRel = "app/globals.css"] = process.argv;
const root = execFileSync("git", ["rev-parse", "--show-toplevel"], { encoding: "utf8" }).trim();
// (git's own warnings, such as line-ending notes, stay out of the report; an error still throws.)
const git = (...args) => execFileSync("git", args, { cwd: root, encoding: "utf8", maxBuffer: 256e6, stdio: ["ignore", "pipe", "pipe"] });
const require = createRequire(path.join(root, "package.json"));
const { Scanner } = require("@tailwindcss/oxide");
const { compile } = require("@tailwindcss/node");

const norm = (f) => path.resolve(root, f).replace(/\\/g, "/").toLowerCase();
const changed = [
  ...git("diff", "--name-only", rev).split("\n"),
  ...git("ls-files", "--others", "--exclude-standard").split("\n"),
].filter(Boolean);
const unique = [...new Set(changed)];
if (!unique.length) {
  console.log(`twcheck: no file differs from ${rev}`);
  process.exit(0);
}

// Now: the whole project, as the build scans it.
const all = { base: root, pattern: "**/*", negated: false };
const now = new Scanner({ sources: [all] });
const nowSet = new Set(now.scan());
const scanned = new Set(now.files.map(norm));

// Then: every unchanged file, plus the old content of each changed file.
const before = new Scanner({ sources: [all, ...unique.map((f) => ({ base: root, pattern: f, negated: true }))] });
const beforeSet = new Set(before.scan());
const leaked = before.files.filter((f) => unique.some((c) => norm(f) === norm(c)));
if (leaked.length) throw new Error("twcheck: the scanner did not leave out " + leaked.join(", "));
for (const f of unique) {
  let old;
  try {
    old = execFileSync("git", ["show", `${rev}:${f}`], { cwd: root, encoding: "utf8", maxBuffer: 256e6, stdio: ["ignore", "pipe", "ignore"] });
  } catch {
    continue; // new since <rev>
  }
  if (fs.existsSync(path.join(root, f)) && !scanned.has(norm(f))) continue; // not scanned (ignored or binary)
  if (path.extname(f).toLowerCase() === ".css") continue; // listed by the scanner, but it takes no words from stylesheets
  for (const c of now.getCandidatesWithPositions({ content: old, extension: path.extname(f).slice(1) })) beforeSet.add(c.candidate);
}

const cssFile = path.join(root, cssRel);
const css = fs.readFileSync(cssFile, "utf8");
const compiler = () => compile(css, { base: path.dirname(cssFile), onDependency: () => {} });

// build() keeps every candidate it has seen: add one at a time and watch the CSS grow.
async function makesCss(baseSet, extra) {
  const c = await compiler();
  let size = c.build([...baseSet]).length;
  const out = [];
  for (const x of extra) {
    const s = c.build([x]).length;
    if (s !== size) out.push(x);
    size = s;
  }
  return out;
}
const added = await makesCss(beforeSet, [...nowSet].filter((c) => !beforeSet.has(c)));
const dropped = await makesCss(nowSet, [...beforeSet].filter((c) => !nowSet.has(c)));

console.log(`twcheck: ${unique.length} file(s) differ from ${rev}; candidates ${beforeSet.size} -> ${nowSet.size}`);
console.log(`  utilities added to ${cssRel}: ${added.length ? added.join(" ") : "none"}`);
console.log(`  utilities dropped from it:   ${dropped.length ? dropped.join(" ") : "none"}`);
if (added.length || dropped.length) {
  console.log("  (find the words with: git grep -n -w <utility>; reword them, or keep them only where the site uses them)");
  process.exit(1);
}
