import fs from "node:fs";
const { thr } = JSON.parse(fs.readFileSync("C:/Nerodyn/story-film/player/tally-old.json", "utf8"));
const mail = Array.from({ length: 81 }, (_, i) => 5.54 + 1.44 * Math.pow((i + 0.5) / 81, 0.62) + 0.02);
const left = thr.unread.slice();
let worst = 0;
for (const m of mail) {
  let b = 0;
  left.forEach((v, i) => Math.abs(v - m) < Math.abs(left[b] - m) && (b = i));
  worst = Math.max(worst, Math.abs(left[b] - m));
  left.splice(b, 1);
}
console.log("worst match", worst, "left", left.length, JSON.stringify(left.map((v) => +(v - 0.02).toFixed(3))));
