// The dock: this page as a timeline, a playhead that is your scroll, and Play.
import { $, $$, clamp, onFrame, wake, wide } from "./loop.js";
import { clipAt, clock, cutTo, onMeasure, page, scrollAt, timeAt } from "./page.js";
import { clear, mood, sit } from "./rider.js";

const root = document.documentElement;
const dock = $("[data-dock]"), track = $("[data-track]"), strip = $("[data-clips]"), head = $("[data-head]");
const now = $("[data-now]"), total = $("[data-total]"), button = $("[data-play]");
let blocks = new Map(), width = 1, left = 0, shown = -1, said = "", current = null;

// ---- the clips ------------------------------------------------------------------------
/** A clip carries its name if there is room, a word of it if not, or nothing: half a word is
 *  worse than a plain clip. The whole name is on it for a screen reader, and under the pointer. */
const pen = document.createElement("canvas").getContext("2d");
function label(b, it) {
  const css = getComputedStyle(b), room = ((it.t1 - it.t0) / page.total) * width - 2;
  pen.font = `${css.fontWeight} ${css.fontSize} ${css.fontFamily}`;
  const wide = (s) => pen.measureText(s).width;
  const s = [it.name, it.brief].find((n) => n && wide(n) + 10 <= room) ?? "";
  b.firstChild.textContent = s;
  b.firstChild.style.paddingLeft = `${Math.min(11, (room - wide(s)) / 2 + 1).toFixed(1)}px`;
  const also = s && !it.name.toLowerCase().includes(s.toLowerCase()) ? `${s}: ` : "";
  b.setAttribute("aria-label", `${also}${it.name}, ${Math.round(it.seconds / page.speed)} seconds`);
}
function draw() {
  const box = track.getBoundingClientRect();
  width = box.width; left = box.left;
  const seen = new Set();
  let i = 0;
  for (const it of page.items) {
    const key = it.pause ? `gap-${i++}` : it.id;
    seen.add(key);
    let b = blocks.get(key);
    if (!b) {
      b = document.createElement(it.pause ? "i" : "a");
      if (!it.pause) {
        b.href = `#${it.id}`;
        b.draggable = false;
        b.append(document.createElement("span"));
      }
      strip.append(b);
      blocks.set(key, b);
    }
    b.style.left = `${(it.t0 / page.total) * 100}%`;
    b.style.width = `${((it.t1 - it.t0) / page.total) * 100}%`;
    b.dataset.on = "";
    if (!it.pause) label(b, it);
  }
  for (const [key, b] of blocks) if (!seen.has(key)) { delete b.dataset.on; b.style.width = "0%"; b.tabIndex = -1; } else b.removeAttribute("tabindex");
  // Tab order follows the page, not the order the blocks were made in.
  const order = page.clips.map((c) => blocks.get(c.id));
  if (order.some((b, n) => n && !(order[n - 1].compareDocumentPosition(b) & 4))) strip.append(...order);
  total.textContent = clock(page.total / page.speed);
  shown = -1;
  wake();
}

// ---- the name and the time under the pointer --------------------------------------------
const tip = $("[data-tip]"), rider = $("[data-rider]");
function point(x, t = clamp((x - left) / width) * page.total, held = false) {
  const c = clipAt(t);
  if (!c) return;
  tip.firstChild.textContent = c.name;
  tip.lastChild.textContent = clock(t / page.speed);
  tip.hidden = false;
  const half = tip.offsetWidth / 2, at = clamp(x, half + 12, page.vw - half - 12), r = rider.getBoundingClientRect();
  tip.style.left = `${(at - left).toFixed(1)}px`;
  // Not on top of him.
  tip.toggleAttribute("data-up", held || (!rider.hidden && r.bottom > page.dockTop - 12 && r.right > at - half - 4 && r.left < at + half + 4));
}
const unpoint = () => { tip.hidden = true; };

// ---- play -------------------------------------------------------------------------------
let playing = false, at = 0, put = 0;
export const isPlaying = () => playing;
export function play(on = !playing) {
  if (on === playing) return;
  playing = on;
  button.setAttribute("aria-pressed", String(on));
  button.setAttribute("aria-label", on ? "Pause" : "Play this page");
  if (!on) return;
  at = timeAt(scrollY);
  if (at > page.total - 0.4) { at = 0; cutTo(0); }
  put = scrollY;
  wake();
}
const stop = () => play(false);
addEventListener("wheel", stop, { passive: true });
addEventListener("touchmove", stop, { passive: true });
addEventListener("keydown", (e) => { if (/^(Arrow|Page|Home|End)/.test(e.key) || (e.key === " " && e.target === document.body)) stop(); });

const seat = () => ({ x: clamp(left + shown * width, wide.matches ? left : 25, page.vw - 25), y: page.dockTop + (wide.matches ? 1 : -1), shy: true, cover: true });
/** With an answer open he sits on the answer, in the nearest spot where he covers nothing. He
 *  looks for one when the answer comes and when the page has changed, not while you scroll. */
const panel = $("[data-panel]");
let place = null, last = null;
/** Look for a place again, as near as possible to the one he has. */
export const reseat = () => { last = place ?? last; place = null; };
const onPanel = () => {
  if (dock.hidden || panel.hidden) { place = last = null; return null; }
  const r = panel.getBoundingClientRect(), a = r.left + 44, b = r.right - 44;
  const y = dock.getBoundingClientRect().top - (wide.matches ? 18 : 14) - panel.offsetHeight + 1;       // once it has risen
  place ??= Math.round(clear(clamp(last ?? seat().x, a, b), a, b, y));
  return { ...seat(), x: place, y: r.top + 1, spot: place };
};

export function dockTick(_, dt) {
  page.y = scrollY;
  if (playing) {
    if (Math.abs(scrollY - put) > 4) stop();
    else {
      at += dt * page.speed;
      cutTo(scrollAt(at));
      put = page.y = scrollY;
      if (at >= page.total) stop();
    }
  }
  const t = playing ? at : timeAt(page.y);
  const f = clamp(t / (page.total || 1));
  if (Math.abs(f - shown) > 0.00005) {
    shown = f;
    head.style.transform = `translateX(${(f * width).toFixed(2)}px)`;
    const s = clock(t / page.speed);
    if (s !== said) now.textContent = said = s;
    const c = clipAt(t);
    if (c && c.id !== current) {
      if (current) blocks.get(current)?.removeAttribute("aria-current");
      blocks.get(c.id)?.setAttribute("aria-current", "true");
      current = c.id;
    }
  }
  return playing;
}

export function startDock() {
  dock.hidden = false;
  onMeasure(draw);
  onMeasure(reseat);
  onFrame(dockTick);
  sit("dock", 0, () => (dock.hidden ? null : seat()));
  sit("panel", 0.5, onPanel);
  button.addEventListener("click", () => play());

  // Drag along the timeline to go anywhere on the page.
  let drag = false, moved = false;
  const to = (e) => cutTo(scrollAt(clamp((e.clientX - left) / width) * page.total));
  track.addEventListener("pointerdown", (e) => {
    if (e.button) return;
    stop();
    drag = true; moved = false;
    track.setPointerCapture(e.pointerId);
    to(e);
    point(e.clientX, undefined, true);
    mood("focused");
  });
  track.addEventListener("pointermove", (e) => { if (drag) { moved = true; to(e); } point(e.clientX, undefined, drag); });
  const end = (e) => { if (drag) { drag = false; mood("happy"); } if (e.pointerType !== "mouse") unpoint(); };
  track.addEventListener("pointerup", end);
  track.addEventListener("pointercancel", end);
  track.addEventListener("pointerleave", () => { if (!drag) unpoint(); });
  strip.addEventListener("focusin", (e) => {
    const c = page.clips.find((it) => blocks.get(it.id) === e.target), r = e.target.getBoundingClientRect();
    if (c && e.target.matches(":focus-visible")) point(r.left + r.width / 2, c.t0 + 0.001);
  });
  strip.addEventListener("focusout", unpoint);
  // A click with a pointer has already moved the playhead there; Enter on a clip goes to its start.
  strip.addEventListener("click", (e) => { if (e.detail > 0 || moved) { e.preventDefault(); e.stopPropagation(); } });

  // Only one solid orange button at a time: this one waits until the page's own is out of view.
  const mains = $$("[data-get]", $("#main"));
  const inView = new Set();
  const watch = new IntersectionObserver((list) => {
    for (const e of list) { if (e.isIntersecting) inView.add(e.target); else inView.delete(e.target); }
    root.toggleAttribute("data-dock-get", inView.size === 0);
  }, { rootMargin: "0px 0px -76px 0px" });
  mains.forEach((m) => watch.observe(m));

  // On an iPhone the keyboard slides over the page instead of making room.
  const vv = window.visualViewport;
  const lift = () => { const up = vv.scale > 1.01 ? 0 : innerHeight - vv.height - vv.offsetTop; dock.style.translate = up > 80 ? `0 ${-up}px` : ""; };
  vv?.addEventListener("resize", lift);
  vv?.addEventListener("scroll", lift);
}
