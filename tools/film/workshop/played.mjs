import { load } from "./site.mjs";
const t = await load("components/story/timeline.ts");
console.log("whole film by itself:", (t.played(t.FILM_LEN) / 1000).toFixed(2), "s; rests", t.RESTS.length - 1, "; 21.517 ->", t.secondsAt(21.517).toFixed(3), "s; leg 21.17-21.517", t.travelDuration(21.17, 21.517).toFixed(0), "ms, 21.517-22.15", t.travelDuration(21.517, 22.15).toFixed(0), "ms");
