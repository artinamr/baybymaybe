// The story film's small sums, checked by themselves (no browser, a few seconds to run): the living rest,
// what is shown between two pictures, the road from scroll to seconds, the film going by itself, the
// counters, the timeline.
//
// usage: node tools/qa/film-units.mjs [public/story/film.json]     (Node 22.15 or later)
// PASS or FAIL for each; exits 1 on a FAIL.
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { film as state, load, pass, reelOf, root, start, time } from "./film-page.mjs";

const film = (m) => load(`components/story/${m}.ts`);
const { Creep, CREEP_REACH, CREEP_WAIT, LEAN, Lean, share } = await film("film/creep");
const { Camera, noStep } = await film("film/camera");
const { Curve, road } = await film("film/curve");
const { Reel } = await film("film/reel");
const { STRAIGHT, Sway } = await film("film/sway");
const { COUNTS, SECONDS, at, at: putAt, minuteAt } = await film("film/script");
const { MEAN, spread, TRY, weak } = await film("film/spread");
const { Tally, follow, keptAt, lostAt, unreadAt } = await film("film/tally");
const { Beat, Ride } = await film("film/ride");
const { CARDS, ENDS, FACT_DELAY, FILM_LEN, LETS_GO, LET_GO, RESTS, SPANS, byNight, cardOn, dwellAt, played, said, secondsAt, travelDuration } = await film("timeline");
const { CHAPTERS, DOOR } = await load("content/story.ts");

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
  // Where there is a still, the film goes the last hair to that very picture, and stands on it.
  const e = new Creep();
  let past = 0;
  for (let i = 0; i < 1200; i++) past = Math.max(past, e.step(DT, false, 1, 50, 50, 0.011));
  ok(Math.abs(e.x - 0.011) < 1e-6 && past < 0.0111, "at a still it stands on the still's own picture");
  // (Hardly a picture away it goes there at once: until then what is seen is a moment between two pictures.)
  const h = new Creep();
  let quick = 0;
  while (Math.abs(h.step(DT, false, 1, 50, 50, 0.008) - 0.008) > 0.0005) quick += DT;
  ok(quick < 0.8, `and it is there ${quick.toFixed(2)} s after the film has come to rest beside it`);
  // By day the film goes on by itself after a while, wherever the drift is just then: it takes that up, and never runs backwards.
  let back = 0, least = 1, left = 0;
  for (let hold = 1.8; hold < 14; hold += 0.4) {
    const g = new Creep();
    let x = 0, t0 = 0, pace = 0;
    for (let i = 0; i < hold * 60; i++) x = g.step(DT, false);
    const own = Math.min(0, g.v);
    for (let i = 0; i < 180; i++) {
      const k = Math.min(1, (i * DT) / 1.2);
      const v = 1.2 * k * k * (3 - 2 * k);
      t0 += v * DT;
      pace = v;
      const y = t0 + g.step(DT, pace > 0.03, 1, Infinity, Infinity, null, pace);
      // (The breath may just be on its way back, a fifth of a second of film a second at most: it is never more than that.)
      if (pace > 0.03) {
        back = Math.min(back, (y - x) / DT - own);
        if (k >= 1) least = Math.min(least, (y - x) / DT / v);
      }
      x = y;
    }
    left = Math.max(left, Math.abs(g.x));
  }
  ok(back > -0.02 && left < 0.02 && least > 0.35, `the film goes on by itself, wherever the drift is: it takes that up without ever going back for it (${Math.abs(back).toFixed(3)}); after three seconds ${left.toFixed(3)} s is left of it, and under way the picture never goes slower than ${(least * 100).toFixed(0)}% of the film`);
}
{
  // The picture leans by itself, as if whoever holds the camera breathed; and is straight again soon after it moves on.
  const l = new Lean();
  let was = [0, 0], v = [0, 0], jump = 0, jerk = 0, far = [0, 0], first = 0, left = 0;
  for (let i = 0, t = 0; t < 90; i++) {
    const dt = i % 97 === 0 ? 0.05 : DT;
    const moving = t > 60 && t < 62;
    const now = [...l.step(dt, moving)];
    for (const k of [0, 1]) {
      const nv = (now[k] - was[k]) / dt;
      jump = Math.max(jump, Math.abs(nv));
      jerk = Math.max(jerk, Math.abs(nv - v[k]) / dt);
      far[k] = Math.max(far[k], Math.abs(now[k]));
      v[k] = nv;
    }
    if (!first && Math.hypot(...now) > 1e-4) first = t;
    if (moving) left = Math.hypot(...now);
    was = now;
    t += dt;
  }
  ok(jump < 0.45 && jerk < 3.2, `the picture leans smoothly: at most ${jump.toFixed(2)} a second, changing by at most ${jerk.toFixed(2)}`);
  ok(far[0] > 0.6 * LEAN[0] && far[0] <= LEAN[0] && far[1] > 0.6 * LEAN[1] && far[1] <= LEAN[1] && first > CREEP_WAIT, `it leans ${far.map((x) => x.toFixed(2)).join(" and ")} of what the hand can do, from ${first.toFixed(2)} s after the stop`);
  ok(left < 0.05, `two seconds after the film moves on ${left.toFixed(3)} of it is left`);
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
{
  // The camera between its keys (one every twentieth of a second): against a path that is known everywhere. It goes round
  // in a bow, quicker and quicker, tilts, and changes its lens; and half of its keys say the same turn with the other sign.
  const RAD = Math.PI / 180;
  const real = (t) => {
    const g = 0.5 * t + 0.11 * t * t;
    const [yaw, tip] = [g * 0.9, 78 * RAD + 0.2 * Math.sin(1.7 * t)];
    // (First tipped up from looking down, then turned about the room's upright.)
    const [a, b, c, d] = [Math.sin(tip / 2), Math.cos(tip / 2), Math.sin(yaw / 2), Math.cos(yaw / 2)];
    return [6 * Math.cos(g), 6 * Math.sin(g), 1.5 + 0.4 * Math.sin(2.1 * t), a * d, a * c, b * c, b * d, 40 + 6 * Math.sin(1.3 * t)];
  };
  const n = 81;
  const keys = new Float32Array(n * 9);
  for (let i = 0; i < n; i++) keys.set([i / 20, ...real(i / 20).map((x, k) => (i % 2 && k > 2 && k < 7 ? -x : x))], i * 9);
  const cam = await Camera.load({ camera: { file: "", keys: n, up: "z" } }, { whole: async () => new Response(keys) });
  const turned = ([x, y, z, w]) => [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)];
  const step = noStep();
  let worst = 0, far = 0;
  for (let k = 0; k < 4000; k++) {
    const from = 0.1 + ((k * 0.6180339) % 1) * 3.75;
    const to = from + (k % 2 ? 1 : -1) / 60;
    const [u, v, z] = [((k * 0.7548777) % 1) * 2 - 1, ((k * 0.5698403) % 1) * 2 - 1, 1 + ((k * 0.3247179) % 1) * 30];
    const [p, q] = [real(from), real(to)];
    const [rp, rq] = [turned(p.slice(3, 7)), turned(q.slice(3, 7))];
    const wide = (o) => Math.tan((o[7] * RAD) / 2) * (16 / 9);
    // Where it is in the room, and where the other one sees it. (Down its own -z it looks.)
    const own = [u * wide(p) * z, (v * wide(p) * z * 9) / 16, -z];
    const at = [0, 1, 2].map((i) => p[i] + rp[i * 3] * own[0] + rp[i * 3 + 1] * own[1] + rp[i * 3 + 2] * own[2] - q[i]);
    const seen = [0, 1, 2].map((i) => rq[i] * at[0] + rq[3 + i] * at[1] + rq[6 + i] * at[2]);
    const truth = [seen[0] / -seen[2] / wide(q), ((seen[1] / -seen[2] / wide(q)) * 16) / 9];
    cam.step(from, to, step);
    const { m, fx, tx } = step;
    const me = [u * fx * z, (v * fx * z * 9) / 16, z];
    const [X, Y, Z] = [0, 1, 2].map((i) => m[i * 4] * me[0] + m[i * 4 + 1] * me[1] + m[i * 4 + 2] * me[2] + m[i * 4 + 3]);
    worst = Math.max(worst, Math.hypot((X / Z / tx - truth[0]) * 960, (((Y / Z / tx) * 16) / 9 - truth[1]) * 540));
    far = Math.max(far, Math.hypot((truth[0] - u) * 960, (truth[1] - v) * 540));
  }
  ok(worst < 0.1, `the camera between its keys: what goes up to ${far.toFixed(0)} points to the next picture lies within ${worst.toFixed(3)} of a point of where it is`);
}

/* ---- the lamp of the start screen ---- */
{
  // Left alone: it starts from nothing, breathes for good, each swing a little different.
  const s = new Sway();
  let v = 0, jerk = 0, first = 0, last = DT;
  const tops = [], turns = [];
  let was = 0;
  for (let i = 0, t = 0; t < 180; i++) {
    const dt = i % 97 === 0 ? 0.05 : DT;
    const a = s.a;
    s.step(dt, 0, null);
    const nv = (s.a - a) / dt;
    jerk = Math.max(jerk, Math.abs(nv - v) / ((dt + last) / 2));
    last = dt;
    if (v > 0 && nv <= 0 && t > 14) {
      tops.push(s.a);
      if (was) turns.push(t - was);
      was = t;
    }
    if (!first && Math.abs(s.a) > 0.5) first = t;
    v = nv;
    t += dt;
  }
  const lo = Math.min(...tops), hi = Math.max(...tops);
  ok(lo > 1.8 && hi < 3.2, `alone the lamp breathes ${lo.toFixed(1)} to ${hi.toFixed(1)} degrees each way, over three minutes`);
  ok(first > 0.3 && first < 3, `it is seen to move ${first.toFixed(1)} s after it begins, and gently (at most ${jerk.toFixed(1)} degrees/s²)`);
  ok(jerk < 14, "its speed never jumps");
  ok(Math.max(...turns) - Math.min(...turns) > 0.12 && hi - lo > 0.4, `no two swings the same: ${Math.min(...turns).toFixed(2)} to ${Math.max(...turns).toFixed(2)} s, ${(hi - lo).toFixed(1)} degrees apart`);
}
{
  // Swept once across half the window in a fifth of a second, and let go.
  const s = new Sway();
  for (let i = 0; i < 600; i++) s.step(DT, 0, null);
  const tops = [];
  let v = 0;
  for (let i = 0; i < 60 * 14; i++) {
    const a = s.a;
    s.step(DT, i < 12 ? 0.5 / 12 : 0, null);
    if (v > 0 && s.a - a <= 0) tops.push(s.a);
    v = s.a - a;
  }
  ok(tops[0] > 6 && tops[1] > 3 && tops[2] < 4.5, `a sweep of the hand swings it to ${tops.slice(0, 4).map((x) => x.toFixed(1)).join(", ")} degrees, one go after the other`);
  // However a hand crosses the window in its own time, the lamp stays in the picture (it leaves it at about 11 degrees).
  const far = (path, secs = 12) => {
    let most = 0;
    for (const lead of [180, 230, 280, 330]) {
      const w = new Sway();
      for (let i = 0; i < lead; i++) w.step(DT, 0, null);
      let was = path(0);
      for (let t = 0; t < secs; t += DT) {
        const x = path(t);
        w.step(DT, x - was, Math.max(-1, Math.min(1, (x - 0.6) * 2)));
        was = x;
        most = Math.max(most, Math.abs(w.a));
      }
    }
    return most;
  };
  const cross = (a, b, T) => (t) => (t < T ? a + (b - a) * (0.5 - 0.5 * Math.cos((Math.PI * t) / T)) : b);
  const calm = [cross(0.3, 0.8, 0.5), cross(0.8, 0.3, 1.2), cross(0.9, 0.12, 0.8), (t) => 0.5 + 0.4 * Math.sin((2 * Math.PI * t) / 4), (t) => 0.6 + 0.3 * Math.sin((2 * Math.PI * t) / 3.4)].map((p) => far(p));
  const flick = far(cross(0.98, 0.02, 0.15));
  ok(Math.max(...calm) < 11.2 && Math.min(...calm) > 7, `a hand in its own time brings it to ${calm.map((x) => x.toFixed(1)).join(", ")} degrees`);
  ok(flick > 12 && flick < 16, `a flick across the window to ${flick.toFixed(1)}`);
  // Shaken as hard as can be, it stays within its pictures and never stops dead against the last.
  const q = new Sway();
  let most = 0, bump = 0;
  for (let i = 0; i < 60 * 20; i++) {
    const a = q.a, was = q.v;
    q.step(DT, Math.sin(i / 32) * 0.05, Math.sin(i / 200));
    most = Math.max(most, Math.abs(q.a));
    if (q.v === 0 && Math.abs(was) > 4) bump++;
    if (Math.abs(q.a - a) > 1) bump++;
  }
  ok(most > 11 && most < 16 && !bump, `shaken hard it goes ${most.toFixed(1)} degrees at most, and turns by itself there`);
  // It leans to the side the hand rests on.
  const mean = (side) => {
    const l = new Sway();
    let sum = 0;
    for (let i = 0; i < 60 * 40; i++) sum += l.step(DT, 0, side) / (60 * 40);
    return sum;
  };
  const left = mean(-0.9), right = mean(0.6);
  ok(left < -3.5 && left > -6 && right > 2.5, `it leans to the hand: ${left.toFixed(1)} degrees to the left, ${right.toFixed(1)} to the right`);
}
{
  // The film begins: straight from anywhere, in the same time, without a jump.
  let worst = 0, off = 0, out = 0;
  for (let k = 0; k < 300; k++) {
    const s = new Sway();
    for (let i = 0; i < 300 + k * 3; i++) s.step(DT, Math.sin(i / 25 + k) * 0.02, k % 3 ? Math.sin(k) : null);
    let v = s.v;
    s.settle();
    for (let i = 0; !s.settled && i < 100; i++) {
      s.step(DT, 0.1, 1);
      worst = Math.max(worst, i ? Math.abs(s.v - v) : 0);
      out = Math.max(out, Math.abs(s.a));
      v = s.v;
    }
    off = Math.max(off, Math.abs(s.a));
  }
  ok(off < 1e-9 && out <= 16, `it hangs straight ${STRAIGHT} s after the start, from anywhere (never past ${out.toFixed(1)} degrees)`);
  ok(worst < 40, `and gets there smoothly (its speed changes by at most ${worst.toFixed(0)} degrees a second from one frame to the next)`);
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
    const long = said.frames ? (said.frames - (said.lead ?? 0)) / said.fps : Infinity;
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

/* ---- the reel: the way in before the film, and the stills ---- */
{
  const one = { name: "h264", codec: "", gop: 24, bytes: 1, chunks: [["", 1, 0]], size: [1920, 1080], coded: [1920, 1152], depth: null };
  const base = { v: 1, id: "", fps: 60, frames: 9792, lead: 192, deep: false, size: [1920, 1080], coded: [1920, 1152], map: [[0, 0], [FILM_LEN, 159.98]], focus: [[0, 0.5, 0.5]], lamp: [[0, 1]], dust: [[0, 1]], parallax: [[0, 1]], creep: [[0, 1]], paper: [29.15, FILM_LEN], streams: [one] };
  const r = new Reel({ ...base, door: { count: 65, reach: 16, order: [], focus: [0.6, 0.42], streams: [] } });
  ok(Math.abs(r.before - 3.2) < 1e-9 && r.frame(-3.2) === 0 && r.frame(0) === 192 && Math.abs(r.time(r.frame(12.34)) - 12.34) < 1e-9, "the way in counts down to nought: its first picture is the stream's first");
  const odd = new Reel({ ...base, lead: 288, way: 240, frames: 9888 });
  ok(odd.before === 4 && odd.frame(-4) === 48 && odd.frame(0) === 288 && Math.abs(odd.length - 9599 / 60) < 1e-9, "a way in of four seconds: what stands before it to fill the groups is never shown");
  ok(Math.abs(r.length - 9599 / 60) < 1e-9 && r.t(FILM_LEN) <= r.length, "and the film is as long as without it");
  ok(Math.abs(r.focusX(-3.2) - 0.6) < 1e-9 && Math.abs(r.focusX(0) - 0.5) < 1e-9 && r.focusX(-1.6) < 0.6 && r.focusX(-1.6) > 0.5, "what stays in view goes over from the start screen's to the film's");
  // Words in the picture on a phone held upright (it sees 39% of the width): whole while they are read, and nothing jumps.
  const phone = 0.394;
  const wide = (t) => r.width(t, phone);
  let leap = 0;
  let jerk = 0;
  for (let t = -4; t < 160; t += 1 / 60) {
    leap = Math.max(leap, Math.abs(wide(t + 1 / 60) - wide(t)));
    jerk = Math.max(jerk, Math.abs(wide(t + 2 / 60) - 2 * wide(t + 1 / 60) + wide(t)));
  }
  ok([0, 5, 8.4, 9.2].every((t) => wide(t) > 0.559) && [102.8, 103.617, 104, 109.5, 113].every((t) => wide(t) > 0.479) && [115, 116].every((t) => wide(t) > 0.659), "the board, the phone's headline and the answers have the width they need");
  ok([-4, 11, 60, 101.4, 105.5, 159].every((t) => Math.abs(wide(t) - phone) < 1e-9) && leap < 0.0035 && jerk < 0.0004, `and before and after them the crop is the usual one, and it never sets off with a jerk (at most ${(leap * 100).toFixed(2)}% of the width from one picture to the next)`);
  ok([0, 8.4, 103.617].every((t) => r.width(t, 0.9) === 0.9) && r.width(8.4, 0.5) > 0.559, "a window that sees enough of it never changes");
  ok(Math.abs(new Reel({ ...base, whole: [[50, 52, 0.6]] }).width(51, phone) - 0.6) < 1e-9 && new Reel({ ...base, whole: [] }).width(8.4, phone) === phone, "a film's own list of them counts instead");
  const part = new Reel({ ...base, drafts: [[-3.2, 17], [17.6, 40]] });
  ok(part.draft(-1) && part.draft(16.99) && !part.draft(17) && !part.draft(17.5) && part.draft(17.6) && !part.draft(40) && !r.draft(3), "it knows which of its stretches are still the preview's");
  ok(r.deep(-1) === 0 && r.deep(3) === 1 && new Reel({ ...base, deep: true }).deep(-1) === 1 && new Reel({ ...base, lead: 0 }).deep(0) === 1, "what needs the depth waits for the pictures that have it");
}
if (doc) {
  // Each still is of the very picture the film stands on at that rest (the encoder works that out by itself).
  const said = JSON.parse(readFileSync(doc, "utf8"));
  if (said.rest) {
    const r = new Reel(said);
    const at = RESTS.map((P) => r.frame(r.t(P)));
    const off = said.rest.items.map(([f]) => Math.min(...at.map((x) => Math.abs(x - f))));
    ok(Math.max(...off) <= 0.51, `${off.length} stills, each of the picture the film stands on (at most ${Math.max(...off).toFixed(2)} of a picture off)`);
  }
}

/* ---- the film going by itself ---- */
{
  // From one second to another: gently off, a second in a second, gently in, and just as long as the timeline says.
  let jerk = 0, off = 0, late = 0;
  for (const [a, b, pace, sets, lands] of [[8.4, 12.0167, 1, 600, 600], [81.4, 85.65, 1, 1200, 600], [0, 8.4, 1, 0, 600], [30, 34, 0.5, 600, 600], [50, 50.2, 1, 600, 600]]) {
    const r = new Ride(a, b, pace, sets, lands);
    let was = a, v = r.speed(0);
    for (let ms = 1; ms <= r.ms + 50; ms++) {
      const t = r.at(ms);
      const nv = (t - was) * 1000;
      if (nv < -1e-9 || nv > pace * 1.0001) off++;
      if (Math.abs(nv - (r.speed(ms) + r.speed(ms - 1)) / 2) > 0.004) off++;
      jerk = Math.max(jerk, Math.abs(nv - v) / pace / (1000 / 60) ** -1);
      [was, v] = [t, nv];
    }
    late = Math.max(late, Math.abs(was - b), Math.abs(r.ms - ((b - a) / pace) * 1000 - (sets + lands) / 2));
  }
  ok(!off && late < 1e-9 && jerk < 0.045, `it sets off and lands softly (at most ${(jerk * 100).toFixed(1)}% of its speed more from one frame to the next), runs at just its pace, and is there on time`);
}
{
  // Held to whole pictures, whatever the screen.
  const rows = [];
  for (const [fps, hz, n] of [[60, 60, 1], [60, 59.94, 1], [60, 60.05, 1], [60, 119.88, 2], [60, 240, 4], [60, 30, 1], [30, 59.94, 2], [60, 75, 0], [60, 90, 0], [60, 144, 0], [60, 50, 0]]) {
    const b = new Beat(fps);
    let x = 0.37, on = 0, all = 0, most = 0, seed = 1, shook = 0;
    for (let i = 0; i < hz * 20; i++) {
      // (The browser's own clock trembles a little; and now and then a refresh is missed.)
      seed = (seed * 16807) % 2147483647;
      const shakes = (seed / 2147483647 - 0.5) * 3e-4;
      const dt = (i % 137 === 136 ? 2 : 1) / hz + shakes - shook;
      shook = shakes;
      b.tick(dt);
      const k = b.trim(x);
      most = Math.max(most, Math.abs(k));
      x += dt * fps * (1 + k);
      if (i > hz * 4) {
        all++;
        if (n && Math.abs(x * n - Math.round(x * n)) / n < 0.03) on++;
      }
    }
    rows.push([fps, hz, n, on / all, most]);
  }
  ok(rows.every(([, , n, on, most]) => (n ? on > 0.99 && most <= 0.01 : most === 0)), `by itself it shows whole pictures: ${rows.filter((r) => r[2]).map(([fps, hz, , on]) => `${(on * 100).toFixed(0)}% at ${hz} Hz${fps === 60 ? "" : ` of a film of ${fps}`}`).join(", ")}, going at most ${(Math.max(...rows.map((r) => r[4])) * 100).toFixed(1)}% faster or slower for it; at 50, 75, 90 and 144 Hz it is left alone`);
}
{
  // The page's own clock on the real Lenis, and a pretended page: the way in, the opening, Play, and on to the end.
  const sim = time;
  const go = (hz, fps = 60, miss = 0) => {
    const reel = reelOf(fps);
    const clock = start({ held: true, alone: true, fps });
    let seed = 1, way = null;
    const next = () => {
      seed = (seed * 16807) % 2147483647;
      const dt = (1 + (seed / 2147483647 < miss ? 1 + (seed % 2) : 0)) / hz;
      pass(dt * 1000);
      clock.beat.tick(dt);
      if (way === null) clock.update(Math.min(0.05, dt), sim.now);
      else if ((way += dt * (1 + clock.beat.trim(reel.frame(way)))) >= 0) {
        clock.roll(RESTS[1], way, sim.now);
        way = null;
        clock.update(Math.min(0.05, dt), sim.now);
      }
      return { ms: sim.now, dt, t: way ?? reel.t(clock.Ps), P: clock.P, Ps: clock.Ps };
    };
    // (Behind the door.)
    for (let i = 0; i < 90; i++) clock.beat.tick(1 / hz);
    way = -4;
    return { clock, reel, next };
  };
  const rows = [];
  for (const [hz, miss] of [[60, 0], [59.94, 0], [120, 0], [60, 0.03], [30, 0]]) {
    const { clock, reel, next } = go(hz, 60, miss);
    const n = hz > 100 ? 2 : 1;
    let was = { t: -4 }, v = 1, back = 0, jerk = 0, fast = 0, on = 0, steady = 0, seam = 0;
    const see = (s) => {
      const nv = (s.t - was.t) / s.dt;
      back = Math.min(back, s.t - was.t);
      fast = Math.max(fast, nv);
      if (Math.abs(s.t) < 0.1) seam = Math.max(seam, Math.abs(nv - 1));
      if (Math.abs(s.dt - 1 / hz) < 1e-6 && Math.abs((was.dt ?? s.dt) - s.dt) < 1e-6) jerk = Math.max(jerk, Math.abs(nv - v) / (s.dt * 60));
      if (nv > 0.985) {
        steady++;
        const x = reel.frame(s.t) * n;
        if (Math.abs(x - Math.round(x)) < 0.03 * n) on++;
      }
      [was, v] = [s, nv];
    };
    const t0 = sim.now;
    while (clock.itself || was.t < 8) see(next());
    const opens = (sim.now - t0) / 1000;
    for (let i = 0; i < 2 * hz; i++) see(next());
    clock.play();
    const t1 = sim.now;
    while (state.playing) see(next());
    const plays = (sim.now - t1) / 1000;
    const want = (played(FILM_LEN) - played(RESTS[1])) / 1000 - dwellAt(RESTS[1]) + 0.6;
    rows.push({ hz, miss, opens, plays, off: Math.abs(plays - want), back, fast, jerk, seam, on: on / steady, end: reel.t(clock.Ps) });
  }
  const say = (f) => rows.map(f).join(", ");
  ok(rows.every((r) => Math.abs(r.opens - 12.7) < 0.12 && r.seam < 0.012), `the way in goes over into the film without a seam (${say((r) => `${(r.seam * 100).toFixed(1)}%`)} of its speed at most), and the board stands after ${say((r) => r.opens.toFixed(2))} s`);
  ok(rows.every((r) => r.back > -1e-7 && r.fast < 1.012 && r.jerk < 0.046 && Math.abs(r.end - 160) < 1e-6), `then it plays to the end, never back, never faster than it was shot (${say((r) => r.fast.toFixed(3))}), and softly (${say((r) => `${(r.jerk * 100).toFixed(1)}%`)})`);
  // (Each rest and each ride ends with a frame.)
  ok(rows.every((r) => r.off < 0.2 + (2 * RESTS.length) / r.hz), `in ${say((r) => r.plays.toFixed(1))} s, however many pictures the machine leaves out (at ${say((r) => `${r.hz} Hz${r.miss ? " with every thirtieth missed" : ""}`)})`);
  ok(rows.every((r) => r.on > 0.97), `whole pictures on its way: ${say((r) => `${(r.on * 100).toFixed(1)}%`)}`);
  // Stopped, by Pause or by a hand, wherever it is: it runs out, and never comes back for it.
  let most = 0, least = 0, soft = 0, stood = 0;
  for (let k = 0; k < 40; k++) {
    const { clock, reel, next } = go(60);
    let s = next();
    while (clock.itself || s.t < 8) s = next();
    clock.play();
    for (let i = 0; i < 36 + 90 + k * 13; i++) s = next();
    const from = s.t;
    if (k % 2) clock.halt();
    else clock.touched();
    let v = null;
    for (let i = 0; i < 66; i++) {
      const o = next();
      const nv = (o.t - s.t) * 60;
      least = Math.min(least, nv);
      if (v !== null) soft = Math.max(soft, Math.abs(nv - v));
      [s, v] = [o, nv];
    }
    most = Math.max(most, s.t - from);
    if (k % 2) stood = Math.max(stood, Math.abs(v));
  }
  ok(least > -0.03 && most < 0.62 && soft < 0.08 && stood < 0.08, `stopped anywhere it runs out (at most ${most.toFixed(2)} s of film) and stands, never back for it (${least.toFixed(3)} s a second; ${soft.toFixed(3)} from one frame to the next; ${stood.toFixed(3)} after a second)`);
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
  // The slow page's count, the clock on the wall and the night's email, as they are heard.
  const heard = { second: [], minute: [], undo: [], mail: 0 };
  const u = new Tally();
  let mail = 0;
  for (let s = 9.1; s < 114; s += 1 / 60) {
    u.t = s;
    u.update(at(s), 1 / 60);
    for (const b of u.beats) if (heard[b.type]) heard[b.type].push([s, b.n]);
    if (u.unread > mail) heard.mail++;
    mail = u.unread;
  }
  const lag = heard.second.map(([s, n]) => Math.abs(s - (16.2 + n)));
  ok(heard.second.length === 10 && Math.max(...lag) < 0.02 && COUNTS.website[0] > 19.2 && COUNTS.website[52] < SECONDS.open, `the slow page counts to nine, a second at a time, from ${heard.second[0][0].toFixed(1)} to ${heard.second[9][0].toFixed(1)}; the first is over the edge at ${COUNTS.website[0]}, the last at ${COUNTS.website[52]}, the shutter goes up at ${SECONDS.open}`);
  const says = (s) => ((m) => `${((Math.floor(m / 60) + 11) % 12) + 1}:${String(m % 60).padStart(2, "0")}`)(minuteAt(s));
  const clock = [9.5, 13, 33, 41, 91, 97, 105, 110].map(says).join(" ");
  ok(clock === "7:36 7:38 7:40 9:13 11:43 7:38 7:40 7:41", `the clock on the wall: ${clock}; ${heard.minute.length} minutes heard one by one, the night and the way back in a rush`);
  ok(heard.undo.length === 4 && heard.undo.every(([s, n], i) => n === i && Math.abs(s - COUNTS.undo[i]) < 0.02), `four marks come off again, from ${heard.undo[0]?.[0].toFixed(2)} to ${heard.undo[3]?.[0].toFixed(2)}`);
  ok(unreadAt(at(33)) === 0 && unreadAt(at(SECONDS.land + 0.1)) === 1 && unreadAt(at(39)) === 128, "the pile grows from Sam's alone to 128");
  follow({ website: [20, 21, 22], clock: [[0, 600], [100, 700]] });
  const v = new Tally();
  let minutes = 0;
  for (let s = 10; s < 20; s += 1 / 60) {
    v.t = s;
    v.update(at(s), 1 / 60);
    minutes += v.beats.filter((b) => b.type === "minute").length;
  }
  ok(lostAt(at(21.5)).website === 2 && lostAt(at(41.9)).inbox === 11 && Math.abs(minutes - 10) <= 1, "a film that brings its own list is followed, its clock too, and the script where it says nothing");
  follow();
}

/* ---- the timeline ---- */
{
  // (Every word of the story is on a card, once, in its order.)
  for (const c of CHAPTERS) {
    const cards = CARDS.filter((k) => k.id === c.id).map((k) => said(c, k.part));
    const all = [c.title, c.line, c.beat].filter(Boolean).join(" ");
    const on = cards.flatMap((k) => [k.title, k.line]).filter(Boolean).join(" ");
    if (cards.length && on !== all) ok(false, `${c.id}: its cards say "${on}", the story "${all}"`);
  }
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
  const long = ["one", "two", "three", "four", "five", "six"][Math.round(ms / 60000) - 1];
  ok(long === "five" && ms <= 300000 && DOOR.kicker.includes(`${long}-minute`), `it plays by itself in ${(ms / 60000).toFixed(2)} minutes, and says so at the start ("${DOOR.kicker}")`);
}

/* ---- the film's colours, spread over their neighbours on the way through the browser, and taken back ---- */
{
  const [W, H] = [96, 40];
  const rnd = ((s) => () => (s = (s * 16807) % 2147483647) / 2147483647)(7);
  // Blocks of colour (things that go this way and that), over a soft light.
  const patch = Array.from({ length: 24 * 10 * 2 }, () => rnd() * 0.36 - 0.18);
  const own = (n) => (x, y) => patch[(Math.min(H - 1, Math.max(0, y)) >> 2) * 24 * 2 + (Math.min(W - 1, Math.max(0, x)) >> 2) * 2 + n];
  const put = {
    middle: (c, x, y) => { const [i, j] = [x >> 1, y >> 1], [a, b] = [x & 1 ? 1 : -1, y & 1 ? 1 : -1]; return 0.5625 * c(i, j) + 0.1875 * (c(i + a, j) + c(i, j + b)) + 0.0625 * c(i + a, j + b); },
    first: (c, x, y) => { const [i, j] = [x >> 1, y >> 1], b = y & 1 ? 1 : -1; const row = (q) => (x & 1 ? (c(i, q) + c(i + 1, q)) / 2 : c(i, q)); return 0.75 * row(j) + 0.25 * row(j + b); },
    same: (c, x, y) => c(x >> 1, y >> 1),
  };
  const said = [];
  for (const [name, way] of Object.entries(put)) {
    const a = new Uint8Array(W * 2 * H * 2 * 4);
    for (let y = 0; y < H * 2; y++)
      for (let x = 0; x < W * 2; x++) {
        const l = 0.5 + 0.1 * Math.sin(x / 17) * Math.cos(y / 11);
        const [cb, cr] = [way(own(0), x, y), way(own(1), x, y)];
        [l + 1.5748 * cr, l - 0.187324 * cb - 0.468124 * cr, l + 1.8556 * cb, 1].forEach((v, k) => (a[(y * W * 2 + x) * 4 + k] = Math.round(Math.min(1, Math.max(0, v)) * 255)));
      }
    const how = spread(a, W * 2, H * 2);
    // What comes back, and what the plain mean of its four pixels would have been.
    const get = (across, down, i, j) => {
      const s = [0, 0, 0];
      for (let v = 0; v < 4; v++) for (let u = 0; u < 4; u++) for (let k = 0; k < 3; k++) s[k] += (across[u] * down[v] * a[((j * 2 + v - 1) * W * 2 + i * 2 + u - 1) * 4 + k]) / 255;
      return (s[2] - (0.2126 * s[0] + 0.7152 * s[1] + 0.0722 * s[2])) / 1.8556;
    };
    let [now, was] = [0, 0];
    if (how) for (let j = 1; j < H - 1; j++) for (let i = 1; i < W - 1; i++) {
      now = Math.max(now, Math.abs(get(how.across, how.down, i, j) - own(0)(i, j)));
      was = Math.max(was, Math.abs(get(MEAN, MEAN, i, j) - own(0)(i, j)));
    }
    said.push([name, !!how && now < 0.008, `${name}: ${how ? `within ${(now * 255).toFixed(1)} of 255 (their mean: ${(was * 255).toFixed(1)})` : "not found"}`]);
  }
  ok(said.every((s) => s[1]), `colours the browser has spread over their neighbours are found out and put back: ${said.map((s) => s[2]).join("; ")}`);
  ok(spread(new Uint8Array(W * H * 4).fill(90), W, H) === null, "...and where there is no colour it says so");

  // A browser whose blue is too weak, as Firefox's is (2 for 2.112, cut off to whole numbers): found out and put right.
  const through = (y, u, v, k) => [1.164 * (y - 16) + 1.793 * (v - 128), 1.164 * (y - 16) - 0.213 * (u - 128) - 0.533 * (v - 128), 1.164 * (y - 16) + k * (u - 128)];
  const blue = (k) => TRY.map(([y, u]) => Math.floor(through(y, u, 128, k)[2]));
  const by = weak(blue(2));
  let most = 0;
  for (const [y, u, v] of [[92, 202, 131], [128, 90, 150], [200, 118, 134], [60, 150, 120]]) {
    const [r, g, b] = through(y, u, v, 2);
    most = Math.max(most, Math.abs(b + by * (b - (0.2126 * r + 0.7152 * g + 0.0722 * b)) - through(y, u, v, 2.112)[2]));
  }
  ok(by > 0 && most < 0.6 && weak(blue(2.112)) === 0 && weak([0, 255]) === 0, `a blue made too weakly is put right to ${most.toFixed(2)} of 255; one that is right, or quite another, is left alone`);
}

/* ---- "Let go of the wheel." ---- */
{
  // By night it stands when the reader stops; from the open hands on it goes on by itself.
  const i = RESTS.indexOf(LET_GO);
  const card = CARDS.find((c) => c.id === "turn" && c.part === "main");
  ok(i > 0 && !byNight(LET_GO) && byNight(RESTS[i - 1]) && card && cardOn(card, LET_GO), `it goes on by itself from the rest where "${said(CHAPTERS.find((c) => c.id === "turn"), "main").title}" stands (${LET_GO}), and from none before it`);
  let ms = LETS_GO * 1000;
  for (let k = i; k < RESTS.length - 1; k++) ms += (k > i ? dwellAt(RESTS[k]) * 1000 : 0) + travelDuration(RESTS[k], RESTS[k + 1]);
  ok(RESTS.slice(i, -1).every((r) => dwellAt(r) > 1.5), `every rest after it has a time of its own; to the end of the film it takes ${(ms / 60000).toFixed(2)} minutes`);
}

/* ---- time to read, when it plays by itself ---- */
{
  // Where the film is, sixty times a second, from rest to rest.
  const at = [];
  for (let i = 0; i < RESTS.length - 1; i++) {
    const [a, b] = [RESTS[i], RESTS[i + 1]];
    for (let k = 0; k < dwellAt(a) * 60; k++) at.push(a);
    const r = new Ride(secondsAt(a), secondsAt(b), 1, ENDS, ENDS);
    for (let k = 0; k * 1000 < r.ms * 60; k++) at.push(putAt(r.at((k * 1000) / 60)));
  }
  const secs = (a, b) => at.filter((p) => p >= a && p < b).length / 60;
  const words = (s = "") => s.split(/\s+/).filter((w) => /[\p{L}\d]/u.test(w)).length;
  // (How they come up: app/story/story.css, st-rise and st-up; a word is as good as there after six tenths of a second.)
  const rows = [];
  for (const c of CARDS) {
    const chapter = CHAPTERS.find((k) => k.id === c.id);
    const { title, line } = said(chapter, c.part);
    const fact = c.part === "main" ? chapter.fact : null;
    const n = words(title);
    const up = Math.max(0.09 + 0.046 * (n - 1) + 0.62, line ? 0.42 + 0.54 : 0);
    const cut = fact ? c.in + FACT_DELAY : c.out;
    rows.push([`${c.id} ${c.part}`, n + words(line), secs(c.in, cut) - up]);
    if (cut < c.out) rows.push([`${c.id} finding`, words(fact.text), secs(cut, c.out) - 0.26 - 0.54]);
  }
  const spare = rows.map(([name, n, up]) => [up - 0.8 - 0.28 * n, `${name}: ${n} words, up for ${up.toFixed(1)} s of the ${(0.8 + 0.28 * n).toFixed(1)} they need`]).sort((a, b) => a[0] - b[0]);
  ok(spare[0][0] >= 0, `every card stands long enough to be read as it plays by itself (0.8 s and 0.28 s a word); the closest: ${spare[0][1]}`);
  for (const [, m] of spare.filter((r) => r[0] < 0).slice(1)) console.log(`  also short: ${m}`);
}
/* ---- how tall the picture stands on a phone ---- */
{
  // From the start screen over the way in to the film, past the board and the phone that need more of the width: never a step.
  const reel = reelOf(60);
  let step = 0, back = 0;
  for (const [w, h, box] of [[412, 785, 410], [390, 664, 255], [360, 640, 211], [430, 932, 560], [768, 1024, 645]]) {
    const stage = h * 0.66, seen = ((w / stage) * 9) / 16;
    const at = (t) => reel.tall(t, seen, Math.min(1, box / stage));
    const ends = [at(-4), at(0)];
    for (let t = -4; t < 110; t += DT) {
      step = Math.max(step, Math.abs(at(t + DT) - at(t)) * stage);
      if (t < 0) back = Math.max(back, at(t) - Math.max(...ends), Math.min(...ends) - at(t));
    }
  }
  ok(step < 4 && back < 1e-6, `on a phone the picture changes its height by at most ${step.toFixed(1)} px from one frame to the next, and on the way in goes straight from the start screen's to the film's`);
}
/* ---- the start screen's still and its live picture ---- */
{
  // The one is cut by story.css, the other by film/picture.ts (`frameUp`): a hair apart, and the hall twitches as the one goes over into the other.
  const css = readFileSync(fileURLToPath(new URL("app/story/story.css", root)), "utf8");
  const give = Number(/^\s*give: ([\d.]+)/m.exec(readFileSync(fileURLToPath(new URL("components/story/film/picture.ts", root)), "utf8"))[1]);
  const all = (re) => [...css.matchAll(re)].map((m) => Number(m[1]));
  const full = 1 / (1 - 2.2 * give);
  const off = (list, want, n) => (list.length === n ? Math.max(...list.map((v) => Math.abs(v - want))) : Infinity);
  // (In parts of the picture's width: it stands up to 2600 px wide.)
  const worst = Math.max(
    off(all(/--w: ([\d.]+)(?:vh|cqh);/g), (100 * full * 16) / 9, 2) / 178,
    off(all(/--w: max\((1\d\d\.\d+)cqw, [\d.]+cqh\)/g), 100 * full, 1) / 100,
    off(all(/--w: max\(1\d\d\.\d+cqw, ([\d.]+)cqh\)/g), (100 * full * 16) / 9, 1) / 178,
    // (Where the plain video is shown just as it is, nothing is kept to spare.)
    off(all(/--w: max\(100cqw, ([\d.]+)cqh\)/g), 1600 / 9, 1) / 178,
    off(all(/var\(--[wh]\) \* (0\.99\d+)/g), 1 - 1.05 * give, 4),
    off(all(/var\(--[wh]\) \* -(0\.00\d+)/g), 1.05 * give, 4),
  );
  ok(worst * 2600 < 0.3, `the start screen's still lies on its live picture: at most ${(worst * 2600).toFixed(2)} px apart in the largest window`);
  // And both are held at the same place: what the camera says matters in the picture behind the door.
  const door = doc && JSON.parse(readFileSync(doc, "utf8")).door?.focus;
  if (door) {
    const [x, y] = [all(/50(?:vw|cqw) - var\(--w\) \* ([\d.]+)/g), all(/50(?:vh|cqh) - var\(--h\) \* ([\d.]+)/g)];
    ok(Math.max(off(x, door[0], 3), off(y, door[1], 3)) < 1e-6, `...and both are held at the same place (the still at ${[...new Set(x)]} across and ${[...new Set(y)]} down; the film at ${door.join(" and ")})`);
  }
}
process.exit(fails ? 1 : 0);
