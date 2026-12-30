import { make, run, f, tl } from "./sim.mjs";
const { entry, SPANS } = tl;
// Every way from chapter to chapter that cuts (over 3 screens), the last move having gone either way.
const E = SPANS.map((s) => entry(s.id));
let bad = 0, all = 0;
const seen = {};
for (const a of E) for (const b of E) for (const dir of [1, -1]) {
  if (Math.abs(a - b) <= 3) continue;
  all++;
  const c = make({ alone: false });
  c.jump(a);
  c.dir = dir;
  run(c, 0.5);
  c.touched();
  c.goto(b);
  run(c, 9);
  if (Math.abs(c.P - b) > 0.02) { bad++; const k = `${b} (last moved ${dir > 0 ? "on" : "back"}) ends at ${f(c.P)}`; seen[k] = (seen[k] ?? 0) + 1; }
}
for (const k in seen) console.log(`${seen[k]} times: a cut to ${k}`);
console.log(`${bad} of ${all} go astray`);
