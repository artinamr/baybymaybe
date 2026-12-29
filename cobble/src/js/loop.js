// One frame loop for everything that moves. It only runs while something needs it: a part
// returns true to be called again, and anything can wake it. Whatever follows the others
// (the mascot, who sits on them) runs last.
const parts = [];
let raf = 0, last = 0;
export const onFrame = (fn, last = 0) => { fn.last = last; parts.push(fn); parts.sort((a, b) => a.last - b.last); };
export const wake = () => { raf ||= requestAnimationFrame(run); };
/** How far down the page you are. It is asked once, as a frame starts: asked again after
 *  something has moved, the browser would have to lay the page out to answer. */
export const view = { y: scrollY };
export const scrollNow = (y) => { scrollTo({ top: y, behavior: "instant" }); view.y = y; };
function run(now) {
  raf = 0;
  view.y = scrollY;
  const dt = Math.min(0.05, Math.max(0.001, (now - last) / 1000));
  last = now;
  let more = false;
  for (const fn of parts) more = fn(now, dt) || more;
  if (more) wake();
}
addEventListener("scroll", wake, { passive: true });

/** Less motion: because your device is set that way, or because you asked this page for it. */
const calm = matchMedia("(prefers-reduced-motion: reduce)"), heard = [];
export const still = {
  get matches() { return calm.matches || document.documentElement.hasAttribute("data-still"); },
  ask(on) { const was = still.matches; document.documentElement.toggleAttribute("data-still", on); if (still.matches !== was) heard.forEach((fn) => fn()); },
  onChange(fn) { heard.push(fn); },
};
calm.addEventListener("change", () => heard.forEach((fn) => fn()));
export const wide = matchMedia("(min-width: 900px)");
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const mix = (a, b, t) => a + (b - a) * t;
export const span = (v, a, b) => clamp((v - a) / (b - a));
export const smooth = (t) => t * t * (3 - 2 * t);
/** The brand's snap, cubic-bezier(.2,.8,.2,1), near enough for things drawn by hand. */
export const snap = (t) => 1 - (1 - t) ** 3.4;
export const $ = (s, el = document) => el.querySelector(s);
export const $$ = (s, el = document) => [...el.querySelectorAll(s)];
