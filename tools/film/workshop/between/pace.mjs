// How fast the film goes while it plays by itself, journey by journey (film pictures to a refresh of a screen of 60), and how long all of it takes; and if each steady part went at just one.
import { existsSync, readFileSync } from "node:fs";
import { registerHooks, createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
const root = pathToFileURL("C:/Nerodyn/wt/story/");
const ts = createRequire(new URL("package.json", root))("typescript");
registerHooks({
  resolve(name, from, next) {
    const to = name.startsWith("@/") ? new URL(name.slice(2), root) : /^\.\.?\//.test(name) && from.parentURL ? new URL(name, from.parentURL) : null;
    if (to && existsSync(fileURLToPath(to.href + ".ts"))) return { url: to.href + ".ts", shortCircuit: true };
    return next(name, from);
  },
  load(url, about, next) {
    if (!url.startsWith("file:") || !url.endsWith(".ts")) return next(url, about);
    const { outputText } = ts.transpileModule(readFileSync(fileURLToPath(url), "utf8"), { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } });
    return { format: "module", source: outputText, shortCircuit: true };
  },
});
const film = (m) => import(new URL(`components/story/${m}.ts`, root).href);
const { road } = await film("film/curve");
const { RESTS, FILM_LEN, dwellAt, journey, travelDuration, CARDS } = await film("timeline");
const meta = JSON.parse(readFileSync("C:/Nerodyn/story-film/film.meta.json", "utf8"));
const map = road(meta.map);
let now = 0, then = 0;
const ENDS = Number(process.argv[2] || 800);
for (let i = 0; i < RESTS.length - 1; i++) {
  const [a, b] = [RESTS[i], RESTS[i + 1]];
  const ms = travelDuration(a, b);
  const D = map.at(b) - map.at(a);
  let lo = 9, hi = 0;
  for (let k = 0; k < 400; k++) {
    const [p, q] = [k / 400, (k + 1) / 400].map((x) => map.at(a + (b - a) * journey(x, ms)));
    const v = (q - p) / (ms / 400 / 1000);
    if (k / 400 * ms > 800 && (1 - (k + 1) / 400) * ms > 800) (lo = Math.min(lo, v)), (hi = Math.max(hi, v));
  }
  const one = D * 1000 + ENDS;
  now += ms + dwellAt(a) * 1000;
  then += one + dwellAt(a) * 1000;
  console.log(`${a.toFixed(2)} to ${b.toFixed(2)}  ${D.toFixed(2)} s of film in ${(ms / 1000).toFixed(2)} s   steady ${lo > 8 ? "-" : lo.toFixed(2) + " to " + hi.toFixed(2)}   at one: ${(one / 1000).toFixed(2)} s`);
}
console.log(`all of it: ${(now / 60000).toFixed(3)} minutes; at one picture a refresh, ends of ${ENDS} ms: ${(then / 60000).toFixed(3)}`);
