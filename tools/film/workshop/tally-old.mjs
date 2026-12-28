// SCRATCH: read the old world's counters at every point of the film, to freeze them.
import fs from "node:fs";
const S = await import("file:///C:/Nerodyn/wt/story/tools/qa/story-world.mjs");
const world = await S.buildWorld();
const rows = [];
const thr = { website: [], inbox: [], admin: [], followup: [], unread: [] };
let was = null;
const read = (P) => {
  S.at(world, P);
  const L = world.sim.lost;
  return { website: L.website, inbox: L.inbox, admin: L.admin, followup: L.followup, kept: world.sim.kept, unread: world.jobs.unread };
};
const step = 0.0005;
for (let P = 0; P <= 13; P += step) {
  if (P > 7.4 && P < 7.9) continue;
  const r = read(P);
  if (was) for (const k of Object.keys(thr)) for (let n = was[k]; n < r[k]; n++) thr[k].push(+(P - step / 2).toFixed(4));
  was = r;
}
for (let P = 0; P <= 29.6; P += 0.05) rows.push([+P.toFixed(2), read(P)]);
fs.writeFileSync("C:/Nerodyn/story-film/player/tally-old.json", JSON.stringify({ thr, rows }));
for (const [k, v] of Object.entries(thr)) console.log(k, v.length, JSON.stringify(v).slice(0, 1400));
console.log(JSON.stringify(rows[rows.length - 1]), JSON.stringify(rows.find((r) => r[0] >= 20)));
