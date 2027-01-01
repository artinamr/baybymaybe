// times.mjs : when each card is up, in seconds of film (the page's own clock), and what the page's own numbers are
import { writeFileSync } from "node:fs";
const { timeline, load } = await import("file:///C:/Nerodyn/wt/story/tools/qa/film-page.mjs");
const map = [[0, 0], [2.4, 14], [5, 29], [7.8, 44], [10.6, 58], [12.8, 68], [15, 79], [18, 98], [19.8, 108], [21.8, 120], [23.8, 131], [25.8, 143], [28, 156], [29.6, 160]];
const T = (P) => { let k = 1; while (k < map.length - 1 && P > map[k][0]) k++; const [a, b] = [map[k - 1], map[k]]; return a[1] + ((P - a[0]) / (b[0] - a[0])) * (b[1] - a[1]); };
writeFileSync("C:/Nerodyn/story-film/watch/times.json", JSON.stringify({ cards: timeline.CARDS.map((c) => ({ name: `${c.id}-${c.part}`, in: T(c.in), out: T(c.out), P: [c.in, c.out], fact: c.fact ?? null })), light: (timeline.LIGHT ?? []).map((x) => x.map(T)), keys: Object.keys(timeline) }, null, 1));
console.log(timeline.CARDS.length, Object.keys(timeline).join(" ").slice(0, 700));
process.exit(0);
