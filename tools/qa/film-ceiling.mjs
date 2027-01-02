// HOW FAST THE FILM CAN RUN UNDER A READER'S HAND, place by place: seconds of film in a second of life with the wheel held
// at the scroll's ceiling (timeline.ts, `capAt`), for every sixtieth of it. For the check that nothing in it flashes too
// often (the workshop's tools/flashpix.py, ceiling=<the file>): at "two and a half times" that is not the same everywhere.
//
//   node tools/qa/film-ceiling.mjs <out.json>
import { writeFileSync } from "node:fs";
import { load } from "./film-page.mjs";

const { capAt, secondsAt, FILM_LEN } = await load("components/story/timeline.ts");
const end = secondsAt(FILM_LEN);
const at = [];
let P = 0;
for (let n = 0; n <= Math.round(end * 60); n++) {
  const t = n / 60;
  while (P < FILM_LEN && secondsAt(P + 0.0005) < t) P += 0.0005;
  const a = Math.max(0, P - 0.002);
  const b = Math.min(FILM_LEN, P + 0.002);
  at.push(Number((capAt(Math.min(FILM_LEN, P + 0.00025)) * ((secondsAt(b) - secondsAt(a)) / (b - a))).toFixed(4)));
}
writeFileSync(process.argv[2], JSON.stringify(at));
const runs = [];
at.forEach((v, n) => (runs.length && Math.abs(runs.at(-1).v - v) < 0.02 ? (runs.at(-1).to = n / 60) : runs.push({ v, from: n / 60, to: n / 60 })));
console.log(runs.filter((r) => r.to - r.from > 0.1).map((r) => `${r.from.toFixed(1)}-${r.to.toFixed(1)} s: ${r.v.toFixed(2)}`).join("\n"));
