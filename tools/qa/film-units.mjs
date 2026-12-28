// The story film's small sums, checked by themselves (no browser, a second to run): the living rest,
// what is shown between two pictures, the road from scroll to seconds, the counters, the timeline.
//
// usage: node tools/qa/film-units.mjs [public/story/film.json]     (Node 22.15 or later)
// PASS or FAIL for each; exits 1 on a FAIL.
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { fileURLToPath } from "node:url";
import ts from "typescript";

// (The site's own modules leave the ending off their imports, and call the project's folder "@".)
const root = new URL("../../", import.meta.url);
registerHooks({
  resolve(name, from, next) {
    const to = name.startsWith("@/") ? new URL(name.slice(2), root) : /^\.\.?\//.test(name) && from.parentURL ? new URL(name, from.parentURL) : null;
    if (to && existsSync(fileURLToPath(to.href + ".ts"))) return { url: to.href + ".ts", shortCircuit: true };
    return next(name, from);
  },
  load(url, about, next) {
    if (!url.startsWith("file:") || !url.endsWith(".ts")) return next(url, about);
    const { outputText } = ts.transpileModule(readFileSync(fileURLToPath(url), "utf8"), { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } });
    return { format: "module", source: outputText, shortCircuit: true };
  },
});
const film = (m) => import(new URL(`components/story/${m}.ts`, root).href);
const { Creep, CREEP_REACH, CREEP_WAIT, share } = await film("film/creep");
const { Curve, road } = await film("film/curve");
const { SECONDS, at } = await film("film/script");
const { Tally, keptAt, lostAt } = await film("film/tally");
const { CARDS, FILM_LEN, RESTS, SPANS, cardOn, dwellAt, travelDuration } = await film("timeline");

let fails = 0;
const ok = (c, m) => {
  if (!c) fails++;
  console.log(c ? "PASS" : "FAIL", m);
};
const DT = 1 / 60;

/* ---- the living rest ---- */
{
  // Rests, moves off, comes to rest again, has a frame or two dropped: value and speed never jump.
  const c = new Creep();
  let x = 0, v = 0, jump = 0, jerk = 0, far = 0, first = 0;
  for (let i = 0, t = 0; t < 60; i++) {
    const dt = i % 97 === 0 ? 0.05 : DT;
    const moving = (t > 21.3 && t < 22) || (t > 40 && t < 40.4);
    const to = c.step(dt, moving);
    const nv = (to - x) / dt;
    jump = Math.max(jump, Math.abs(to - x) / dt);
    jerk = Math.max(jerk, Math.abs(nv - v) / dt);
    if (!first && Math.abs(to) > 1e-4) first = t;
    far = Math.max(far, Math.abs(to));
    x = to;
    v = nv;
    t += dt;
  }
  ok(jump < 0.6 && jerk < 5, `the rest breathes smoothly: at most ${jump.toFixed(2)} s of film a second, changing by at most ${jerk.toFixed(2)} s/s²`);
  ok(far > CREEP_REACH * 0.85 && far <= CREEP_REACH + 1e-6, `it goes ${far.toFixed(2)} s of film each way, and no further`);
  ok(first > CREEP_WAIT && first < CREEP_WAIT + 0.7, `it begins ${first.toFixed(2)} s after the stop`);
  // Near the film's two ends it never leaves the film; where the footage asks for none there is none.
  for (const [name, reach, before, after] of [["at the start", 1, 0, 160], ["at the end", 1, 160, 0], ["where it is asked to stand", 0, 50, 50]]) {
    const d = new Creep();
    let lo = 0, hi = 0;
    for (let i = 0; i < 3000; i++) {
      const y = d.step(DT, false, reach, before, after);
      lo = Math.min(lo, y);
      hi = Math.max(hi, y);
    }
    ok(lo >= -before - 1e-6 && hi <= after + 1e-6 && (reach > 0 || hi - lo < 1e-9), `${name}: ${lo.toFixed(2)} to ${hi.toFixed(2)} s`);
  }
  c.cut();
  ok(c.x === 0 && c.v === 0, "after a cut it starts from nothing");
}

/* ---- between two pictures ---- */
{
  const f = Array.from({ length: 101 }, (_, i) => i / 100);
  ok(f.every((x) => share(x, 0) === 0 || share(x, 0) === 1), "standing: one picture, never two mixed");
  ok(f.every((x) => Math.abs(share(x, 60) - x) < 1e-9 && Math.abs(share(x, -60) - x) < 1e-9), "playing: the one fades into the other all the way");
  let same = true;
  for (const pace of [0, 1, 4, 12, 24, 60]) for (let i = 1; i < f.length; i++) same &&= share(f[i], pace) >= share(f[i - 1], pace);
  ok(same, "it only ever goes one way between them");
  const held = f.filter((x) => share(x, 6) === 0 || share(x, 6) === 1).length / f.length;
  ok(held > 0.7, `creeping at six pictures a second, ${(held * 100).toFixed(0)}% of the way shows one of them alone`);
}

/* ---- scroll to seconds ---- */
const CUTS = [0, ...SPANS.slice(1).map((s) => s.P0), FILM_LEN];
const doc = process.argv[2] || (existsSync(new URL("public/story/film.json", root)) ? fileURLToPath(new URL("public/story/film.json", root)) : null);
{
  const said = doc ? JSON.parse(readFileSync(doc, "utf8")) : {};
  const keys = said.map ?? CUTS.map((P, i) => [P, i * 11]);
  const c = road(keys);
  let up = true, back = 0, kink = 0, last = -1, slope = c.slope(0.001);
  for (let P = 0; P <= FILM_LEN; P += 0.004) {
    const t = c.at(P);
    up &&= t > last;
    last = t;
    back = Math.max(back, Math.abs(c.back(t) - P));
    const s = c.slope(P);
    if (P > 0.01 && P < FILM_LEN - 0.01) kink = Math.max(kink, Math.abs(s - slope));
    slope = s;
  }
  ok(up, "the road from scroll to seconds only climbs");
  ok(back < 1e-6, `there and back lands where it began (within ${back.toExponential(1)} of a screen)`);
  ok(kink < 0.5, `its speed never jumps (most ${kink.toFixed(2)} s a screen from one step to the next)`);
  if (doc) {
    // The counters and the score go by the script's own cuts: the footage has to have the same.
    // (A film a frame or two short of its last second ends where it ends.)
    const long = said.frames ? said.frames / said.fps : Infinity;
    const off = keys.filter(([, t]) => t < long - 0.02).map(([P, t]) => Math.abs(at(t) - P));
    ok(Math.max(...off) < 0.02 && keys[0][1] === 0, `the footage's map and the script agree (worst ${Math.max(...off).toFixed(3)} of a screen over ${keys.length} cuts)`);
  }
}
{
  const c = new Curve([0, 1, 2, 3, 4], [0, 0, 1, 1, 5]);
  let over = false;
  for (let x = 0; x <= 4; x += 0.01) {
    const y = c.at(x);
    if ((x <= 1 && Math.abs(y) > 1e-9) || (x >= 2 && x <= 3 && Math.abs(y - 1) > 1e-9) || y < -1e-9 || y > 5 + 1e-9) over = true;
  }
  ok(!over, "a curve through points never goes past one");
}

/* ---- the counters ---- */
{
  const end = lostAt(FILM_LEN);
  ok(end.website === 53 && end.inbox === 11 && end.admin === 0, `lost by the end: ${end.website} at the website, ${end.inbox} in the inbox, ${end.followup} after the job`);
  let up = true, was = 0, kept = 0;
  for (let P = 0; P <= FILM_LEN; P += 0.01) {
    const l = lostAt(P);
    const n = l.website + l.inbox + l.admin + l.followup;
    up &&= n >= was && keptAt(P) >= kept;
    was = n;
    kept = keptAt(P);
  }
  ok(up && kept > 0, `both counters only climb (${was} lost, ${kept} kept)`);
  ok(lostAt(at(SECONDS.open + 0.4)).website === 53, "all 53 have gone when the shutter lifts");
  // Forward it says each loss once; back, and after a leap, nothing.
  const t = new Tally();
  let said = 0;
  for (let P = 3; P < 8; P += 0.004) {
    t.update(P, DT);
    said += t.beats.filter((b) => b.type === "lost").length;
  }
  ok(said === 64, `played through the website and the inbox it sounds ${said} losses`);
  for (let P = 8; P > 3; P -= 0.004) {
    t.update(P, DT);
    said += t.beats.length;
  }
  t.update(3, DT);
  t.update(12, DT);
  said += t.beats.length;
  ok(said === 64, "going back, or leaping, it is silent");
}

/* ---- the timeline ---- */
{
  const words = CARDS.filter((c) => c.out <= c.in);
  const both = CARDS.filter((c, i) => CARDS.some((d, j) => j > i && c.in < d.out && d.in < c.out));
  ok(!words.length && !both.length, `${CARDS.length} cards, never two at a time`);
  // (A rest just before a card leaves would let it go as the film breathes.)
  const edge = RESTS.filter((r) => r > 0 && r < FILM_LEN && CARDS.some((c) => Math.abs(c.out - r) < 0.015 || Math.abs(c.in - r) < 0.05));
  ok(!edge.length, `${RESTS.length} rests, none on a card's edge${edge.length ? ` (${edge.join(", ")})` : ""}`);
  const unread = CARDS.filter((c) => !RESTS.some((r) => cardOn(c, r)));
  console.log(`  cards with no rest to read them at: ${unread.map((c) => `${c.id} ${c.part}`).join(", ") || "none"}`);
  let ms = 0;
  for (let i = 0; i < RESTS.length; i++) ms += dwellAt(RESTS[i]) * 1000 + (i ? travelDuration(RESTS[i - 1], RESTS[i]) : 0);
  ok(Math.round(ms / 60000) === 5, `it plays by itself in ${(ms / 60000).toFixed(2)} minutes ("a five-minute film")`);
}
process.exit(fails ? 1 : 0);
