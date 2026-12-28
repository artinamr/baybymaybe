// The mascot. There is one of him, and he is always sitting on something real: a stone in
// the pile, the line while it cuts, the phone when it is done, or the playhead down here.
// He goes where it goes, off the screen too. When his seat changes he hops to the next one if
// nothing is in the way. If there is, he goes down behind the one and comes up from behind the
// other. On the playhead he keeps out of the way of what you are reading or watching: with
// words or footage behind him, or on their way there as you scroll, he ducks until only the
// top of his head shows, and if there is something behind that too he goes right down. He
// comes back up in the gaps. On an answer he looks for a clear spot first.
import { $, clamp, mix, onFrame, smooth, still, wake, wide } from "./loop.js";
import { onMeasure, page } from "./page.js";

const el = $("[data-rider]");
const seats = [];
export const HOP = 0.42;
let seat = null, k = 1, leap = 0, from = null, lastY = scrollY, base = "happy", timer = 0;
let duck = 0, met = [-1e9, -1e9], nap = false, rest = 0, spot = null;
let speed = 0, off = false, brisk = false, cover = false, along = false;       // how fast you scroll (px a second), whether he is on his way out or in, and what he sits on
const AHEAD = 0.28;                                 // seconds it takes him to go right down
const pos = { x: 0, y: 0, r: 0, s: 1 };

/** A place to sit: at() gives {x, y, r, s, mood, shy} on screen, or null when it isn't there.
 *  x, y is the point under him. The seat with the highest order wins. A seat with more than
 *  one place on it says which with spot, and he hops when that changes. On a shy one he ducks
 *  for what is behind him, and once he is down he stays down between two places. The timeline
 *  and an answer cover him when he ducks. Anywhere else he is cut off where he sits. What moves
 *  with the page takes him along (page). at(true) asks where it is while he is leaving, whether
 *  or not he is still wanted there. */
export function sit(name, order, at) {
  seats.push({ name, order, at });
  seats.sort((a, b) => b.order - a.order);
  wake();
}
export function mood(name, ms = 0) {
  if (!el) return;
  clearTimeout(timer);
  el.dataset.mood = name;
  if (ms) timer = setTimeout(() => { el.dataset.mood = base; wake(); }, ms);
  wake();
}
export const where = () => pos;
/** Could you see him sitting at this height, or will you in a moment, the way you are scrolling? */
export const near = (y, s = 1) => y > 8 + Math.min(0, speed) * AHEAD && y - size(s)[0] < page.dockTop - 4 + Math.max(0, speed) * AHEAD;
const seen = (p) => p.y > 8 && p.y - size(p.s)[0] < page.dockTop - 4;
/** Would the open answer hide him there? Then he sits on the answer instead. */
const card = $("[data-panel]");
function under({ x, y, s, cover }) {
  if (cover || card.hidden) return false;
  const b = card.getBoundingClientRect(), [tall, , half] = size(s);
  return x + half > b.left && x - half < b.right && y > b.top && y - tall < b.bottom;
}

// Every line of text, every picture and everything you can press on the page, where it is and
// how much it matters (words and buttons, then footage, then the app’s screen), read again
// whenever the page is measured.
let lines = null;
const live = () => document.documentElement.classList.contains("live"), gate = $(".gate");
const SKIP = ".sr,.dock,.drop,[hidden],[aria-hidden='true']:not(.giant,.floor),svg,script,style,noscript,html.live .how .pin";
function read() {
  const y = scrollY, r = document.createRange(), out = [];
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
    acceptNode: (n) => (n.nodeType === 3 ? (n.data.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP) : n.matches(SKIP) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_SKIP),
  });
  while (walk.nextNode()) {
    r.selectNodeContents(walk.currentNode);
    for (const b of r.getClientRects()) if (b.width > 1) out.push([b.left, b.top + y, b.right, b.bottom + y, 14]);
  }
  for (const n of document.querySelectorAll("#main :is(img, video, .sv, input, .btn, summary svg, .tryit i, :not(.tryit li) > button)")) {
    const b = n.getBoundingClientRect();
    if (b.width > 1 && !(live() && n.closest(".pin"))) out.push([b.left, b.top + y, b.right, b.bottom + y, n.matches(".device :is(img, button)") ? 1 : n.matches("img, video, .sv") ? 3 : 14]);
  }
  return out;
}
/** Something moved: read it all again before trusting it. */
const stale = () => { lines = null; };
onMeasure(stale);
// Some words move on their own, like Peter's name when the gap between them is cut.
document.addEventListener("transitionend", (e) => { if (e.propertyName === "transform" && e.target.closest?.("#main")) stale(); });
// Things that move by themselves say where they are: a function that gives boxes on the screen.
const movers = [];
export const avoid = (fn) => { movers.push(fn); };
// While the line sweeps over an edit, the old page is still there ahead of it. Until it is
// through, a place has to be free on both.
let old = null;
export const remember = () => { old = { lines: (lines ??= read()), y: scrollY }; };
export const forget = () => { old = null; wake(); };
/** Is there anything to read, see or press in the box this high above (x, y)? 0 for nothing,
 *  and more the more it matters. What the timeline hides doesn't count, unless it will be
 *  there when the page has moved on by this much. */
function behind(x, y, high, half, on = 0) {
  const foot = Math.min(y, page.dockTop) + Math.max(0, on), head = y - high + Math.min(0, on);
  let most = 0;
  if (foot <= head) return 0;
  const look = (boxes, y0) => { for (const [l, t, r, b, n = 3] of boxes) if (n > most && l < x + half && r > x - half && t < y0 + foot && b > y0 + head) most = n; };
  look((lines ??= read()), scrollY);
  if (old) look(old.lines, old.y);
  for (const fn of movers) look(fn(), 0);
  if (live()) { const b = gate.getBoundingClientRect(); look([[b.left, b.top, b.right, b.bottom]], 0); }     // the phone at the end of the film moves with it
  return most;
}
/** How tall he stands, how much of him shows when he peeks, and half his width and a bit. */
const size = (s = 1) => { const tall = (wide.matches ? 41.5 : 33) * s; return [tall, wide.matches ? 14 : 11, tall * 0.62 + 3]; };
/** The place nearest x, from a to b along the line at y, where he covers nothing. */
export function clear(x, a, b, y) {
  const [tall, peek, half] = size();
  for (const high of [tall, peek]) for (let d = 0; d <= b - a; d += 6) for (const at of d ? [x - d, x + d] : [x]) if (at >= a && at <= b && !behind(at, y, high, half)) return at;
  return x;
}

/** How high to hop from a to b: the arc that passes the fewest words, and then the fewest
 *  pictures. Where words are in the way of all of them he dives: down behind the timeline and
 *  up again on the other side. NaN if he would still be in the way. */
function arc(a, b) {
  const [tall, , half] = size(b.s ?? 1), high = Math.min(140, 46 + Math.abs(a.x - b.x) * 0.12);
  let best = high, least = 1e9;
  for (const h of [high, high * 0.6, high * 1.5, high * 0.3, 6, -tall, -tall * 1.7, -tall * 2.4]) {
    let met = h < 0 ? 5 : 0;
    for (let i = 1; i < 18; i++) { const e = smooth(i / 18); met += behind(mix(a.x, b.x, e), mix(a.y, b.y, e) - Math.sin((Math.PI * i) / 18) * h, tall + 3, half); }
    if (met < least) { least = met; best = h; }
  }
  return least > 10 ? NaN : best;
}

if (el) {
  // Leave the page alone for a while and he nods off. Anything you do wakes him.
  const up = () => { clearTimeout(rest); rest = setTimeout(() => { nap = true; wake(); }, 45000); if (nap) { nap = false; wake(); } };
  for (const e of ["scroll", "pointermove", "pointerdown", "keydown"]) addEventListener(e, up, { passive: true });
  up();

  onFrame((now, dt) => {
    const moved = scrollY - lastY, cut = Math.abs(moved) > innerHeight * 0.9;
    lastY = scrollY;
    speed = cut || still.matches ? 0 : mix(speed, moved / dt, 1 - Math.exp(-dt / 0.06));
    if (!moved && Math.abs(speed) < 20) speed = 0;
    let to = null, next = null;
    for (const s of seats) { const at = s.at(); if (at && !under(at)) { to = at; next = s; break; } }
    if (!to) { el.hidden = true; seat = spot = null; off = false; return false; }
    el.hidden = false;
    const first = !seat;
    if (next === seat && (to.spot ?? null) === spot) off = false;
    else {
      if (seat && !cut && !still.matches) {
        const [tall, , half] = size(to.s), here = seen({ s: pos.s, y: cover ? pos.y : pos.y - moved }), there = seen(to);
        const way = off || !here || !there || (to.shy && behind(to.x, to.y, tall, half)) ? NaN : arc(pos, to);
        const old = here && duck < 2 && (next === seat ? { ...to, x: pos.x } : seat.at(true));
        if (k < 1 || !Number.isNaN(way)) { from = { ...pos }; k = 0; leap = way || 0; off = false; }
        else if (old) { to = old; off = brisk = true; }                           // down behind this one first
        else { duck = there ? 2 : 0; off = false; brisk = true; }                  // and up from behind the next
      } else off = false;
      if (!off) { seat = next; spot = to.spot ?? null; cover = Boolean(to.cover); }
    }
    const own = nap ? "sleepy" : to.mood ?? "happy";
    if (own !== base) { const was = el.dataset.mood === base; base = own; if (was) el.dataset.mood = base; }
    let { x, y, r = 0, s = 1 } = to;
    if (k < 1) {
      k = clamp(k + dt / HOP);
      const e = smooth(k);
      x = mix(from.x, x, e); y = mix(from.y, y, e) - Math.sin(Math.PI * k) * leap; r = mix(from.r, r, e); s = mix(from.s, s, e);
    }
    pos.x = x; pos.y = y; pos.r = r; pos.s = s;
    // Down at once, up again only when there has been nothing behind him for a moment.
    const [tall, peek, half] = size(s), more = el.dataset.mood === "sleepy" ? 8 : 0;
    const words = [tall + more, peek].map((high) => Boolean(to.shy) && k >= 1 && behind(x, y, high, half, speed * AHEAD) > 0);
    words.forEach((yes, i) => { if (yes) met[i] = now; });
    const want = off || (to.between && duck > 0) ? 2 : !to.shy ? 0 : now - met[1] < 260 ? 2 : now - met[0] < 260 ? 1 : 0;
    duck = still.matches || cut || first ? want : duck < want ? Math.min(want, duck + dt / (off ? 0.07 : 0.14)) : Math.max(want, duck - dt / (brisk ? 0.1 : 0.2));
    if (duck === want && !off) brisk = false;
    const low = smooth(clamp(duck)) * (tall - peek) + smooth(clamp(duck - 1)) * (peek + 4);
    // On something that scrolls he is part of the page, so the browser moves the two as one.
    const rides = k >= 1 && Boolean(to.page);
    if (rides !== along) { along = rides; el.style.position = rides ? "absolute" : ""; }
    el.style.transform = `translate(${x.toFixed(2)}px, ${(y + low + (along ? scrollY : 0)).toFixed(2)}px) rotate(${r.toFixed(4)}rad) scale(${s.toFixed(3)})`;
    el.style.clipPath = low && !to.cover ? `inset(-60% -60% calc(6.1% + ${(low / s).toFixed(1)}px))` : "";
    return k < 1 || off || speed !== 0 || duck !== want || (want > 0 && !words[want - 1]);
  }, 1);
}
