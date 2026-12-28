import { register } from "node:module";
import { pathToFileURL } from "node:url";
const t = await import(pathToFileURL("C:/Nerodyn/wt/story/components/story/timeline.ts"));
let s = t.dwellAt(0);
for (let i = 0; i + 1 < t.RESTS.length; i++) s += t.travelDuration(t.RESTS[i], t.RESTS[i + 1]) / 1000 + t.dwellAt(t.RESTS[i + 1]);
console.log("played:", s.toFixed(1), "s", (s / 60).toFixed(2), "min; rests", t.RESTS.length, "cards", t.CARDS.length);
for (const x of t.SPANS) console.log(x.id, "enters at", t.entry(x.id));
for (const r of t.RESTS) { const c = t.CARDS.filter((k) => t.cardOn(k, r)); const e = c.map((k) => Math.min(r - k.in, k.out - r)); console.log(r, t.dwellAt(r), c.map((k) => k.id + "-" + k.part).join(), e.map((x) => x.toFixed(2)).join()); }
