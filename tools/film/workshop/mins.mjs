// mins.mjs: how long the film plays by itself, and what stands on the screen at each rest
import { load } from "./site.mjs";
const t = await load("components/story/timeline.ts");
console.log("played:", (t.played(t.FILM_LEN) / 1000).toFixed(1), "s", (t.played(t.FILM_LEN) / 60000).toFixed(2), "min; rests", t.RESTS.length, "cards", t.CARDS.length);
for (const x of t.SPANS) console.log(x.id, "enters at", t.entry(x.id));
for (const r of t.RESTS) { const c = t.CARDS.filter((k) => t.cardOn(k, r)); const e = c.map((k) => Math.min(r - k.in, k.out - r)); console.log(r, t.dwellAt(r), c.map((k) => k.id + "-" + k.part).join(), e.map((x) => x.toFixed(2)).join()); }
