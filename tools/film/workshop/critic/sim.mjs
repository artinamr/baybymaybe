// A page without a browser: the film's clock (as it is in the worktree) on the real Lenis, with a pretended window.
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
const REPO = "C:/Nerodyn/wt/story/";
const root = pathToFileURL(REPO);
const ts = (await import(new URL("node_modules/typescript/lib/typescript.js", root).href)).default;

registerHooks({
  resolve(name, from, next) {
    if (name === "lenis") return { url: new URL("node_modules/lenis/dist/lenis.mjs", root).href, shortCircuit: true };
    const to = name.startsWith("@/") ? new URL(name.slice(2), root) : /^\.\.?\//.test(name) && from.parentURL ? new URL(name, from.parentURL) : null;
    if (to && existsSync(fileURLToPath(to.href + ".ts"))) return { url: to.href + ".ts", shortCircuit: true };
    return next(name, from);
  },
  load(url, about, next) {
    if (!url.startsWith("file:") || !url.endsWith(".ts")) return next(url, about);
    let src = readFileSync(fileURLToPath(url), "utf8").replace(/\r\n/g, "\n");
    if (process.env.MEND && url.endsWith("film/clock.ts")) src = mend(src);
    const { outputText } = ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } });
    return { format: "module", source: outputText, shortCircuit: true };
  },
});

import { setMaxListeners } from "node:events";
export let T = 1000;
performance.now = () => T;
let timers = [];
let tid = 1;
globalThis.setTimeout = (fn, ms = 0) => (timers.push({ id: tid, at: T + ms, fn }), tid++);
globalThis.clearTimeout = (id) => (timers = timers.filter((t) => t.id !== id));
let rafs = [];
globalThis.requestAnimationFrame = (fn) => (rafs.push(fn), rafs.length);
globalThis.cancelAnimationFrame = () => {};

class Window extends EventTarget {
  innerWidth = 1440; innerHeight = 900; scrollX = 0; scrollY = 0; devicePixelRatio = 1; pending = false;
  scrollTo(a, b) {
    const y = typeof a === "object" ? a.top : b;
    const to = Math.max(0, Math.min(page.height() - this.innerHeight, y));
    if (to !== this.scrollY) { this.scrollY = to; this.pending = true; }
  }
}
class HTMLElement extends EventTarget { closest() { return null; } isContentEditable = false; }
Object.assign(globalThis, { Window, HTMLElement, HTMLAnchorElement: class extends HTMLElement {}, ResizeObserver: class { observe() {} disconnect() {} } });
export const window = new Window();
setMaxListeners(0, window);
/** After the film: the offer, the transcript, the footer (in window heights). */
export const page = { len: 29.6, vh: "900px", after: 9, height() { return this.len * parseFloat(this.vh) + this.after * window.innerHeight; } };
const track = {
  style: { getPropertyValue: () => page.vh, setProperty: (_, v) => (page.vh = v) },
  getBoundingClientRect: () => ({ top: -window.scrollY }),
};
const classes = new Set();
const rootEl = Object.assign(new HTMLElement(), { classList: { add: (c) => classes.add(c), remove: (c) => classes.delete(c), [Symbol.iterator]: () => classes[Symbol.iterator]() } });
Object.defineProperty(rootEl, "scrollHeight", { get: () => page.height() });
Object.defineProperty(rootEl, "scrollWidth", { get: () => window.innerWidth });
globalThis.window = window;
globalThis.document = { documentElement: rootEl, querySelector: (q) => (q === ".st-track" ? track : null), activeElement: null };
globalThis.getComputedStyle = () => ({});
globalThis.location = { search: "" };

const film_ = (m) => import(new URL(`components/story/${m}.ts`, root).href);
export const { Clock } = await film_("film/clock");
export const { Reel } = await film_("film/reel");
export const { film } = await film_("store");
export const tl = await film_("timeline");
const doc = JSON.parse(readFileSync(REPO + "public/story/film.json", "utf8"));
export const reel = new Reel(doc);

export const stage = Object.assign(new HTMLElement(), { setPointerCapture() {} });
export function make({ settles = true, alone = true, reduced = false, w = 1440, h = 900 } = {}) {
  window.innerWidth = w; window.innerHeight = h; window.scrollY = 0; page.vh = "100lvh"; page.vh = h + "px";
  Object.assign(film, { P: 0, Ps: 0, vw: 1440, vh: 900, started: true, ready: true, playing: false, scrub: false, wait: 0, reduced });
  const c = new Clock(settles, alone);
  c.show(reel);
  c.start(stage);
  return c;
}
/** One frame of `ms`: timers, the scroll event, then the film's own frame. */
export function frame(c, ms = 1000 / 60, each) {
  T += ms;
  for (const t of timers.filter((t) => t.at <= T)) { timers = timers.filter((x) => x !== t); t.fn(); }
  if (window.pending) { window.pending = false; window.dispatchEvent(new Event("scroll")); }
  const run = rafs; rafs = [];
  for (const f of run) f(T);
  c.beat?.tick(ms / 1000);
  c.update(Math.min(0.05, ms / 1000), T);
  each?.(c);
}
export function run(c, seconds, each, ms = 1000 / 60) {
  const end = T + seconds * 1000;
  while (T < end) frame(c, ms, each);
}
const ev = (type, props) => Object.assign(new Event(type, { cancelable: true, bubbles: true }), props);
export const wheel = (deltaY) => { const e = ev("wheel", { deltaX: 0, deltaY, deltaMode: 0, ctrlKey: false }); window.dispatchEvent(e); return e; };
export const key = (k, repeat = false) => { const e = ev("keydown", { key: k, repeat, ctrlKey: false, altKey: false, metaKey: false }); Object.defineProperty(e, "target", { value: new HTMLElement() }); window.dispatchEvent(e); return e; };
export const pointer = (type, p, on = window) => { const e = ev(type, { button: 0, buttons: 1, pointerId: 1, pointerType: "mouse", clientX: 700, clientY: 400, ...p }); on.dispatchEvent(e); return e; };
export const touch = (type, y) => { const t = y === undefined ? [] : [{ clientX: 200, clientY: y }]; const e = ev(type, { touches: t, targetTouches: t, ctrlKey: false }); if (!t.length) e.targetTouches = null, e.clientX = 0, e.clientY = 0; window.dispatchEvent(e); return e; };
/** The browser scrolls by itself (a finger, an anchor, the scrollbar): the page is there, and its event follows. */
export const native = (y) => window.scrollTo(0, y);
export const f = (x) => x.toFixed(3);

/** The mends, tried out (never written to the project). */
function mend(src) {
  const on = new Set(process.env.MEND.split(","));
  const put = (name, a, b) => {
    if (!on.has(name) && !on.has("all")) return;
    if (!src.includes(a)) throw new Error("mend " + name + ": not found");
    src = src.replace(a, b);
  };
  put("end", "if (lenis && !this.gliding && !film.playing && !this.touching && !film.scrub) {", "if (lenis && !this.gliding && !film.playing && !this.touching && !film.scrub && this.Ps < FILM_LEN - 0.05) {");
  put("goal", "!film.playing && !this.touching && !film.scrub", "!film.playing && !this.touching && !film.scrub && this.goal === null");
  put("goal", "    this.goal = P;\n", "    this.goal = P;\n    if (Math.abs(P - this.P) > 0.01) this.dir = Math.sign(P - this.P);\n");
  put("keys", "        touched();\n        this.step(next ? 1 : -1);", "        if (e.repeat && this.gliding) return;\n        const from = this.goal ?? this.P;\n        touched();\n        this.step(next ? 1 : -1, from);");
  put("keys", "  step(dir: 1 | -1) {\n    const P = this.P;", "  step(dir: 1 | -1, P = this.P) {");
  put("drag", "{ immediate: false, lerp: 0.12 }", "{ programmatic: false, lerp: 0.12 }");
  put("size", "const resize = () => this.measure();", "const resize = () => { const { P } = this; this.measure(); if (film.started && P < FILM_LEN + 0.5) { lenis.resize(); lenis.scrollTo(this.y(P), { immediate: true, force: true }); } };");
  return src;
}
