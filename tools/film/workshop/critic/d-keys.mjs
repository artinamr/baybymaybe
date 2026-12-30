import { make, run, frame, wheel, key, f, film, tl } from "./sim.mjs";
const { RESTS, FILM_LEN, entry, SPANS } = tl;
const at = (c) => `P ${f(c.P)} Ps ${f(c.Ps)}`;
// D1: a key held down (first repeat after 500 ms, then 30 a second), for three seconds.
for (const [k, from] of [["ArrowDown", 2.06], ["ArrowUp", 9.2]]) {
  const c = make({ alone: false });
  c.jump(from);
  run(c, 1);
  const was = at(c);
  key(k);
  const seen = [];
  let next = 500, t = 0;
  run(c, 3, () => {
    t += 1000 / 60;
    if (t >= next) { key(k, true); next += 33.4; }
    if (Math.round(t) % 500 < 17) seen.push(f(c.Ps));
  });
  const held = at(c);
  run(c, 5);
  console.log(`${k} held for 3 s from ${was}: every half second Ps ${seen.join(" ")}; at its end ${held}; 5 s after letting go ${at(c)}`);
}
// D2: pressed again and again, so many milliseconds apart.
for (const gap of [150, 250, 400, 700, 1000]) {
  const c = make({ alone: false });
  c.jump(2.06);
  run(c, 1);
  for (let i = 0; i < 8; i++) { key("ArrowDown"); run(c, gap / 1000); }
  const quick = at(c);
  run(c, 9);
  console.log(`ArrowDown 8 times, ${gap} ms apart, from 2.06 (rest ${RESTS.indexOf(2.06)}): at the last ${quick}, then ${at(c)} (rest ${RESTS.findIndex((r) => Math.abs(r - c.P) < 0.02)})`);
}
// D3: every way from chapter to chapter that glides (under 3 screens), the last move having gone either way.
const E = SPANS.map((s) => entry(s.id));
let bad = 0, all = 0;
for (const a of E) for (const b of E) for (const dir of [1, -1]) {
  const d = Math.abs(a - b);
  if (!d || d > 3) continue;
  all++;
  const c = make({ alone: false });
  c.jump(a);
  c.dir = dir;
  run(c, 1);
  c.touched();
  c.goto(b);
  run(c, 14);
  if (Math.abs(c.P - b) > 0.02) { bad++; console.log(`sent from ${a} to ${b} (last moved ${dir > 0 ? "on" : "back"}): comes to rest at ${f(c.P)}`); }
}
console.log(`${bad} of ${all} go astray`);
