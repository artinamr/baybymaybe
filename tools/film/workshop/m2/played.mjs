// played.mjs [out.json]: which second of film is on the screen at each sixtieth of a second, (auto) as the film plays by itself,
// its holds left out, and (fast) with the wheel thrown as hard as it goes. From the page's own code (timeline.ts, curve.ts) and the film's table.
import fs from "node:fs";
import { load } from "../site.mjs";
const T = await load("components/story/timeline.ts");
const { road } = await load("components/story/film/curve.ts");
const { Ride } = await load("components/story/film/ride.ts");
const c = road(JSON.parse(fs.readFileSync("C:/Nerodyn/story-film/film.meta.json", "utf8")).map);
const auto = [], fast = [];
for (let i = 0; i + 1 < T.RESTS.length; i++) {
  const [a, b] = [T.RESTS[i], T.RESTS[i + 1]];
  const ride = new Ride(c.at(a), c.at(b), T.paceFrom(a));
  for (let t = 0; t < ride.ms; t += 1000 / 60) auto.push(+ride.at(t).toFixed(4));
}
for (let P = 0, cap = T.capAt(0); P < T.FILM_LEN; ) {
  fast.push(+c.at(P).toFixed(4));
  cap += (T.capAt(P) - cap) * Math.min(1, 5 / 60);
  P += cap / 60;
}
const out = process.argv[2] || "C:/Nerodyn/story-film/player/m2/played.json";
fs.writeFileSync(out, JSON.stringify({ auto, fast }));
const speed = (L, s) => { const i = L.findIndex((t) => t >= s); return i > 5 ? ((L[i + 5] - L[i - 5]) / 10) * 60 : 0; };
console.log("second of film: how many seconds of film run in one second, playing by itself / the wheel at its fastest");
for (const s of [91, 93, 96, 100, 102, 104, 104.5, 105, 107, 110, 114, 118, 120, 124, 128, 131, 133, 135.5, 137, 139, 142.3, 143, 144, 146, 147.5, 148, 150, 152, 155, 157]) console.log(String(s).padStart(6), speed(auto, s).toFixed(2), speed(fast, s).toFixed(2));
