// at.mjs <seconds...>: where the film's seconds are, in screens of scroll (and back)
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
const map = JSON.parse(readFileSync("C:/Nerodyn/story-film/film.meta.json", "utf8")).map;
const lin = (v, a, b) => { let i = 0; while (i < map.length - 2 && v > map[i + 1][a]) i++; const p = map[i], q = map[i + 1]; return p[b] + ((v - p[a]) / (q[a] - p[a])) * (q[b] - p[b]); };
for (const s of process.argv.slice(2)) console.log(s.startsWith("P") ? `${s} = ${lin(+s.slice(1), 0, 1).toFixed(3)} s` : `${s} s = P ${lin(+s, 1, 0).toFixed(3)}`);
