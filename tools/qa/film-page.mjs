// A PAGE WITHOUT A BROWSER, for the checks that need no picture (film-units.mjs, film-clock.mjs, film-faults.mjs): the
// story's own modules straight from their source, and the real Lenis on a pretended window, moved on a frame at a time.
//
// STORY=<folder>: the modules of another state of the project (an older commit, unpacked somewhere), to see that a check
// would have caught what was wrong there.
import { setMaxListeners } from "node:events";
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
import ts from "typescript";

const own = new URL("../../", import.meta.url);
export const root = process.env.STORY ? pathToFileURL(process.env.STORY.replace(/[\\/]*$/, "/")) : own;

// (The site's own modules leave the ending off their imports, and call the project's folder "@".)
registerHooks({
  resolve(name, from, next) {
    if (name === "lenis") return { url: new URL("node_modules/lenis/dist/lenis.mjs", own).href, shortCircuit: true };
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
/** One of the story's own modules. */
export const load = (path) => import(new URL(path, root).href);

/* ---- its time ---- */
export const time = { now: 5000 };
let timers = [];
let waits = [];
let id = 1;
Object.defineProperty(performance, "now", { value: () => time.now, configurable: true });
globalThis.setTimeout = (fn, ms = 0) => (timers.push({ id, at: time.now + ms, fn, every: 0 }), id++);
globalThis.setInterval = (fn, ms) => (timers.push({ id, at: time.now + ms, fn, every: ms }), id++);
globalThis.clearTimeout = globalThis.clearInterval = (which) => void (timers = timers.filter((t) => t.id !== which));
globalThis.requestAnimationFrame = (fn) => waits.push(fn);
globalThis.cancelAnimationFrame = () => {};

/* ---- its window, and what stands on the page ---- */
class Element extends EventTarget {
  style = { setProperty() {}, getPropertyValue: () => "" };
  box = { left: 0, top: 0, width: 0, height: 0 };
  value = "";
  textContent = "";
  /** The selectors it answers to. */
  is = [];
  closest(q) {
    return this.is.some((s) => q.includes(s)) ? this : null;
  }
  matches(q) {
    return !!this.closest(q);
  }
  getBoundingClientRect() {
    return this.box;
  }
  setAttribute() {}
  removeAttribute() {}
  toggleAttribute() {}
  setPointerCapture() {}
}
class HTMLElement extends Element {
  isContentEditable = false;
}
let moved = false;
let sized = false;
/** Where the browser is gliding to with the page, all by itself. */
let gone = null;
class Window extends EventTarget {
  innerWidth = 1440;
  innerHeight = 900;
  devicePixelRatio = 1;
  scrollX = 0;
  scrollY = 0;
  scrollTo(a, b) {
    // (Whoever else moves the page ends the browser's own glide.)
    gone = null;
    this.put(typeof a === "object" ? a.top : b);
  }
  put(where) {
    const y = Math.min(page.height() - this.innerHeight, Math.max(0, where));
    // (A screen scrolls by whole points of its own.)
    const to = Math.round(y * this.devicePixelRatio) / this.devicePixelRatio;
    if (to === this.scrollY) return;
    this.scrollY = to;
    moved = true;
  }
}
/**
 * How tall one screen of the film's track is, and all that comes after it (points): paragraphs, which take more lines in a
 * narrower window (so many points tall in one 1440 wide).
 */
export const page = { phone: false, vh: 900, text: [400, 260, 700, 180, 520, 90, 90, 1200, 340, 620, 150, 800, 260, 400, 990], tall: (i) => Math.round((page.text[i] * 1440) / window.innerWidth), height: () => page.vh * 29.6 + page.text.reduce((n, _, i) => n + page.tall(i), 0) };
export const window = new Window();
setMaxListeners(0, window);
export const thing = (...is) => Object.assign(new HTMLElement(), { is });
const track = Object.assign(thing(), {
  style: { getPropertyValue: () => `${page.vh}px`, setProperty: (_, v) => (page.vh = parseFloat(v)) },
  getBoundingClientRect: () => ({ top: -window.scrollY }),
});
/** The picture, and the line on the bar. */
export const stage = thing();
setMaxListeners(0, stage);
export const line = Object.assign(thing(".st-prog"), { box: { left: 220, top: 850, width: 1000, height: 24 } });
const parts = { ".st-track": track, ".st-prog": line, ".st-hud": thing(".st-hud"), ".st-seek": thing("input", ".st-seek"), ".st-head": thing(), ".st-head-l": thing() };
/** What comes after the film, one paragraph after the other. */
export const paragraphs = page.text.map((_, i) =>
  Object.assign(thing(), {
    getBoundingClientRect() {
      let top = page.vh * 29.6 - window.scrollY;
      for (let k = 0; k < i; k++) top += page.tall(k);
      return { top, bottom: top + page.tall(i), height: page.tall(i) };
    },
  })
);
const names = new Set();
const rootEl = Object.assign(thing(), { classList: { add: (c) => names.add(c), remove: (c) => names.delete(c), [Symbol.iterator]: () => names[Symbol.iterator]() } });
Object.defineProperty(rootEl, "scrollHeight", { get: () => page.height() });
Object.defineProperty(rootEl, "scrollWidth", { get: () => window.innerWidth });
Object.assign(globalThis, {
  window,
  Window,
  Element,
  HTMLElement,
  HTMLAnchorElement: class extends HTMLElement {},
  ResizeObserver: class {
    observe() {}
    disconnect() {}
  },
  document: Object.assign(new EventTarget(), {
    hidden: false,
    documentElement: rootEl,
    activeElement: null,
    querySelector: (q) => parts[q] ?? null,
    elementFromPoint: (_, y) => paragraphs.find((e) => e.getBoundingClientRect().top <= y && e.getBoundingClientRect().bottom > y) ?? null,
  }),
  getComputedStyle: () => ({}),
  matchMedia: (q) => ({ matches: page.phone && /hover: none|pointer: coarse/.test(q) }),
  location: { search: "" },
});

/* ---- the film's clock on it ---- */
export const timeline = await load("components/story/timeline.ts");
export const { film } = await load("components/story/store.ts");
const { Clock, SLOWEST } = await load("components/story/film/clock.ts");
const { Reel } = await load("components/story/film/reel.ts");
const { SPANS, CUTS, FILM_LEN } = timeline;
/** A film of this story's length, so many pictures a second. */
export const reelOf = (fps, lead = 4) =>
  new Reel({
    v: 1, id: "", fps, frames: (160 + lead) * fps + 1, lead: lead * fps, size: [1920, 1080], coded: [1920, 1152], map: [...SPANS.map((s, i) => [s.P0, CUTS[i]]), [FILM_LEN, CUTS[SPANS.length]]],
    focus: [[0, 0.5, 0.5]], lamp: [[0, 1]], dust: [[0, 1]], parallax: [[0, 1]], creep: [[0, 1]], paper: [29.15, FILM_LEN], streams: [],
  });
let last = null;
/** A reader on the page, the film standing at `P`. (`alone`: from the open hands on it may go on by itself. `held`: the way in is playing. `phone`: nothing there but fingers.) */
export function start({ w = 1440, h = 900, P = 0, settles = true, alone = false, reduced = false, held = false, fps = 60, phone = false } = {}) {
  last?.stop();
  page.phone = phone;
  Object.assign(window, { innerWidth: w, innerHeight: h, scrollY: 0 });
  Object.assign(film, { P: 0, Ps: 0, vw: 1440, vh: 900, started: true, ready: true, playing: false, scrub: false, wait: 0, reduced });
  page.vh = h;
  const c = (last = new Clock(settles, alone));
  c.show(reelOf(fps));
  c.start(stage, held);
  if (held) return c;
  if (P) c.jump(P);
  run(c, 1);
  return c;
}
/** So much time goes by, as in a browser: what is due, the window's new size, the page's new place, then everybody's own frame. */
export function pass(ms) {
  time.now += ms;
  for (const t of timers.filter((t) => t.at <= time.now)) {
    if (t.every) t.at += t.every;
    else timers = timers.filter((x) => x !== t);
    t.fn();
  }
  if (gone) {
    const { from, to, at, ms } = gone;
    const k = Math.min(1, (time.now - at) / ms);
    window.put(from + (to - from) * ease(k));
    if (k === 1) gone = null;
  }
  if (sized) {
    sized = false;
    window.dispatchEvent(new Event("resize"));
  }
  if (moved) {
    moved = false;
    window.dispatchEvent(new Event("scroll"));
  }
  const due = waits;
  waits = [];
  for (const fn of due) fn(time.now);
}
/** One frame of the film's clock. */
export function frame(c, ms = 1000 / 60) {
  pass(ms);
  c.beat.tick(ms / 1000);
  c.update(Math.min(SLOWEST ?? 0.05, ms / 1000), time.now);
}
/** ...and so many seconds of them, on a screen of so many hertz. */
export function run(c, seconds, each, rate = 60) {
  for (const end = time.now + seconds * 1000 - 1; time.now < end; ) {
    frame(c, 1000 / rate);
    each?.(c);
  }
}
/** Where the page is (screens of the film's track). */
export const place = () => window.scrollY / film.vh;

/* ---- what a reader does ---- */
export function send(type, props = {}, on = window, target = null) {
  const e = Object.assign(new Event(type, { bubbles: true, cancelable: true }), props);
  if (target) Object.defineProperty(e, "target", { value: target });
  on.dispatchEvent(e);
  return e;
}
export const wheel = (deltaY) => send("wheel", { deltaX: 0, deltaY, deltaMode: 0, ctrlKey: false });
export const key = (k, props = {}) => send("keydown", { key: k, repeat: false, ctrlKey: false, altKey: false, metaKey: false, shiftKey: false, ...props }, window, thing());
export const pointer = (type, props = {}, on = window) => send(type, { button: type === "pointermove" ? -1 : 0, buttons: /up|cancel/.test(type) ? 0 : 1, pointerId: 1, pointerType: "mouse", clientX: 700, clientY: 400, ...props }, on);
export function touch(type, y = 0, on = null) {
  const t = /end|cancel/.test(type) ? [] : [{ clientX: 200, clientY: y }];
  return send(type, { touches: t, targetTouches: t, ctrlKey: false }, window, on);
}
/** A finger's tap on a control of the page (`does`: what that does with the click). */
export function tap(c, on, does = () => {}) {
  touch("touchstart", 860, on);
  for (let i = 0; i < 5; i++) frame(c);
  touch("touchend", 860, on);
  does(send("click", { button: 0 }, window, on));
}
/** The browser moves the page by itself (a finger, a link, the focus): it is there, and says so with the next frame. */
export const native = (y) => window.scrollTo(0, y);
/**
 * ...or it glides there, as a smooth scroll does: it sets off gently and lands gently, however far it is. (Chrome's takes as
 * many sixtieths of a second as the root of the points it covers, and 0.72 s at most.)
 */
export function glide(to, most = 0.72) {
  const from = window.scrollY;
  const end = Math.min(page.height() - window.innerHeight, Math.max(0, to));
  gone = { from, to: end, at: time.now, ms: Math.max(1, Math.min(most, Math.sqrt(Math.abs(end - from)) / 60) * 1000) };
}
/** (CSS's ease-in-out.) */
function ease(x) {
  let [a, b] = [0, 1];
  for (let i = 0; i < 24; i++) {
    const t = (a + b) / 2;
    if (3 * (1 - t) ** 2 * t * 0.42 + 3 * (1 - t) * t * t * 0.58 + t ** 3 < x) a = t;
    else b = t;
  }
  return 3 * (1 - a) * a * a + a ** 3;
}
/** The window gets another size. (The page stays where it is, as far as there still is any.) */
export function size(w, h) {
  Object.assign(window, { innerWidth: w, innerHeight: h });
  window.scrollTo(0, window.scrollY);
  sized = true;
}
/** A finger drawn up the screen (down, if less than nothing), and lifted; the browser scrolls, and lets the page run out. (`trembles`: points the other way as it is lifted. `from`: what it came down on.) */
export function swipe(c, points, { frames = 12, keeps = 0.95, trembles = 0, from = null } = {}) {
  let v = points / frames;
  const on = { pointerType: "touch", pointerId: 5 };
  touch("touchstart", 500, from);
  pointer("pointerdown", { ...on, clientY: 500 }, stage);
  for (let i = 1; i <= frames; i++) {
    touch("touchmove", 500 - v * i);
    if (i < 3) pointer("pointermove", { ...on, clientY: 500 - v * i });
    // (Scrolling is the browser's: it takes the pointer away as it begins.)
    if (i === 3) pointer("pointercancel", on);
    native(window.scrollY + v);
    frame(c);
  }
  if (trembles) {
    native(window.scrollY - trembles * Math.sign(points));
    frame(c);
    v = 0;
  }
  touch("touchend");
  for (; Math.abs(v) > 0.5; v *= keeps) {
    native(window.scrollY + v);
    frame(c);
  }
}
