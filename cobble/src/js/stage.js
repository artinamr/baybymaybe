// The opening and the film: one shot. A wall of twenty stones, each with a video in it, stands
// round a phone, and cuts when the reel in the phone does. Scroll, and the phone glides to the
// middle while the wall closes up beside it.
// Then the clips run through the phone: past the orange line only what is worth keeping comes
// out, as a timeline along the page. At the end that runs back to the start and the reel plays,
// with the timeline moving under it the way it does in the app.
//
// Everything in here is worked out from the scroll, so it stops when you stop and runs
// backwards when you go back. Nothing swings, bounces or is left to chance.
import { BEATS, CAPTIONS, CUTS, END, FEED, FOCUS } from "../content/reel.mjs";
import { SHEETS } from "../content/cast.mjs";
import { around, better, bill } from "./around.js";
import { startBin } from "./bin.js";
import { NONE, renderer } from "./gl.js";
import { $, $$, clamp, mix, onFrame, smooth, snap, span, still, view, wake, wide } from "./loop.js";
import { clock, onMeasure, page } from "./page.js";
import { arrive, leave, played, playing } from "./reel.js";
import { carryOn, device, quiet } from "./device.js";
import { rests } from "./glide.js";
import { onTheme } from "./theme.js";
import { wall } from "./wall.js";

const N = FEED.length;
const root = document.documentElement;
const reel = $(".reel"), intro = $(".intro"), how = $("#how"), pin = $(".pin"), beats = $$(".beat"), gate = $(".gate");
const stage = $("[data-stage]"), phone = $("[data-phone]"), bezel = $("[data-bezel]"), canvas = $("[data-gl]"), lane = $(".lane"), ruler = $(".ruler");
const workL = $(".work-n"), workN = $("[data-work-n]"), workT = $("[data-work-t]"), workS = $("[data-work-s]");
const text = (el, s) => { if (el._t !== s) el.textContent = el._t = s; };
const flag = (el, k, on) => { if (el[`_${k}`] !== on) { el[`_${k}`] = on; el.toggleAttribute(k, on); } };
const move = (el, x, y) => { const s = `translate3d(${x.toFixed(2)}px, ${y.toFixed(2)}px, 0)`; if (el._m !== s) el.style.transform = el._m = s; };

// The film, in screens of scroll after it stops moving with the page.
const BEAT = [-0.3, 0.86, 1.62, 2.4, 3.16];          // when each headline comes on
const CLIPS = [[0.12, -1], [0.86, 4], [1.62, 10], [2.4, 15.6], [3.02, 20]];   // how many clips have gone in by then
const BACK = [3.08, 3.56];                           // it runs back to the start
const REST = [[0.1], [1.2], [2], [2.74], [3.6, 4.16]];  // where each picture is finished; the reel stands a while
const SHEET = { cast: 0, clips: 1, shots: 2, wall: [3, 4] };     // the last two are what plays in the wall

let R, bin, ready = false, born = 0;
const g = { seed: 0 };
let stones = [], raws = [], parts = [], dots = [], heap = [], rank, feed;

/** A smooth curve through points that never turns back between them. */
function curve(xs, ys) {
  const n = xs.length, d = [], m = [];
  for (let i = 0; i < n - 1; i++) d.push((ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i] || 1e-6));
  for (let i = 0; i < n; i++) m.push(i === 0 ? d[0] : i === n - 1 ? d[n - 2] : d[i - 1] * d[i] <= 0 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i]));
  let at = 0;
  return (x) => {
    if (x <= xs[0]) return ys[0];
    if (x >= xs[n - 1]) return ys[n - 1];
    while (x < xs[at]) at--;
    while (x > xs[at + 1]) at++;
    const h = xs[at + 1] - xs[at], t = (x - xs[at]) / h, t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * ys[at] + (t3 - 2 * t2 + t) * h * m[at] + (3 * t2 - 2 * t3) * ys[at + 1] + (t3 - t2) * h * m[at + 1];
  };
}
let seed = 1;
const rnd = () => ((seed = (seed * 48271) % 2147483647) - 1) / 2147483646;

// ---- where things are -----------------------------------------------------------------------
function lay() {
  if (!R) return;
  const big = wide.matches, w = page.vw, h = stage.offsetHeight, y = scrollY;
  const box = reel.getBoundingClientRect(), film = how.getBoundingClientRect();
  g.big = big; g.w = w; g.h = h;
  g.bar = page.bar;
  if (!big) { const t = $(".intro-t"); root.style.setProperty("--hero-h", `${t.offsetTop + t.offsetHeight + 18}px`); }
  g.foot = Math.min(page.dockTop, h);
  g.y = box.top + y; g.filmY = film.top + y;
  g.film = !how.hidden; g.intro = !intro.hidden;
  g.way = g.film && g.intro ? (g.filmY - g.y) / h : 1;      // from the opening to the film, in screens
  g.tall = reel.offsetHeight; g.last = how.offsetHeight / h - 0.45;
  g.pw = phone.offsetWidth; g.ph = phone.offsetHeight; g.edge = parseFloat(getComputedStyle(phone).borderTopWidth) || 8;
  g.ax = phone.offsetLeft + g.pw / 2; g.ay = phone.offsetTop + g.ph / 2;
  g.sw = g.pw - g.edge * 2;                          // the screen, and the band the footage runs in
  g.bh = Math.round((g.sw * 405) / 720);
  g.k = g.bh * 0.5;                                  // pixels a second on the timeline
  g.bx = w / 2;
  const s = pin.style, one = root.dataset.words === "1";
  if (big) {
    g.first = BEAT[0];
    g.by = (g.bar + g.foot) / 2;
    const over = g.by - g.bh / 2 - 44, under = g.by + g.bh / 2 + 34;
    s.setProperty("--over", `${over}px`); s.setProperty("--under", `${under}px`);
    s.setProperty("--room", `${g.bx - g.pw / 2 - 36 - $(".beats").offsetLeft}px`);
    if (one) fill((over - g.bar - 14) / 1.02);
    else fit((b) => across(b) && $("h3", b).offsetHeight <= over - g.bar - 14 && $(".p", b).offsetHeight <= g.foot - under - 10);
  } else {
    if (one) fill(); else fit(across);
    const ends = beats.map((b) => b.offsetTop + b.offsetHeight), top = Math.max(...ends) + 18;
    g.by = top + g.ph / 2;
    g.first = -clamp((top - ends[0] - 24) / h, 0, 0.05);      // the first words come in from below, if there is room for that over the phone
  }
  for (const [k, v] of [["--gx", g.bx - g.pw / 2], ["--gy", g.by - g.ph / 2], ["--gw", g.pw], ["--gh", g.ph], ["--ge", g.edge]]) s.setProperty(k, `${v}px`);
  lane.style.cssText = `top:${g.by - g.bh / 2 - 28}px;height:${g.bh + 56}px;--k:${g.k}px;--bh:${g.bh}px`;
  R.size(w, h, Math.min(devicePixelRatio || 1, 2), g.bar);
  const key = [w, h, g.pw, g.ph, g.ax | 0, g.ay | 0, g.by | 0, g.foot, big].join();
  if (key !== g.key) { g.key = key; build(); }
  fresh = true;
  wake();
}
/** The film's words are captions, and you can ask for them bigger. They get as big as fits. */
const across = (b) => $("h3", b).scrollWidth <= $("h3", b).clientWidth + 1;
function fit(fits) {
  const at = (k) => { pin.style.setProperty("--fit", k.toFixed(3)); return beats.every(fits); };
  if (at(1)) return;
  let small = 0.3, large = 1;
  for (let i = 0; i < 7; i++) { const k = (small + large) / 2; if (at(k)) small = k; else large = k; }
  at(small);
}

/** One word at a time: there is only ever one of them, so it takes the room there is, and
 *  every word stands on the same line. `room` is how tall the tallest can be. */
function fill(room) {
  pin.style.setProperty("--fit", "1");
  const all = beats.flatMap((b) => $$(".w", b)), h = $("h3", beats[0]), base = parseFloat(getComputedStyle(h).fontSize), across = h.clientWidth;
  for (const w of all) w.style.fontSize = "";
  const most = room ? Math.min(room, base * 2.2) : base * 2, wide = all.map((w) => w.offsetWidth);
  all.forEach((w, i) => { w.style.fontSize = `${Math.floor(Math.min(most, (base * across) / wide[i]) * 10) / 10}px`; });
  pin.style.setProperty("--most", `${most}px`);
}

/** Lay both walls: the one round the phone, and the one beside it in the film. */
function build() {
  // Round the phone. It runs off the bottom of the screen too.
  const { stones: A, pictures, near, box, area, joint, round } = around({ ...g, text: $(".intro-t").offsetLeft + $(".h1").offsetWidth });
  // Beside it: as much wall as before, from the phone to as far as it needs. Where the words are
  // over the phone, it starts no higher than the phone does, so no stone gets in their way.
  const top = g.big ? box[1] : g.by - Math.min(g.w * 0.62, g.ph / 2), foot = g.big ? box[3] : Math.min(g.by + g.w * 0.62, g.foot - 12), x0 = g.bx + g.pw / 2 + 4;
  const B = wall({ box: [x0, top, x0 + (area * N) / (foot - top), foot], n: N, joint, round });

  // The way in. The clips flow to the phone the way sand flows to a hole: along straight lines,
  // each a constant area at a time, so they neither pile up nor leave gaps.
  g.gap = joint - 2;
  const mean = B.reduce((n, s) => n + s.w, 0) / N;
  g.lane = g.bh; g.long = mean * 0.86 + 6; g.gx = g.bx + g.pw / 2 + g.long / 2; g.turn = g.lane / Math.PI;
  g.a1 = g.lane * g.long;
  for (const s of B) { const dx = s.x - g.gx, dy = s.y - g.by; s.turn = Math.atan2(dy, Math.max(dx, 1)); s.far = Math.hypot(dx, dy); s.area = g.a1 + ((s.far + g.turn) ** 2 - g.turn ** 2) * Math.PI / 2; }
  B.sort((p, q) => p.area - q.area);

  // Who goes where: the shortest ways round.
  const pair = A.map((_, i) => i).sort((p, q) => A[p].x - A[q].x || p - q);
  const cost = (i, j) => (A[j].x - B[i].x) ** 2 + (A[j].y - B[i].y) ** 2;
  better(pair, (i, j) => cost(i, pair[j]) + cost(j, pair[i]) < cost(i, pair[i]) + cost(j, pair[j]) - 1);
  stones = B.map((b, i) => {
    const a = A[pair[i]], [sheet, cells, , clip] = pictures[pair[i]], from = Math.hypot(a.x - g.ax, a.y - g.ay);
    return { a, b, i, sheet: SHEET[sheet], cells, clip, turn: stones[i]?.turn ?? 0, lift: 0, raw: FEED[i].raw, from, late: from * RIPPLE };
  });
  // The wall's video comes in two sizes. The small one will do where it has a pixel for every one
  // of the screen's. On a phone, which has them packed so tightly, two for three.
  const small = SHEETS["wall-small"], fine = Math.min(...stones.filter((s) => s.clip >= 0).map(({ a }) => Math.min(small.w / (a.right - a.left), small.h / (a.down - a.up)))) / Math.min(devicePixelRatio || 1, 2);
  g.clips = fine >= (g.big ? 1 : 0.66) ? "wall-small" : "wall";
  // Which of the clips that play each stone shows, shot by shot.
  g.late = Math.max(...stones.map((s) => s.late));
  const home = []; pictures.forEach(([, , , clip], j) => { if (clip >= 0) home[clip] = j; });
  g.bill = bill(home.map((j) => near[j].filter((k) => pictures[k][3] >= 0).map((k) => pictures[k][3])), BEATS.length - 1);
  R.shapes([...stones.map((s) => s.a.radii), ...stones.map((s) => s.b.radii)]);
  strip();
}
/** Distance along the way in, for an area; and the place that is. */
const reach = (a) => (a <= g.a1 ? a / g.lane : g.long + Math.sqrt(g.turn ** 2 + ((a - g.a1) * 2) / Math.PI) - g.turn);
const spot = (a, turn) => { const s = reach(a); return s <= g.long ? [g.gx - g.long + s, g.by] : [g.gx + Math.cos(turn) * (s - g.long), g.by + Math.sin(turn) * (s - g.long)]; };

/** The raw footage as one long strip, in the order it goes through the line, and what is cut. */
function strip() {
  const b = g.bh, long = (t) => { const [m, s] = (t ?? "0:12").split(":"); return clamp((m * 60 + +s) / 70); };
  let z = 0, kept = 0, gone = 0;
  parts = []; seed = 7;
  raws = FEED.map((f, i) => {
    const from = z, add = (w, shot = -1, dead = false) => { parts.push({ z, w, shot, dead, clip: i, kept, gone }); z += w; if (shot >= 0) kept += w; else gone += w; };
    if (!f.out.length) add(b * [1.16, 0.84, 0.98, 0.9, 0.72][i % 5]);
    else {
      add(b * (0.16 + 0.42 * long(f.t)), -1, true);
      f.out.forEach((shot, n) => { if (n) add(b * 0.26, -1, true); add((CUTS[shot + 1] - CUTS[shot]) * g.k, shot); });
      add(b * (0.14 + 0.36 * long(f.t)), -1, true);
    }
    const until = z;
    z += 4;
    return { from, until, cell: f.raw, parts: parts.filter((p) => p.clip === i) };
  });
  g.end = z; g.gone = gone;
  const half = g.sw / 2, ins = raws.map((r) => r.from - half);
  g.start = ins[0] - b * 1.1;
  rank = curve([g.start, ...ins, raws[N - 1].until - half], [-1, ...ins.map((_, i) => i), N]);
  const at = (n) => (n < 0 ? g.start : n >= N ? g.end : mix(raws[Math.floor(n)].from, raws[Math.floor(n)].until, n % 1));
  feed = curve(CLIPS.map((c) => c[0]), CLIPS.map((c) => at(c[1])));
  dots = parts.filter((p) => p.shot < 0).flatMap((p) => Array.from({ length: Math.round(p.w / 6) }, () => ({ z: p.z + rnd() * p.w, y: rnd() - 0.5, vx: (rnd() - 0.62) * 130, vy: rnd() * 90 - 60, r: 1.7 + rnd() * 1.5 })));
  dots.sort((p, q) => p.z - q.z);
  // What was cut lies at the bottom of the phone, in rows, like the shading on the logo.
  const cell = 8, across = Math.floor(g.sw / cell), high = Math.floor((g.ph / 2 - g.bh / 2) * 0.5 / cell);
  heap = [];
  for (let c = 0; c < across; c++) for (let r = 0; r < high; r++) {
    const x = (c + 0.5) / across - 0.5, hill = 0.36 + 0.64 * Math.exp(-((x + 0.06) ** 2) / 0.05) + 0.07 * Math.sin(c * 1.9);
    heap.push({ x: g.bx + x * across * cell, y: g.by + g.ph / 2 - g.edge - (r + 0.5) * cell, at: (r + 0.6) / high / hill });
  }
  heap.sort((p, q) => p.at - q.at);
  ruler.innerHTML = Array.from({ length: Math.ceil(END) + 1 }, (_, s) => `<i style="--s:${s}">${clock(s)}</i>`).join("");
}
/** Where in a row sorted by z the first thing at or past this place is. */
function after(row, z) {
  let a = 0, b = row.length;
  while (a < b) { const m = (a + b) >> 1; if (row[m].z < z) a = m + 1; else b = m; }
  return a;
}
/** The piece of footage at the line, and how much has been kept and cut up to there. */
let last = 0;
function under(z) {
  while (last > 0 && z < parts[last].z) last--;
  while (last < parts.length - 1 && z >= parts[last + 1].z) last++;
  const p = parts[last], d = clamp(z - p.z, 0, p.w);
  return { part: p, kept: p.kept + (p.shot >= 0 ? d : 0), gone: p.gone + (p.shot < 0 ? d : 0) };
}

// ---- drawing --------------------------------------------------------------------------------------
/** A stone's picture, as large as its cell allows. */
function put(s, { x, y, to, scale = 1, inside = 1, alpha = 1, sheet, cell, gap, from }) {
  // A hair of every cell is left out: in a video, a cell's edge has some of its neighbour in it.
  const { a, b } = s, { cols, w, h } = sheet >= SHEET.wall[0] ? bin.cells : SHEETS[sheet ? "clips" : "cast"], slack = 0.006, cw = w * (1 - 2 * slack), ch = h * (1 - 2 * slack);
  const l = mix(a.left, b.left, to), r = mix(a.right, b.right, to), u = mix(a.up, b.up, to), d = mix(a.down, b.down, to);
  const zoom = Math.min(cw / (r - l), ch / (d - u)) * 0.985 / scale;
  R.add({
    x, y, w: Math.max(-l, r) * scale, h: Math.max(-u, d) * scale, shape: s.i, other: N + s.i, to, box: 0, scale, sheet, cw, ch,
    cx: ((cell % cols) + slack) * w, cy: (Math.floor(cell / cols) + slack) * h, zoom, mx: cw / 2 - ((l + r) / 2) * scale * zoom, my: ch / 2 - ((u + d) / 2) * scale * zoom, inside, alpha, gap, from,
  });
}
const CORNER = 9;
function frame(now, S, f) {
  // On a wide screen the phone glides to the middle. On a phone it goes up with the page, as far as
  // the film wants it, and stays there.
  const inFilm = g.film ? (g.intro ? smooth(span(S, 0.1, 0.96)) : 1) : 0, rise = g.ay - g.by, up = g.big || !g.film ? 0 : g.intro ? clamp(at, 0, Math.max(0, rise)) : rise;
  const x = mix(g.ax, g.bx, inFilm), y = g.big ? mix(g.ay, g.by, inFilm) : g.ay - up;
  move(phone, x - g.ax, y - g.ay); move(bezel, x - g.ax, y - g.ay);
  R.phone(x, y, g.pw / 2, g.ph / 2, g.pw * 0.16);
  R.begin();
  const z = g.film ? feed(f) : g.start, J = rank(z), { part, kept, gone } = under(z);
  const back = smooth(span(f, ...BACK)), shown = f >= BACK[1];
  let more = false;

  // Once the stones move, each keeps a gap round itself, so where they overlap they still read as stones.
  const gap = g.intro ? g.gap * span(S, 0, 0.06) : g.gap;
  // The wall, from the far side in, so that whoever is next is on top.
  for (let i = N - 1; i >= 0; i--) {
    const s = stones[i], { a, b } = s, left = i - J;
    if (left < -1.6) continue;
    const t = g.film ? (g.intro ? smooth(span(S, 0.1 + 0.2 * (1 - i / N), 0.78 + 0.2 * (1 - i / N))) : 1) : 0;
    let px = b.x, py = b.y, scale = 1;
    if (J > -1) {
      const go = left > 0 ? left / (i + 1) : 0, area = left > 0 ? g.a1 + (b.area - g.a1) * go : g.a1 * (1 + left);
      const d = area > g.a1 * 0.2 ? Math.min(g.a1 * 0.42, area * 0.5) * span(1 - go, 0, 0.25) : 0;
      const p = spot(area, b.turn);
      if (d > 1) { const m = spot(area - d, b.turn), n = spot(area + d, b.turn); p[0] = (p[0] * 2 + m[0] + n[0]) / 4; p[1] = (p[1] * 2 + m[1] + n[1]) / 4; }
      [px, py] = p;
      scale = mix(0.86, 1, go);
    }
    px = mix(a.x, px, t); py = mix(a.y - up, py, t);
    let alpha = 1;
    if (born) {
      const p = (now - born - 60 - s.from * 0.55) / 340;
      if (p < 1) { more = true; if (p <= 0) continue; scale *= mix(0.72, 1, snap(p)); alpha = Math.min(1, p * 5); }
    }
    const want = g.over === i && t < 0.02 ? 1 : 0;
    if (s.lift !== want) { s.lift = Math.abs(s.lift - want) < 0.01 ? want : mix(s.lift, want, 0.24); more = true; }
    scale *= 1 + 0.045 * s.lift;
    // On the way into the film every stone cuts to one of the clips Peter filmed.
    const his = t > 0.36 + 0.3 * ((i * 0.618) % 1), [shot, player] = bin.show(i, s.late, now);
    const [sheet, cell] = his ? [SHEET.clips, s.raw] : s.clip < 0 ? [s.sheet, s.cells[(shot + s.turn) % s.cells.length]] : [player < 0 ? s.sheet : player, g.bill[shot][s.clip]];
    // One that is going into the phone never comes out on the other side.
    put(s, { x: px, y: py, to: t, scale, alpha, sheet, cell, gap, from: left < 0 ? x : undefined });
  }

  if (g.film && (S > 0.6 || !g.intro)) film(f, z, part, kept, gone, back, shown, x, y);
  R.draw();
  return more;
}
function film(f, z, part, kept, gone, back, shown, c, y) {
  const top = y - g.bh / 2, half = g.sw / 2, t = shown ? played() : mix(kept / g.k, 0, back);
  const cutting = back <= 0, until = cutting ? c : NONE;
  // What is still to come, on the right of the line, inside the phone
  if (cutting) {
    const { cols, w: cw, h: ch } = SHEETS.clips, zoom = ch / g.bh;
    for (const r of raws) {
      const from = c + r.from - z, to = c + r.until - z;
      if (to < c) continue;
      if (from > c + half) break;
      const mid = (from + to) / 2;
      for (const p of r.parts) {
        if (c + p.z + p.w - z < c || c + p.z - z > c + half) continue;
        const dim = p.shot < 0 ? 0.34 : 1, a = c + p.z - z, b = a + p.w;
        R.add({
          x: mid, y, w: (to - from) / 2, h: g.bh / 2, corner: CORNER, sheet: SHEET.clips, cx: (r.cell % cols) * cw, cy: Math.floor(r.cell / cols) * ch, cw, ch, zoom, mx: cw / 2, my: ch / 2,
          from: Math.max(c, a + (p.z > r.from ? 1 : 0)), until: Math.min(c + half + 1, b - (p.z + p.w < r.until ? 1 : 0)), red: dim, green: dim, blue: dim,
        });
      }
    }
  }
  // What has been kept: the timeline
  const { cols, w: cw, h: ch } = SHEETS.shots, zoom = ch / g.bh;
  for (let i = 0; i < CUTS.length - 1; i++) {
    const a = c + (CUTS[i] - t) * g.k + 1.5, b = c + (CUTS[i + 1] - t) * g.k - 1.5;
    if (b < 0 || a > g.w || a > until) continue;
    const w = (b - a) * zoom, first = w < cw ? clamp(FOCUS[i] * cw - w / 2, 0, cw - w) : 0;
    R.add({ x: (a + b) / 2, y, w: (b - a) / 2, h: g.bh / 2, corner: CORNER, sheet: SHEET.shots, cx: (i % cols) * cw, cy: Math.floor(i / cols) * ch, cw, ch, zoom, mx: first + w / 2, my: ch / 2, until, inside: shown ? 1 : 0 });
  }
  const capY = y + g.bh / 2 + 15;
  for (let i = 0; i < CAPTIONS.length; i++) {
    const a = c + (CAPTIONS[i][0] - t) * g.k + 1.5, b = c + ((CAPTIONS[i + 1]?.[0] ?? END) - t) * g.k - 1.5;
    if (b < 0 || a > g.w || a > until) continue;
    R.add({ x: (a + b) / 2, y: capY, w: (b - a) / 2, h: 6, corner: 4, until, inside: 1, red: 0.498, green: 0.188, blue: 0.259 });
  }
  if (shown) return;

  // Inside the phone, under the footage: how it sounds. Flat is a pause.
  const waveY = y + g.bh / 2 + 24, open = span(f, -0.1, 0.2);
  const bar = (x, loud, dim) => { const h = 1.25 + 12 * loud; R.add({ x, y: waveY, w: 1.25, h, corner: 1.25, inside: 2, alpha: open * (dim ? 0.34 : 0.9), red: 0.953, green: 0.937, blue: 0.918 }); };
  const first = (a, from) => Math.max(0, Math.floor((from - a) / 6));          // the first bar that can be seen, of a row that starts at a
  const loud = (i, dead) => (dead ? 0.02 : 0.16 + 0.84 * Math.abs(Math.sin(i * 1.37) * Math.cos(i * 0.41 + 0.7)));
  for (const p of parts) {
    const n = Math.floor(p.w / 6);
    if (cutting) { const a = c + p.z - z + 3; for (let i = first(a, c + 3); i < n; i++) { const x = a + i * 6; if (x >= c + half) break; if (x > c + 3) bar(x, loud(i + p.clip * 7, p.dead), p.shot < 0); } }
    if (p.shot >= 0) { const a = c + p.kept - t * g.k + 3, end = cutting ? c - 3 : c + half; for (let i = first(a, c - half); i < n; i++) { const x = a + i * 6; if (x >= end) break; if (x > c - half) bar(x, loud(i + p.clip * 7, false), false); } }
  }
  // What was cut turns to dots and falls, and lies there until it is done.
  const sink = 1 - smooth(span(f, BACK[0], BACK[0] + 0.3)), full = 0.96 * Math.sqrt(gone / g.gone) * sink, floor = y + g.ph / 2 - g.edge;
  const orange = { red: 0.965, green: 0.353, blue: 0.141, inside: 2 };
  if (full > 0) for (const d of heap) { const r = clamp((full - d.at) * 9); if (r <= 0) break; R.add({ x: d.x, y: d.y + (1 - sink) * 60, w: 2.7 * r, h: 2.7 * r, corner: 3, ...orange }); }
  const high = (g.ph / 2 - g.bh / 2) * 0.5;
  if (cutting) for (let i = after(dots, z - 682); i < dots.length && dots[i].z <= z; i++) {
    const d = dots[i], age = (z - d.z) / 620;
    const dy = top + (d.y + 0.5) * g.bh + d.vy * age + 720 * age * age, dx = c + d.vx * age - 2;
    if (dy < floor - high * full * 0.8) R.add({ x: dx, y: dy, w: d.r, h: d.r, corner: 4, ...orange });
  }
  // The line
  R.add({ x: c, y: y - 4, w: 1.5, h: g.bh / 2 + 26, corner: 1.5, ...orange });
  R.add({ x: c, y: y - g.bh / 2 - 30, w: 5, h: 5, corner: 5, ...orange });

  const togo = clamp(Math.ceil(N - rank(z)), 0, N);
  text(workN, String(togo));
  flag(workL, "data-one", togo === 1);
  flag(workL, "data-done", togo === 0);
  text(workT, clock(t));
  const say = FEED[part.clip].say, bad = say && !FEED[part.clip].good;
  const line = z < raws[0].from - 2 ? "" : bad ? say : CAPTIONS.findLast(([at]) => at <= t + 0.02)?.[1] ?? "";
  text(workS, line);
  flag(workS, "data-bad", Boolean(bad));
}

/** "One word at a time": the film says its lines the way captions like that do, and the last
 *  word is up by the time the picture is finished. */
function aWord(beat, f) {
  const all = $$(".w", beats[beat]), from = beat ? BEAT[beat] : g.first, now = Math.min(all.length - 1, Math.floor(span(f, from, REST[beat][0]) * all.length));
  all.forEach((w, i) => flag(w, "data-now", i === now));
}

// ---- the page's side of it ------------------------------------------------------------------------
let at = null, fresh = true, drawn = {};         // fresh: something changed that the scroll can't tell
let left = false;                                // the film has been on since the opening was
function tick(now, dt) {
  if (!ready || !root.classList.contains("live") || reel.hidden) { bin?.hush(); return false; }
  const y = view.y - g.y;
  if (y > g.tall + 40 || y < -page.vh - 40) { leave(true); bin.hush(); return false; }
  // A few frames behind the scroll, so a wheel's steps run together. A jump is a jump.
  if (at === null || Math.abs(y - at) > g.h * 1.6 || still.matches) at = y;
  else { at += (y - at) * (1 - Math.exp(-dt * 17)); if (Math.abs(y - at) < 0.3) at = y; }
  const S = at / g.h / g.way, f = (at + g.y - g.filmY) / g.h;
  let more = at !== y;

  const beat = g.film ? BEAT.findLastIndex((b, i) => f >= (i ? b : g.first)) : -1;
  beats.forEach((b, i) => flag(b, "data-on", i === beat));
  if (beat >= 0 && root.dataset.words === "1") aWord(beat, f);
  const work = g.film && (S > 0.56 || !g.intro), shown = g.film && f >= BACK[1];
  if (work && !phone._work) { quiet(); left = true; }
  else if (left && S < 0.1) { left = false; carryOn(); }
  phone._work = work;
  flag(phone, "data-work", work);
  flag(lane, "data-on", g.film && (S > 0.64 || !g.intro));
  flag(lane, "data-all", f > BACK[0]);
  flag(gate, "data-on", shown);
  flag(bezel, "data-reel", shown);
  if (shown && f < g.last) arrive(); else leave(f < BACK[0]);
  if (playing()) more = true;

  if (cutting(now, dt, S)) more = true;
  const secs = played();
  if (more || fresh || S !== drawn.S || secs !== drawn.secs || g.over !== drawn.over) {
    drawn = { S, secs, over: g.over }; fresh = false;
    if (frame(now, S, f)) more = true;
    const t = shown ? secs : mix(under(g.film ? feed(f) : 0).kept / g.k, 0, smooth(span(f, ...BACK)));
    move(ruler, g.bx - t * g.k, 0);
  }
  return more;
}

// When the reel in the phone gets to a cut, the wall cuts too, from the phone outwards.
// Where the reel doesn't start by itself the wall still does it a few times, on its own.
const RIPPLE = 0.36, SHY = 3400, EVERY = 1500, TIMES = 3;       // milliseconds a pixel; then when that begins, how often, and how many
let slow = 0;
function cutting(now, dt, S) {
  const wait = born ? now - born - SHY : 1e9, shy = !device.begun && born && wait < EVERY * TIMES;
  const shot = device.begun ? Math.max(0, BEATS.findLastIndex((c) => device.t >= c)) : clamp(Math.floor(wait / EVERY) + 1, 0, born ? TIMES : 0);
  const near = S < 0.7 && g.intro;
  if (near && !bin.asked && document.readyState === "complete" && !saver()) bin.load(g.clips);
  bin.follow(Math.min(shot, BEATS.length - 2), near && device.on, now, g.late);
  // It is the first thing to go when the page can't keep up. The stills still cut.
  if (bin.playing && !__DEV__ && !window.drawAnyway) { slow = mix(slow, dt > 0.042 ? 1 : 0, 0.04); if (slow > 0.6) bin.quit(); }
  return bin.frame(now) || Boolean(shy);
}
const saver = () => navigator.connection?.saveData || /2g|3g/.test(navigator.connection?.effectiveType ?? "");
/** The stone under a point on the screen, while the wall stands. */
function find(e) {
  const x = e.clientX, y = e.clientY + scrollY - g.y - Math.max(0, scrollY - g.y);
  if (scrollY - g.y > g.h * 0.2 || !g.intro || (Math.abs(x - g.ax) < g.pw / 2 && Math.abs(y - g.ay) < g.ph / 2)) return -1;
  return stones.findIndex(({ a }) => {
    const dx = x - a.x, dy = y - a.y, n = a.radii.length, i = Math.round((Math.atan2(dy, dx) / (Math.PI * 2)) * n + n) % n;
    return Math.hypot(dx, dy) < a.radii[i];
  });
}
// Point at a clip and it plays, the way it does in an editor's bin; the stills you skim, from
// one side to the other. A finger can't point, so there a tap plays it, or cuts to the next.
const turn = (s, by) => { if (by) { s.turn = (s.turn + by + s.cells.length) % s.cells.length; fresh = true; } };
function tap(e) {
  if (e.pointerType !== "touch" || !ready) return;
  const hit = find(e), s = stones[hit];
  if (s?.clip >= 0) bin.alone(hit, true); else if (s) { bin.alone(-1); turn(s, 1); }
  wake();
}
function hover(e) {
  if (e.pointerType === "touch" || !ready) return;
  const hit = find(e), s = stones[hit], n = s?.cells.length;
  if (n > 1) turn(s, Math.floor(clamp((e.clientX - s.a.x - s.a.left) / s.a.w, 0, 0.999) * n) - ((bin.shot + s.turn) % n));
  bin.alone(s?.clip >= 0 ? hit : -1);
  if (hit !== g.over) g.over = hit;
  wake();
}

/** The wall needs its two sheets to go up. The third, the reel's own shots, is for the film,
 *  and may come while the wall already stands. */
export async function start([cast, clips, shots]) {
  const first = await Promise.all([cast, clips]);
  R = renderer(canvas);
  if (!R) throw new Error("no graphics");
  for (const [i, image] of first.entries()) { R.sheet(i, image); await new Promise((go) => setTimeout(go)); }      // one at a time, so a slow phone can answer in between
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); ready = false; bin.quit(); dispatchEvent(new Event("cobble:lost")); });
  bin = startBin(R, SHEET.wall, stage, () => { fresh = true; wake(); });
  const paper = () => { R.paper(...getComputedStyle(document.body).backgroundColor.match(/[\d.]+/g).map(Number)); fresh = true; wake(); };
  paper();
  onTheme(paper);
  onMeasure(lay);
  lay();
  ready = true;
  g.over = -1;
  // The wall goes up once. Not if you come back to the page, or land further down it.
  born = root.classList.contains("seen") || scrollY > innerHeight * 0.5 ? 0 : performance.now();
  onFrame(tick);
  rests(() => (ready && g.film && !reel.hidden && root.classList.contains("live") ? [...(g.intro ? [[g.y, g.y]] : []), ...REST.map((f) => [f[0], f.at(-1)].map((v) => g.filmY + v * g.h))] : []));
  reel.addEventListener("pointermove", hover, { passive: true });
  reel.addEventListener("click", tap);
  reel.addEventListener("pointerleave", () => { g.over = -1; bin.alone(-1); wake(); });
  root.classList.add("up");
  if (document.readyState !== "complete") addEventListener("load", wake, { once: true });      // what plays in the wall comes after what the page needs
  shots.then((image) => { if (!ready) return; R.sheet(SHEET.shots, image); fresh = true; wake(); }).catch(() => { ready = false; dispatchEvent(new Event("cobble:lost")); });
  if (__DEV__) Object.assign(window, { cobbleStage: { g, stones: () => stones, frame, bin } });
  wake();
}
