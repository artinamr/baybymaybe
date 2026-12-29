// The dock: this page as a timeline, a playhead that is your scroll, and Play.
import { $, clamp, onFrame, view, wake } from "./loop.js";
import { clipAt, clock, cutTo, onMeasure, page, scrollAt, timeAt } from "./page.js";
import { mood } from "./rider.js";

const dock = $("[data-dock]"), track = $("[data-track]"), strip = $("[data-clips]"), head = $("[data-head]");
const now = $("[data-now]"), total = $("[data-total]"), button = $("[data-play]"), rider = $("[data-rider]");
let blocks = new Map(), width = 1, left = 0, shown = -1, said = "", current = null, leant = 0;

// ---- the clips ------------------------------------------------------------------------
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
      if (!it.pause) { b.href = `#${it.id}`; b.draggable = false; }
      strip.append(b);
      blocks.set(key, b);
    }
    b.style.left = `${(it.t0 / page.total) * 100}%`;
    b.style.width = `${((it.t1 - it.t0) / page.total) * 100}%`;
    b.dataset.on = "";
    if (!it.pause) b.setAttribute("aria-label", `${it.name}, ${Math.round(it.seconds / page.speed)} seconds`);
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
const tip = $("[data-tip]");
function point(x, t = clamp((x - left) / width) * page.total) {
  const c = clipAt(t);
  if (!c) return;
  tip.firstChild.textContent = c.name;
  tip.lastChild.textContent = clock(t / page.speed);
  tip.hidden = false;
  const half = tip.offsetWidth / 2;
  tip.style.left = `${(clamp(x, half + 12, page.vw - half - 12) - left).toFixed(1)}px`;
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

export function dockTick(_, dt) {
  if (playing) {
    if (Math.abs(view.y - put) > 4) stop();
    else {
      at += dt * page.speed;
      cutTo(put = scrollAt(at));
      if (at >= page.total) stop();
    }
  }
  const t = playing ? at : timeAt(view.y);
  const f = clamp(t / (page.total || 1));
  if (Math.abs(f - shown) > 0.00005) {
    shown = f;
    const x = f * width, lean = left < 8 ? clamp(x, 22, width - 22) - x : 0;       // on a phone the track runs edge to edge
    head.style.transform = `translate3d(${x.toFixed(2)}px, 0, 0)`;
    if (lean !== leant) rider.style.translate = `${(leant = lean).toFixed(1)}px 0`;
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
  onFrame(dockTick);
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
    point(e.clientX);
    mood("focused");
  });
  track.addEventListener("pointermove", (e) => { if (drag) { moved = true; to(e); } point(e.clientX); });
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

  // On an iPhone the keyboard slides over the page instead of making room.
  const vv = window.visualViewport;
  const lift = () => { const up = vv.scale > 1.01 ? 0 : innerHeight - vv.height - vv.offsetTop; dock.style.marginBottom = up > 80 ? `${up}px` : ""; };
  vv?.addEventListener("resize", lift);
  vv?.addEventListener("scroll", lift);
}
