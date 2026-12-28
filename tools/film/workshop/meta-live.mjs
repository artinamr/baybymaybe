// SCRATCH: the live capture's own tracks as the encoder's meta file.
import fs from "node:fs";
const j = JSON.parse(fs.readFileSync("C:/Nerodyn/story-film/player/live/live.json", "utf8"));
const spots = [];
for (const [k, keys] of Object.entries(j.spots)) {
  const part = k.split("|")[0];
  let run = [];
  const out = () => {
    if (run.length > 3) spots.push({ part, keys: run.map((q) => q.slice(0, 5)) });
    run = [];
  };
  for (const q of keys) {
    if (run.length && q[0] - run[run.length - 1][0] > 0.15) out();
    run.push(q);
  }
  out();
}
// The point the camera looks at, slowed.
const f = j.focus;
const focus = [];
for (let i = 0; i < f.length; i += 5) {
  let x = 0, y = 0, w = 0;
  for (let k = -12; k <= 12; k++) {
    const q = f[Math.min(f.length - 1, Math.max(0, i + k))];
    const g = Math.exp(-(k * k) / 60);
    x += q[1] * g; y += q[2] * g; w += g;
  }
  focus.push([f[i][0], +(x / w).toFixed(4), +(y / w).toFixed(4)]);
}
fs.writeFileSync("C:/Nerodyn/story-film/player/live/meta.json", JSON.stringify({
  map: j.map.map(([p, t]) => [p, Math.min(t, 159.98)]),
  focus,
  spots,
  depth: { near: 1.5, far: 60, curve: "log" },
  dustP: [[0, 1], [16.3, 1], [17, 0.35], [29.6, 0.35]],
}));
console.log(spots.length, "spots", focus.length, "focus keys", JSON.stringify(spots.slice(0, 2)).slice(0, 300));
