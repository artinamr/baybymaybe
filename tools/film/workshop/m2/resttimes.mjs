// resttimes.mjs: the seconds of film at which it comes to rest (timeline.ts and today's table of screens against seconds)
import { readFileSync } from "node:fs";
const src = readFileSync("C:/Nerodyn/wt/story/components/story/timeline.ts", "utf8");
const body = src.slice(src.indexOf("const STOPS"), src.indexOf("export const RESTS"));
const Ps = [...body.matchAll(/\[(\d+(?:\.\d+)?), (\d+(?:\.\d+)?)\]/g)].map((m) => +m[1]);
const map = JSON.parse(readFileSync("C:/Nerodyn/story-film/film.meta.json", "utf8")).map;
const at = (v) => { let i = 0; while (i < map.length - 2 && v > map[i + 1][0]) i++; const p = map[i], q = map[i + 1]; return p[1] + ((v - p[0]) / (q[0] - p[0])) * (q[1] - p[1]); };
console.log(Ps.map((P) => at(P).toFixed(3)).join(" "));
