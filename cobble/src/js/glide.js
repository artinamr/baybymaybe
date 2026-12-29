// Scrolling. A mouse wheel moves the page in steps; this runs the steps together. A trackpad
// and a finger already do that by themselves and are left alone. When you stop between two
// pictures on a wide screen, the page moves on to the next one in the direction you were
// going, so it always comes to rest on something finished. A nudge is put back. Any touch of
// the wheel, the keys or the screen takes over at once.
import { clamp, mix, onFrame, scrollNow, smooth, still, view, wake, wide } from "./loop.js";
import { page } from "./page.js";

let to = null, put = 0, mouse = false, last = 0, way = 1, y0 = scrollY, idle = 0, moved = 0, speed = 0;
let soft = null;                       // settling by itself: where from, and for how long now
const stops = [];
/** Places where the picture is finished: fn gives them as [from, until] in scroll positions. */
export const rests = (fn) => { stops.push(fn); };
const stop = () => { to = soft = null; speed = 0; };

function wheel(e) {
  if (e.ctrlKey || e.metaKey || e.shiftKey || !e.deltaY || still.matches) { stop(); return; }
  // Who is this? A wheel's first step is a whole notch; a trackpad starts with a pixel or two.
  const now = e.timeStamp;
  if (now - last > 220) { const d = Math.abs(e.wheelDeltaY ?? 0); mouse = e.deltaMode === 1 || (d >= 120 && d % 120 === 0); }
  last = now;
  way = Math.sign(e.deltaY);
  if (!mouse) { stop(); idle = now; return; }
  for (let el = e.target; el && el !== document.body; el = el.parentElement) if (el.scrollHeight > el.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(el).overflowY)) return;
  e.preventDefault();
  const step = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY;
  if (to === null) { put = scrollY; speed = 0; }
  if (to === null || soft) to = scrollY;               // from a glide it takes over at the same speed
  soft = null;
  to = clamp(to + step, 0, page.max);
  idle = now;
  wake();
}

/** Every finished picture, down the page. A part that fits between the bar and the dock is
 *  one; a taller one is fine wherever it fills the screen. */
function pictures() {
  const list = stops.flatMap((fn) => fn());
  for (const c of page.clips) if (!/^(top|how|short)$/.test(c.id)) list.push([c.y0 - page.bar, Math.max(c.y0 - page.bar, c.bottom - page.dockTop)]);
  if (list.length) list.push([page.max, page.max]);
  return list.sort((a, b) => a[0] - b[0]);
}
function settle(now) {
  // Half a second after your last move, and only once the page has as good as stopped.
  if (!wide.matches || still.matches || !idle || now - idle < 520 || (to === null ? now - moved < 100 : Math.abs(to - put) > 8)) return false;
  idle = 0;
  const y = to ?? view.y, list = pictures(), i = list.findLastIndex(([from]) => from <= y + 3), a = list[i], b = list[i + 1];
  if (!a || !b || y <= a[1] + 3) return false;
  const far = page.vh * 0.07, next = way > 0 ? (y - a[1] > far ? b[0] : a[1]) : b[0] - y > far ? a[1] : b[0];
  if (Math.abs(next - y) < 3) return false;
  if (to === null) { put = y; speed = 0; }
  to = next;
  soft = { from: y, t: 0 };
  return true;
}
function frame(now, dt) {
  const { y } = view;
  if (to === null) {
    if (y !== y0) { way = Math.sign(y - y0) || way; y0 = y; moved = now; }
    if (!settle(now)) return idle > 0;
  }
  else if (Math.abs(y - put) > 3) { stop(); y0 = y; moved = now; return idle > 0; }                  // something else moved the page
  else if (!soft) settle(now);
  // A spring that never overshoots. Under your hand it is quick; by itself it follows a mark
  // that sets off gently, so the page doesn't jump out of a standstill.
  let aim = to, w = 13;
  if (soft) { soft.t += dt; aim = mix(soft.from, to, smooth(clamp(soft.t / 0.5))); w = 7; }
  const gap = put - aim, e = Math.exp(-w * dt), t = (speed + w * gap) * dt;
  let next = aim + (gap + t) * e;
  speed = (speed - w * t) * e;
  if (aim === to && Math.abs(next - to) < 0.4 && Math.abs(speed) < 12) { next = to; to = soft = null; speed = 0; moved = now; }
  scrollNow(next);
  put = y0 = next;
  return true;
}
export function startGlide() {
  addEventListener("wheel", wheel, { passive: false });
  const mine = () => { stop(); idle = 0; };
  addEventListener("touchstart", mine, { passive: true });
  addEventListener("pointerdown", mine, { passive: true });
  addEventListener("keydown", (e) => { if (/^(Arrow|Page|Home|End| |Tab)/.test(e.key)) mine(); });
  onFrame(frame, -1);
}
