// The stage behind the first part of the page. Twenty real clips lie in a pile. Scroll, and
// they queue up at the line: pauses and broken-off tries turn to dots and fall, what is worth
// keeping comes out the other side with its captions on. At the end the line opens into a
// phone and the finished reel plays.
//
// Everything in the film is a pure function of the scroll, so it runs backwards too. Only the
// pile has a life of its own: it is a physics world, and you can pick the stones up.
import { CUTS, FEED, FOCUS } from "../content/reel.mjs";
import { renderer } from "./gl.js";
import { $, $$, clamp, mix, onFrame, smooth, span, wake, wide } from "./loop.js";
import { clock, onMeasure, page } from "./page.js";
import { hull, outline, pebble, radius, world } from "./physics.js";
import { cut } from "./edits.js";
import { arrive, leave, played, playing } from "./reel.js";
import { avoid, HOP, mood, near as inSight, sit } from "./rider.js";
import { onTheme, theme } from "./theme.js";

const root = document.documentElement;
const reel = $(".reel"), intro = $(".intro"), how = $("#how"), pin = $(".pin"), canvas = $("[data-gl]");
const beats = $$(".beat"), jaws = $$(".cut"), nums = $(".nums"), nOut = $(".n-out"), nIn = $(".n-in"), says = $$(".says span");
const gate = $(".gate");
const put = (el, k, v) => { if (el[`_${k}`] !== v) { el[`_${k}`] = v; el.style[k] = v; } };
const flag = (el, k, on) => { if (el[`_${k}`] !== on) { el[`_${k}`] = on; el.toggleAttribute(k, on); } };

const PACE = 4.6;                 // how far the strip goes in a second of a dot’s fall, in rows
const shapes = FEED.map((_, i) => pebble(i + 3));
const g = {};
let R, clips, shots, raws = [], outs = [], total = 0, knots = [], cells = null;
let pile = null, cob = null, ready = false, born = 0, colours = {};
const none = new Float32Array(24).fill(-9), hits = none.slice();   // where stones landed, and when
let hitAt = 0, seconds = 0;

// ---- where things are ------------------------------------------------------------------------
/** Every line of words in an element, where it is now. */
function linesOf(el) {
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), r = document.createRange(), out = [];
  while (walk.nextNode()) if (walk.currentNode.data.trim() && !walk.currentNode.parentElement.closest(".sr")) { r.selectNodeContents(walk.currentNode); out.push(...r.getClientRects()); }
  return out.filter((b) => b.width > 1);
}
/** The film's words stand over its footage, with the counter and the mascot between them, and
 *  they can be any size: you can ask for them bigger. How far down does the footage have to
 *  start to keep clear of all of it? */
function clearOf() {
  const top = pin.getBoundingClientRect().top, last = beats.at(-1);
  let y = 0;
  for (const b of beats) for (const l of linesOf(b)) {
    const reach = l.right - g.cx, foot = l.bottom - l.height * 0.12 - top;
    if (b === last) { if (g.big) y = Math.max(y, foot + 18); }
    else y = Math.max(y, foot + (g.big ? (reach > -38 ? 146 : reach > -116 ? 68 : 18) : reach > -30 ? 106 : 74));
  }
  return y;
}
function lay() {
  if (!R) return;
  const big = wide.matches, y = scrollY, was = { w: g.w, ground: g.ground, rowH: g.rowH, rowY: g.rowY };
  const a = reel.getBoundingClientRect(), b = how.getBoundingClientRect();
  g.big = big;
  g.w = page.vw; g.h = canvas.clientHeight || innerHeight;
  g.ground = Math.min(page.dockTop, g.h);
  g.top = a.top + y; g.bottom = a.bottom + y;
  g.film = !how.hidden; g.intro = !intro.hidden;
  g.howTop = b.top + y; g.howBottom = b.bottom + y;
  g.cx = g.w / 2;
  // The phone at the end stands under the words on a small screen and beside them on a big one.
  const last = beats.at(-1), s = pin.style;
  let head = 0, scale = 1;
  const type = (k) => { scale = k; s.setProperty("--fit", k.toFixed(2)); };
  const stand = () => {
    const room = g.ground - 14 - head;
    g.gateH = Math.min(room, big ? 660 : 620, (g.w * 0.84 - 16) * (16 / 9) + 16);
    g.gateW = ((g.gateH - 16) * 9) / 16 + 16;
    g.rowH = ((g.gateW - 16) * 9) / 16;
    g.rowY = head + room / 2;
    s.setProperty("--last", big ? `${Math.max(240, g.cx - g.gateW / 2 - 44 - $(".beats").offsetLeft)}px` : "100%");
  };
  const under = () => {
    head = big ? 84 : last.offsetTop + $(".beats").offsetTop + last.offsetHeight + 18;
    stand();
    // He sits on the phone's right shoulder. Words that reach that far leave him room.
    if (!big && (linesOf(last).at(-1)?.right ?? 0) > g.cx + g.gateW / 2 - 82) { head += 24; stand(); }
  };
  type(1);
  under();
  // Words that need more room get it from the phone first. Then they give in a little.
  if (g.film) {
    const least = g.gateH * 0.74;
    while (clearOf() > g.rowY - g.rowH / 2 && scale > 0.6) { if (g.gateH > least) { head += 10; stand(); } else { type(scale - 0.04); if (!big) under(); } }
  }
  g.cutTop = g.rowY - g.rowH / 2 - (big ? 92 : 66);
  g.cell = (g.rowH * 9) / 190;
  g.sw = big ? clamp(g.h * 0.125, 84, 124) : clamp(Math.min(g.w * 0.205, g.ground * 0.15), 54, 100);
  read();
  s.setProperty("--row-y", `${g.rowY}px`); s.setProperty("--row-h", `${g.rowH}px`); s.setProperty("--ground", `${g.ground}px`);
  s.setProperty("--cut-top", `${g.cutTop}px`); s.setProperty("--gate-w", `${g.gateW}px`);
  R.size(g.w, g.h, Math.min(devicePixelRatio || 1, 2));
  if (was.rowH !== g.rowH || was.rowY !== g.rowY || was.ground !== g.ground) { strip(); if (was.rowH !== g.rowH) dust(); }
  const d = $("[data-device]").getBoundingClientRect();
  g.phone = [d.left + d.width / 2, d.top + y + d.height / 2, d.width / 2, d.height / 2];
  g.says = says.map((el) => el.offsetWidth); g.quote = says[9].offsetHeight;
  const from = pin.getBoundingClientRect().top;
  g.first = g.film ? linesOf(beats[0]).map((b) => [b.left - 6, b.top - from - 4, b.right + 6, b.bottom - from + 4]) : [];
  if (was.w !== g.w || !pile) { heap(!pile && !root.classList.contains("seen") && scrollY < innerHeight * 0.5, Boolean(pile)); g.list = cut.list.join(); }
  else {
    const d = g.ground - was.ground, list = cut.list.join();
    if (d) {
      pile.walls[0].d = -g.ground;
      for (const o of pile.bodies) { o.y += d; if (o.fly) o.fly.y += d; pile.place(o); }
    }
    // A new cut can move the words, and the pile makes room for them, or fills in behind them.
    if (!work && (pile.bodies.some(covers) || (g.list !== list && moved))) heap(false, true);
    g.list = list;
  }
  redraw();
}

/** The words and the button in the first screen: nothing in the pile may lie on them, and
 *  the dots stay under them. */
let words = [], moved = false, shown = [];
const REEL = [[0.21, 0.25, 0.79, 0.288], [0.13, 0.29, 0.87, 0.329], [0, 0.338, 1, 0.661]];     // its title, two lines, and its picture
function read() {
  const r = document.createRange(), y = scrollY - g.top, was = words;
  words = g.intro ? $$(".h1 .ln, .lede, .get > *", intro).flatMap((el) => {
    r.selectNodeContents(el);
    const b = (el.matches(".btn,.qr") ? el : r).getBoundingClientRect();
    return b.width ? [[b.left - 6, b.top + y - 4, b.right + 6, b.bottom + y + 3]] : [];
  }) : [];
  // The reel on the app's screen: stones may lie on it, he doesn't sit in front of it.
  const v = $(".live-reel").getBoundingClientRect();
  shown = REEL.map(([l, t, r, b]) => [v.left + v.width * l, v.top + y + v.height * t, v.left + v.width * r, v.top + y + v.height * b]);
  moved = words.length !== was.length || words.some((b, i) => b.some((v, k) => Math.abs(v - was[i][k]) > 3));
  // The dots pile up like a hill (gl.js): as high as they can be under every line of text.
  const x = g.w * (g.big ? 0.62 : 0.5), spread = g.w * 0.34;
  g.heap = [x, spread, words.reduce((h, [l, t, right, b]) => {
    const off = (clamp(x, l, right) - x) / spread;
    return t > g.ground ? h : Math.min(h, Math.max(9, g.ground - b) / (1.2 * Math.exp(-off * off)));
  }, g.big ? 175 : 150)];
}
/** In the film the dots pile up where they land, just left of the line. The pile grows with
 *  what has been cut, but stays under the footage, and its right side stays under what he says
 *  there. Gives its middle, its spread, its height and its spread on the right. */
function mound(fill, open) {
  const lean = Math.max(50, g.w * 0.06), foot = g.rowY + g.rowH / 2, spread = 60 + g.w * (0.1 + 0.2 * fill);
  const high = 24 + clamp((g.ground - foot - 6) / 1.2 - 24, 0, 170) * Math.sqrt(fill);
  // How wide it can be on the right and still be under words this deep, this far from the line
  const under = (deep, off) => { const k = (high * 1.2) / Math.max(12, g.ground - foot - 14 - deep - 10); return k > 1 ? Math.min(spread, (lean + off) / Math.sqrt(Math.log(k))) : spread; };
  const kept = (raws[9].x + raws[9].w) / total;
  return [g.cx - lean, spread, high, mix(mix(under(g.quote, 16), under(18, 6), span(fill, kept, kept + 0.12)), spread, open)];
}
const meets = ([l, t, r, b], x0, y0, x1, y1) => x1 > l && x0 < r && y1 > t && y0 < b;
const over = (...box) => words.some((w) => meets(w, ...box));
const hides = (pts) => { const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]); return over(Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)); };
const covers = (b) => hides(b.wp);

/** The film's strip: raw clips with pauses between them, and what each one becomes. */
function strip() {
  const h = g.rowH, w = (h * 252) / 184, gap = h * 0.3;
  let x = 0;
  raws = FEED.map((f, i) => { const it = { ...f, i, x, w, wide: 0 }; x += w + gap * (i > 9 ? 0.6 : 1); return it; });
  total = raws.at(-1).x + w;
  let o = 0;
  outs = [];
  for (const r of raws) for (const j of r.out) {
    const wide = (clamp((CUTS[j + 1] - CUTS[j]) * 95, 200, (190 * 16) / 9) / 190) * h;
    outs[j] = { j, x: o, w: wide, from: r.i };
    o += wide + h * 0.022;
    r.wide += wide + h * 0.022;
  }
  // How far the strip has gone at each point of the scroll: a beat for the pauses, a moment for
  // each try that broke off and a good look at the one that didn't, then faster and faster, and on until the slowest dot has landed (gl.js, DOT_V).
  const end = total + PACE * h * ((190 + Math.sqrt(36100 + 3760 * (g.ground - g.rowY + h / 2))) / 1880);
  knots = curve([[0, -h * 0.62], [0.05, -h * 0.34], [0.25, raws[4].x - gap * 0.55], [0.455, raws[9].x - gap * 0.3], [0.6, raws[10].x - gap * 0.3], [0.82, total + h * 0.08], [0.94, end], [1, end]]);
}
/** A smooth curve through points that never goes back (Fritsch and Butland's tangents). */
function curve(p) {
  const d = p.slice(1).map(([x, y], i) => (y - p[i][1]) / (x - p[i][0]));
  const m = p.map((_, i) => (i === 0 ? d[0] : i === p.length - 1 ? 0 : d[i - 1] * d[i] <= 0 ? 0 : 3 / ((1 + 1 / 3) / d[i - 1] + (2 - 1 / 3) / d[i])));
  return (x) => {
    let i = p.findIndex((_, k) => k + 1 < p.length && x < p[k + 1][0]);
    if (i < 0) return p.at(-1)[1];
    const [x0, y0] = p[i], [x1, y1] = p[i + 1], h = x1 - x0, t = clamp((x - x0) / h), t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * h * m[i] + (3 * t2 - 2 * t3) * y1 + (t3 - t2) * h * m[i + 1];
  };
}

/** Every dot that will fall: all of a try that broke off, a sprinkle from what is trimmed,
 *  and the dotted line that is a pause. Colours come from the clips. */
function dust() {
  if (!cells) return;
  const c = g.cell, out = [], h = g.rowH;
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
  const push = (x, y, col, a) => out.push(x, y, col[0], col[1], col[2], a, rnd(), rnd(), rnd());
  for (const r of raws) {
    const keep = r.out.length ? 0.1 : 1, s = shapes[r.i], im = cells[r.raw];
    for (let mx = Math.ceil(r.x / c); (mx + 0.5) * c < r.x + r.w; mx++) for (let my = Math.floor(-h / 2 / c); my * c < h / 2; my++) {
      const x = (mx + 0.5) * c, y = (my + 0.5) * c, qx = (x - r.x - r.w / 2) / (r.w / 2), qy = y / (h / 2);
      if (Math.hypot(qx, qy) > radius(s, Math.atan2(qy, qx)) * 0.985 || rnd() > keep) continue;
      const k = (Math.min(im.h - 1, Math.floor((qy * 0.5 + 0.5) * im.h)) * im.w + Math.min(im.w - 1, Math.floor((qx * 0.5 + 0.5) * im.w))) * 4;
      push(x, y, [im.d[k] / 255, im.d[k + 1] / 255, im.d[k + 2] / 255], 1);
    }
    const next = raws[r.i + 1];
    if (next) for (let x = r.x + r.w + c * 0.7; x < next.x - c * 0.4; x += c) push(x, 0, [0, 0, 0], 0);
  }
  R.dots(new Float32Array(out));
}
function readCells(bitmap) {
  const w = 42, h = 31, c = new OffscreenCanvas(w, h), x = c.getContext("2d", { willReadFrequently: true });
  return Array.from({ length: 20 }, (_, i) => { x.drawImage(bitmap, (i % 5) * 252, Math.floor(i / 5) * 184, 252, 184, 0, 0, w, h); return { w, h, d: x.getImageData(0, 0, w, h).data }; });
}

// ---- the pile ------------------------------------------------------------------------------------
const COB = [[30, 160], [13, 150], [8, 135], [13, 92], [27, 46], [44, 26], [70, 13], [112, 7], [150, 14], [173, 30], [187, 74], [194, 135], [189, 152], [170, 160]];
/** Where a thrown stone is, u of the way there, and how it is turned. */
const flight = ({ from, x, y, a, up, spin }, u) => { const e = 1 - (1 - u) ** 1.7; return [mix(from, x, e), y - up * 4 * u * (1 - u) * (1.25 - 0.25 * u), a + spin * (1 - e)]; };
/** Would it pass in front of the words on its way? */
const crosses = ({ pts, fly }) => {
  for (let u = 0.04; u < 1; u += 0.04) {
    const [x, y, a] = flight(fly, u), c = Math.cos(a), s = Math.sin(a);
    if (hides(pts.map(([i, j]) => [x + i * c - j * s, y + i * s + j * c]))) return true;
  }
  return false;
};
/** The pile is solved first, out of sight, one layer let down onto the last: thin on the left,
 *  deeper on the right. A stone that would lie on the words is left out, and comes in later
 *  with the queue. Then every stone is thrown in from the right, lands exactly where it will
 *  rest, and is handed to the physics as it lands. He watches from the playhead, and hops up
 *  as the stone he is going to sit on comes down. */
const WHO = [[0, 7, 14, 1, 8, 15, 2, 9, 16, 3, 10, 17, 4, 11, 18, 5, 12, 19, 6, 13], [0, 5, 12, 2, 10, 17, 1, 7, 15, 3, 19]];
let bodyOf = [], work = null, toss = false;
function heap(tossed, now) {
  const big = g.big, who = WHO[big ? 0 : 1], w = g.sw, h = (w * 184) / 252, right = g.w + w * 0.1;
  let seed = 7;
  const rnd = () => ((seed = (seed * 48271) % 2147483647) - 1) / 2147483646;
  pile = world({ gravity: 3000, friction: 0.7 });
  pile.wall(0, -1, -g.ground);
  pile.wall(1, 0, -w * 0.4);
  pile.wall(-1, 0, -g.w - w * 0.6);
  const top = big ? 2 : 1, second = big ? 6 : 4, row = who.length - top - second;
  const packed = Math.min(big ? row - 2 : row, Math.floor((right - g.w * (big ? 0.27 : 0)) / (w * 1.03)));
  const spots = [
    Array.from({ length: row }, (_, k) => (k < row - packed ? g.w * mix(0.02, 0.27, (k + 0.45) / (row - packed)) : right - (row - 1 - k) * w * 1.03)),
    Array.from({ length: second }, (_, k) => mix(g.w * (big ? 0.665 : 0.42), g.w - w * 0.05, k / (second - 1))),
    Array.from({ length: top }, (_, k) => g.w - w * (0.1 + 0.95 * (top - 1 - k))),
  ];
  bodyOf = Array(20).fill(null);
  cob = null;
  let k = 0;
  work = (function* () {
    const rest = function* () { for (let t = 0, n = 0; t < 3; t += 1 / 120) { pile.tick(1 / 120); if (pile.asleep) return; if (++n % 14 === 0) yield; } };
    for (const [layer, xs] of spots.entries()) {
      for (const x of xs) {
        const i = who[k++], a = (rnd() - 0.5) * (layer ? 1 : 1.5);
        bodyOf[i] = pile.add({ pts: outline(shapes[i], w / 2, h / 2), i, x, y: g.ground - h * (0.62 + layer * 1.06), a });
      }
      yield* rest();
      for (let bad; (bad = pile.bodies.filter(covers)).length;) {
        for (const b of bad) { pile.take(b); bodyOf[b.i] = null; }
        yield* rest();
      }
    }
    const size = big ? 1.5 : 1.42, base = big ? 58 : 46, u = (base * size) / 214, want = g.w * (big ? 0.585 : 0.36);
    // He sits on top of a stone with room around him and nothing to read behind him, the nearest one to
    // where we want him. Where there is no such place he waits on the playhead.
    const tops = pile.bodies.map((b) => b.wp.reduce((p, q) => (q[1] < p[1] ? q : p)));
    const cost = ([x, y]) => Math.abs(x - want) + (g.ground - y) * 0.3;
    const clear = (x, y, k = u) => ![...words, ...shown].some((b) => meets(b, x - 104 * k, y - 176 * k, x + 104 * k, y));
    const places = tops.filter(([x, y]) => x > 120 * u && x < g.w - 104 * u && clear(x, y)
      && tops.every(([ox, oy]) => oy >= y - 6 * u || Math.abs(ox - x) > 100 * u + w * 0.42)).sort((p, q) => cost(p) - cost(q));
    for (const [x, y] of places) {
      const c = pile.add({ pts: hull(COB.map(([px, py]) => [(px - 101) * u, (py - 112) * u])), x, y: y - 50 * u, upright: 160, density: 0.8 });
      yield* rest();
      if (clear(c.x, c.y + 48 * u, u * 0.88)) { cob = Object.assign(c, { size, foot: 48 * u }); break; }
      pile.take(c);                                  // he slid off to where he is in the way: the next one
    }
    const near = cob ? pile.bodies.filter((b) => b !== cob && Math.abs(b.x - cob.x) < w * 1.3 && b.y - cob.y < h * 1.8) : [];
    pile.bodies.forEach((b, n) => {
      Object.assign(b, { vx: 0, vy: 0, w: 0 });
      if (!tossed) return;
      const far = 1 - clamp(b.x / g.w);
      b.on = false;
      if (b === cob) { b.fly = { x: b.x, y: b.y, a: b.a, from: b.x, up: 0, spin: 0, t0: Math.max(0.05, ...near.map((o) => o.fly.t0 + o.fly.t + 0.06 - HOP)), t: HOP }; return; }
      b.fly = { x: b.x, y: b.y, a: b.a, from: g.w + w * 1.2, up: h * (mix(1.35, 0.55, Math.min(1, far * 1.5)) + rnd() * 0.25), spin: 1.6 + rnd() * 2.4, t0: 0.05 + n * 0.036, t: 0.5 + far * 0.2 };
      for (let i = 0; i < 12 && crosses(b); i++) b.fly.up *= 0.8;       // as high as it goes without passing the words
    });
    if (tossed) mood("wow", 900);
    pile.onHit = null;
    born = seconds; toss = tossed; ready = !tossed; work = null;
    pile.wake();
  })();
  if (now) while (work) work.next();
  wake();
}
/** Stones in the air. True while there are any. */
function throwIn() {
  let air = false;
  for (const b of pile.bodies) if (b.fly) {
    const f = b.fly, u = (seconds - born - f.t0) / f.t;
    air = true;
    if (u < 0) { b.x = 1e5; continue; }
    if (u < 1) {
      [b.x, b.y, b.a] = flight(f, u);
      continue;
    }
    // Down. The ones around it feel it.
    Object.assign(b, { x: f.x, y: f.y, a: f.a, vx: 0, vy: 90, w: 0, on: true, fly: null });
    pile.place(b);
    if (b === cob) mood("wow", 600);
    if (f.y > g.ground - g.sw * 0.6) ripple(f.x, 0.55);
    for (const o of pile.bodies) if (o.on && o !== b && Math.abs(o.x - b.x) < g.sw * 1.4 && Math.abs(o.y - b.y) < g.sw * 1.3) { o.vy -= 70; o.w += (o.x < b.x ? -1 : 1) * 0.5; }
    pile.wake();
  }
  return air;
}
function ripple(x, s) { hits.set([x, seconds, s, 0], (hitAt = (hitAt + 1) % 6) * 4); wake(); }

// ---- drawing ----------------------------------------------------------------------------------------
const data = { stones: new Float32Array(22 * 24), shots: new Float32Array(22 * 24) };
const stone = (n, i, x, y, w, h, a, left, breaks) => {
  const s = shapes[i], c = FEED[i].raw, u = (c % 5) / 5, v = Math.floor(c / 5) / 4;
  data.stones.set([x, y, w / 2, h / 2, Math.cos(a), Math.sin(a), 0, 1, u + 0.0012, v + 0.002, u + 0.1988, v + 0.248, s.n, ...s.a, ...s.p, breaks, left, 1e5], n * 22);
};
const shot = (n, j, x, w, left, right) => {
  // Trimmed around what matters in the picture; never squeezed.
  const h = g.rowH, full = (h * 16) / 9, k = w / full, u0 = clamp(FOCUS[j] - k / 2, 0, 1 - k), cu = (j % 4) / 4, cv = Math.floor(j / 4) / 4;
  data.shots.set([x + w / 2, g.rowYc, w / 2, h / 2, 1, 0, 1, 1, cu + (u0 / 4) * 0.996 + 0.0005, cv + 0.001, cu + ((u0 + k) / 4) * 0.996 + 0.0005, cv + 0.249, 0, 0, 0, 0, 0, 0, 0, 0, left, right], n * 22);
};
export const film = { p: 0, s: 0, open: 0 };

let beat = -1, lastOut = "", lastIn = "", spoken = null;
// The picture on the canvas stays there until something in it changes, so it is only drawn then:
// the reel in the phone up top can play for half a minute over a pile that is fast asleep.
let drawnAt = -1, same = 0;
const redraw = () => { same = 0; wake(); };
function setBeat(i) {
  if (i === beat) return;
  beat = i;
  beats.forEach((b, k) => b.toggleAttribute("data-on", k === i));
}
/** Ask for one word at a time and the film's headlines are cut like that too: one word on
 *  screen, and the next as you scroll. u is how far through its part of the film we are. */
function speak(u) {
  if (beat < 0 || root.dataset.words !== "1") return;
  const all = $$(".h2 .w", beats[beat]), el = all[clamp(Math.floor(u * all.length * 1.15), 0, all.length - 1)];
  if (!el || el.hasAttribute("data-now")) return;
  spoken?.toggleAttribute("data-now", false);
  el.toggleAttribute("data-now", true);
  spoken = el;
}

/** Where the reel is on the finished strip at time t: the strip runs behind the phone like
 *  the app's timeline, clips moving under a playhead that stays put. */
const along = (t) => { let j = CUTS.findIndex((c, i) => t < (CUTS[i + 1] ?? 99)); j = clamp(j, 0, 15); return outs[j].x + outs[j].w * clamp((t - CUTS[j]) / (CUTS[j + 1] - CUTS[j])); };

function frame(now, dt) {
  if (!R || root.classList.contains("live") === false) return false;
  seconds += dt;
  const y = page.y = scrollY, vh = innerHeight;
  if (y > g.bottom + 40 || y + vh < g.top - 40 || reel.hidden) { leave(); if (beat !== -1) setBeat(-1); return false; }
  // The canvas and the words are both sticky: where they are now, in the window
  const stuck = Math.max(0, g.top - y), top = stuck || Math.min(0, g.bottom - g.h - y);
  const pinTop = Math.max(g.howTop - y, Math.min(0, g.howBottom - g.h - y));
  const run = g.howBottom - g.howTop - g.h;
  const p = g.film ? clamp((y - g.howTop) / run) : 0;
  const q = g.film ? (g.intro ? span(y, g.howTop - vh * 0.9, g.howTop - vh * 0.06) : 1) : 0;
  const s = g.film ? knots(p) : -g.rowH;
  const open = smooth(span(p, 0.85, 0.915)), rewind = smooth(span(p, 0.895, 0.965));
  film.p = p; film.s = s; film.open = open;
  g.rowYc = g.rowY + pinTop - top;

  // The pile
  if (work) { const t = performance.now(); while (work && performance.now() - t < 5) work.next(); }
  const air = !work && toss && throwIn(), moving = work ? true : pile.tick(dt) || air;
  if (toss && !work && !air) toss = false;
  if (!work && !air) ready = true;
  const busy = moving || seconds - hits[hitAt * 4 + 1] < 0.8 || seconds - born < 1.3 || playing();
  if (busy || y !== drawnAt) same = 0;
  drawnAt = y;
  if (++same > 3) return false;

  // The raw side: from the pile to the queue, then through the line
  let n = 0, across = false;
  const w = raws[0].w, h = g.rowH;
  for (let i = raws.length - 1; i >= 0; i--) {
    const r = raws[i], x1 = g.cx + r.x + w / 2 - s;
    const e = q >= 1 ? 1 : smooth(clamp(q * 1.55 - (Math.min(i, 9) / 9) * 0.55));
    if (e >= 1) {
      if (x1 + w / 2 < g.cx || x1 - w / 2 > g.w) continue;
      stone(n++, i, x1, g.rowYc, w, h, 0, g.cx, r.out.length ? 0 : 1);
      continue;
    }
    const b = bodyOf[i];
    if (work && q < 0.02) continue;
    if (!b) { const x = x1 + (1 - e) * g.w * 0.7; if (x - w / 2 < g.w && q > 0.2) stone(n++, i, x, g.rowYc, w, h, 0, -1e5, 0); continue; }
    if (b.x > 5e4 && q <= 0) continue;
    const upright = Math.round(b.a / 6.28319) * 6.28319, k = mix(g.sw, w, e), a = mix(b.a, upright, e);
    const cx = mix(b.x, x1, e), cy = mix(b.y, g.rowYc, e) - Math.sin(Math.PI * e) * h * 0.34;
    stone(n++, i, cx, cy, k, (k * 184) / 252, a, -1e5, 0);
    // The film's first words wait until the stones on their way to the queue are clear of them.
    const c = Math.abs(Math.cos(a)), t = Math.abs(Math.sin(a)), dx = (k / 2) * (c + t * 0.73), dy = (k / 2) * (t + c * 0.73), at = cy + top - pinTop;
    across ||= g.first.some((b) => meets(b, cx - dx, at - dy, cx + dx, at + dy));
  }

  // The finished side
  let made = 0, sec = 0, left = 0;
  for (const r of raws) {
    const f = clamp((s - r.x) / r.w);
    made += f * r.wide;
    if (f < 1) left++;
    for (const j of r.out) { const share = r.out.length > 1 ? clamp(f * 2 - (j === r.out[0] ? 0 : 1)) : f; sec += share * (CUTS[j + 1] - CUTS[j]); }
  }
  const at = mix(made, along(played()), rewind);
  let m = 0;
  if (made > 0) for (const o of outs) {
    const x = g.cx - at + o.x;
    if (x > g.w || x + o.w < 0 || (open < 0.5 && x > g.cx)) continue;
    shot(m++, o.j, x, o.w, -1e5, open < 0.5 ? g.cx : 1e5);
  }

  R.clear();
  const near = smooth(q), fill = clamp(s / total), pileUp = mound(fill, open);
  R.floor({
    ground: g.ground - Math.min(0, top), now: seconds, alpha: (theme() === "dark" ? 1 : 0.7) * (1 - span(-top, 0, vh * 0.3)), ink: colours.dot,
    heap: [...[0, 1, 2].map((i) => mix(g.heap[i], pileUp[i], near)), mix(!work ? clamp((seconds - born - 0.3) * 1.1) : 0, clamp(0.25 + fill * 3), near)],
    right: mix(g.heap[1], pileUp[3], near), hits: near < 0.6 ? hits : none, phone: [g.phone[0], g.phone[1] - y - top, g.phone[2], g.phone[3]],
  });
  const u = { line: g.cx, s, rowY: g.rowYc, fringe: h * 0.52, cell: g.cell, round: 0 };
  R.fall({ ...u, ground: g.ground - Math.min(0, top), pace: h * PACE, show: q >= 1 ? 1 : 0, right: g.w, accent: colours.accent, muted: colours.muted });
  if (__DEV__) film.drawn = { n, top, stones: data.stones };
  R.draw("stones", clips, data.stones, n, { ...u, round: 0 });
  R.draw("shots", shots, data.shots, m, { ...u, round: Math.min(10, h * 0.055) });

  // The words and the line, which are ordinary page
  const grow = smooth(span(q, 0.42, 1)), tall = g.ground - g.cutTop + 20;
  jaws.forEach((el, i) => {
    put(el, "transform", `translate(${((i ? 1 : -1) * open * (g.gateW / 2 - 4)).toFixed(1)}px, ${((1 - grow) * tall).toFixed(1)}px)`);
    put(el, "opacity", (1 - span(open, 0.72, 1)).toFixed(3));
  });
  const b2 = raws[4].x - h * 0.12, b3 = raws[10].x - h * 0.1;
  setBeat(q < 0.35 || across ? -1 : open > 0.02 ? 4 : s < 0 ? 0 : s < b2 ? 1 : s < b3 ? 2 : 3);
  speak([(span(q, 0.35, 1) + span(s, -h, 0)) / 2, span(s, 0, b2), span(s, b2, b3), span(s, b3, total), span(p, 0.855, 0.95)][beat]);
  flag(nums, "data-on", s > -h * 0.3 && open < 0.02);
  const a = clock(sec), b = left > 0 ? (left === 20 ? "20 clips" : `${left} to go`) : "";
  if (a !== lastOut) nOut.textContent = lastOut = a;
  if (b !== lastIn) nIn.textContent = lastIn = b;
  // What he says on each clip, or its length. One that would touch the one before it waits, and
  // the whole sentence waits until there is room for all of it.
  let edge = -1e5;
  raws.forEach((r, i) => {
    const el = says[i], x0 = g.cx + r.x - s, x1 = x0 + r.w, lw = g.says[i];
    const x = Math.min(Math.max(x0 + 8, g.cx + 16), Math.max(x1 - lw, r.good ? g.cx + 16 : -1e4)), on = q > 0.97 && lw > 0 && x1 > g.cx + 4 && x0 < g.w && x > g.cx + 6 && x > edge && !(r.good && x + lw > g.w - 8);
    if (on) { put(el, "transform", `translateX(${x.toFixed(1)}px)`); edge = x + lw + 12; }
    put(el, "opacity", on ? "1" : "0");
  });
  flag(gate, "data-on", open > 0);
  if (open > 0) { gate.style.setProperty("--open", open.toFixed(4)); gate.style.setProperty("--drop", `${((1 - open) * (g.cutTop - g.rowY + g.gateH / 2)).toFixed(1)}px`); }

  if (open > 0.6 && pinTop > -vh * 0.62) arrive(); else leave(p < 0.84);
  return busy || playing() || same < 3;
}

// ---- where he sits ----------------------------------------------------------------------------------------
function seats() {
  const stageTop = () => { const s = Math.max(0, g.top - scrollY); return s || Math.min(0, g.bottom - g.h - scrollY); };
  const pinTop = () => Math.max(g.howTop - scrollY, Math.min(0, g.howBottom - g.h - scrollY));
  const live = () => R && root.classList.contains("live") && !reel.hidden && scrollY < g.bottom;
  const queue = () => (g.film ? (g.intro ? span(scrollY, g.howTop - innerHeight * 0.9, g.howTop - innerHeight * 0.06) : 1) : 0);
  // One seat for the whole ride: on the pile, down to the ground as the stones leave, up with
  // the line, and onto the phone, until it has gone off the screen with him.
  sit("stage", 1, () => {
    if (!live()) return null;
    const q = queue(), top = stageTop(), floor = g.ground + top, size = g.big ? 1.12 : 1;
    const here = (seat) => (inSight(seat.y, seat.s) ? seat : null);
    if (q <= 0.42) {
      if (work || !g.intro) return null;
      // With no place for him on the pile he comes up with the line, from where it starts.
      if (!cob) return q > 0.15 ? here({ x: g.cx, y: floor, s: size, shy: true, between: true, mood: "happy", page: top !== 0 }) : null;
      if (cob.x > 5e4) return null;
      // The pile stays while the page moves on behind it, so there he ducks behind his stone.
      const c = Math.cos(cob.a), s = Math.sin(cob.a), k = smooth(span(q, 0.03, 0.4)), shy = scrollY > g.top + 4 && !cob.hold;
      return here({ shy, between: k > 0 && k < 1, x: mix(cob.x - s * cob.foot, g.cx, k), y: mix(cob.y + c * cob.foot + top, floor, k), r: cob.a * (1 - k), s: mix(cob.size, size, k), mood: cob.hold || cob.fly ? "wow" : "happy", page: top !== 0 });
    }
    if (!g.film) return null;
    const rise = smooth(span(q, 0.42, 1)), line = pinTop() + g.cutTop + (1 - rise) * (g.ground - g.cutTop + 20), o = film.open;
    if (o <= 0) return here({ x: g.cx, y: Math.min(floor, line), s: size, mood: film.s > raws[4].x - g.rowH * 0.5 && film.s < raws[9].x ? "focused" : "neutral", page: line < floor && pinTop() !== 0 });
    return here({ x: g.cx + (g.big ? 0 : (g.gateW / 2 - 52) * o), y: mix(g.cutTop, g.rowY - g.gateH / 2 + 2, o) + pinTop(), s: size, mood: "happy", page: pinTop() !== 0 });
  });
  // The film's first words come up as he goes to the line, and he keeps clear of them.
  avoid(() => { const q = live() ? queue() : 0; return q > (cob ? 0.3 : 0.1) && q < 1 ? g.first.map(([l, t, r, b]) => [l, t + pinTop(), r, b + pinTop(), 14]) : []; });
}

// ---- hands on --------------------------------------------------------------------------------------------------
function touch() {
  let held = null, spent = false;
  const at = (e) => [e.clientX, e.clientY - Math.max(0, g.top - scrollY)];
  // A stone lying over the phone's own controls comes first: it is what you can see. That is
  // why these listen on the way down, before the page does.
  const free = (e) => R && !reel.hidden && scrollY < g.howTop - innerHeight * 0.86 && !e.target.closest?.("a,button:not(.dev-ask,.dev-play),input,form,[data-dock],.qr");
  addEventListener("pointerdown", (e) => {
    spent = false;
    if (e.pointerType !== "mouse" || e.button || !free(e)) return;
    const b = pile.at(...at(e), 2);
    if (!b) return;
    e.preventDefault();
    e.stopPropagation();
    spent = true;
    getSelection()?.removeAllRanges();
    held = b;
    pile.grab(b, ...at(e));
    root.dataset.grab = "held";
    wake();
  }, true);
  addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse") return;
    if (held) { [held.hold.x, held.hold.y] = at(e); pile.wake(); wake(); return; }
    const over = free(e) && Boolean(pile.at(...at(e), 2));
    if (over !== (root.dataset.grab === "over")) { if (over) root.dataset.grab = "over"; else delete root.dataset.grab; }
  }, { passive: true });
  const drop = () => { if (held) { held.hold = null; held = null; delete root.dataset.grab; pile.wake(); wake(); } };
  addEventListener("pointerup", drop);
  addEventListener("pointercancel", drop);
  addEventListener("blur", drop);
  // On a phone a tap gives a stone a nudge, so scrolling stays scrolling.
  addEventListener("click", (e) => {
    if (spent) { spent = false; e.preventDefault(); e.stopPropagation(); return; }
    if (e.pointerType === "mouse" || !e.pointerType || !free(e)) return;
    const b = pile.at(...at(e), e.target.closest?.("button") ? 0 : 10);
    if (!b) return;
    e.stopPropagation();
    b.vy -= 620; b.vx += (b.x - e.clientX) * 5; b.w += (b.x > e.clientX ? 1 : -1) * 5;
    if (b === cob) mood("wow", 900);
    pile.wake(); wake();
  }, true);
}

const hex = (name) => { const v = getComputedStyle(root).getPropertyValue(name).trim(); return [1, 3, 5].map((i) => parseInt(v.slice(i, i + 2), 16) / 255); };
const paint = () => { colours = { dot: hex("--dot"), accent: hex("--accent"), muted: hex("--muted") }; redraw(); };

export async function start(images) {
  R = renderer(canvas);
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); R = null; dispatchEvent(new Event("cobble:lost")); });
  paint();
  const [a, b] = await images;
  clips = R.image(a); shots = R.image(b);
  cells = readCells(a);
  onTheme(paint);
  onMeasure(lay);
  lay();
  seats();
  touch();
  onFrame(frame);
  canvas.dataset.ready = "";
  // A phone may throw the picture away while you are in another app.
  addEventListener("visibilitychange", redraw);
  addEventListener("pageshow", redraw);
  redraw();
}
if (__DEV__) window.__stage = { g, get pile() { return pile; }, get cob() { return cob; }, get raws() { return raws; }, film, get ready() { return ready; } };
