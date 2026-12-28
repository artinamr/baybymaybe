// The mascot. There is one of him, and he is always sitting on something real: a stone in
// the pile, the line while it cuts, the phone when it is done, or the playhead down here.
// When his seat changes he hops to the next one. On the playhead he keeps out of the way of
// what you are reading or watching: with words or footage behind him he ducks until only the
// top of his head shows, and if there is something behind that too he goes right down. He
// comes back up in the gaps. On an answer he looks for a clear spot first.
import { $, clamp, mix, onFrame, smooth, still, wake, wide } from "./loop.js";
import { onMeasure } from "./page.js";

const el = $("[data-rider]");
const seats = [];
const HOP = 0.42;
let seat = null, k = 1, leap = 0, from = null, lastY = scrollY, base = "happy", timer = 0;
let duck = 0, met = [-1e9, -1e9], nap = false, rest = 0, spot = null;
const pos = { x: 0, y: 0, r: 0, s: 1 };

/** A place to sit: at() gives {x, y, r, s, mood, shy} on screen, or null when it isn't there.
 *  x, y is the point under him. The seat with the highest order wins. A seat with more than
 *  one place on it says which with spot, and he hops when that changes. */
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

// Every line of text, every picture and everything you can press on the page and where it
// is, read again whenever the page is measured.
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
    for (const b of r.getClientRects()) if (b.width > 1) out.push([b.left, b.top + y, b.right, b.bottom + y]);
  }
  for (const n of document.querySelectorAll("#main :is(img, video, .sv, input, .btn, summary svg, .tryit i, :not(.tryit li) > button)")) {
    const b = n.getBoundingClientRect();
    if (b.width > 1 && !(live() && n.closest(".pin"))) out.push([b.left, b.top + y, b.right, b.bottom + y]);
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
/** Is there anything to read, see or press in the box this high above (x, y)? */
function behind(x, y, high, half) {
  const hit = (l, t, r, b, y0) => l < x + half && r > x - half && t < y0 + y && b > y0 + y - high;
  if ((lines ??= read()).some(([l, t, r, b]) => hit(l, t, r, b, scrollY))) return true;
  if (old?.lines.some(([l, t, r, b]) => hit(l, t, r, b, old.y))) return true;
  if (movers.some((fn) => fn().some(([l, t, r, b]) => hit(l, t, r, b, 0)))) return true;
  if (!live()) return false;                       // the phone at the end of the film moves with it
  const b = gate.getBoundingClientRect();
  return hit(b.left, b.top, b.right, b.bottom, 0);
}
/** How tall he stands, how much of him shows when he peeks, and half his width and a bit. */
const size = (s = 1) => { const tall = (wide.matches ? 41.5 : 33) * s; return [tall, wide.matches ? 14 : 11, tall * 0.62 + 3]; };
/** The place nearest x, from a to b along the line at y, where he covers nothing. */
export function clear(x, a, b, y) {
  const [tall, peek, half] = size();
  for (const high of [tall, peek]) for (let d = 0; d <= b - a; d += 6) for (const at of d ? [x - d, x + d] : [x]) if (at >= a && at <= b && !behind(at, y, high, half)) return at;
  return x;
}

/** How high to hop from a to b: the arc that passes the fewest words and pictures. */
function arc(a, b) {
  const [tall, , half] = size(b.s ?? 1), high = Math.min(140, 46 + Math.abs(a.x - b.x) * 0.12);
  let best = high, least = 99;
  for (const h of [high, high * 0.6, high * 1.5, high * 0.3, 6]) {
    let met = 0;
    for (let i = 1; i < 12; i++) { const e = smooth(i / 12); if (behind(mix(a.x, b.x, e), mix(a.y, b.y, e) - Math.sin((Math.PI * i) / 12) * h, tall, half)) met++; }
    if (met < least) { least = met; best = h; }
  }
  return best;
}

if (el) {
  // Leave the page alone for a while and he nods off. Anything you do wakes him.
  const up = () => { clearTimeout(rest); rest = setTimeout(() => { nap = true; wake(); }, 45000); if (nap) { nap = false; wake(); } };
  for (const e of ["scroll", "pointermove", "pointerdown", "keydown"]) addEventListener(e, up, { passive: true });
  up();

  onFrame((now, dt) => {
    let to = null, next = null;
    for (const s of seats) if ((to = s.at())) { next = s; break; }
    const cut = Math.abs(scrollY - lastY) > innerHeight * 0.9;
    lastY = scrollY;
    if (!to) { el.hidden = true; seat = spot = null; return false; }
    el.hidden = false;
    if (next !== seat || (to.spot ?? null) !== spot) {
      if (seat && !cut && !still.matches) {
        const [tall, , half] = size(to.s);
        if (to.shy && behind(to.x, to.y, tall, half)) { k = 1; duck = 2; }        // words behind him there: he comes up from below
        else { from = { ...pos }; k = 0; leap = arc(from, to); }
      }
      seat = next; spot = to.spot ?? null;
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
    const words = [tall + more, peek].map((high) => Boolean(to.shy) && k >= 1 && behind(x, y, high, half));
    words.forEach((yes, i) => { if (yes) met[i] = now; });
    const want = now - met[1] < 260 ? 2 : now - met[0] < 260 ? 1 : 0;
    duck = still.matches || cut ? want : duck < want ? Math.min(want, duck + dt / 0.14) : Math.max(want, duck - dt / 0.2);
    y += smooth(clamp(duck)) * (tall - peek) + smooth(clamp(duck - 1)) * (peek + 4);
    el.style.transform = `translate(${x.toFixed(2)}px, ${y.toFixed(2)}px) rotate(${r.toFixed(4)}rad) scale(${s.toFixed(3)})`;
    return k < 1 || duck !== want || (want > 0 && !words[want - 1]);
  }, 1);
}
