// live.mjs: the published page's clock on the real Lenis, with a pretended window: as it is, and with one condition more.
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
import { setMaxListeners } from "node:events";
const root = pathToFileURL("C:/Nerodyn/story-film/player/critic/master/");
const lib = pathToFileURL("C:/Nerodyn/wt/story/node_modules/");
const ts = (await import(new URL("typescript/lib/typescript.js", lib).href)).default;
const MEND = process.argv[2] === "mend";
registerHooks({
  resolve(name, from, next) {
    if (name === "lenis") return { url: new URL("lenis/dist/lenis.mjs", lib).href, shortCircuit: true };
    const to = name.startsWith("@/") ? new URL(name.slice(2), root) : /^\.\.?\//.test(name) && from.parentURL ? new URL(name, from.parentURL) : null;
    if (to && existsSync(fileURLToPath(to.href + ".ts"))) return { url: to.href + ".ts", shortCircuit: true };
    return next(name, from);
  },
  load(url, about, next) {
    if (!url.startsWith("file:") || !url.endsWith(".ts")) return next(url, about);
    let src = readFileSync(fileURLToPath(url), "utf8").replace(/\r\n/g, "\n");
    if (MEND && url.endsWith("film/clock.ts")) {
      const a = "if (lenis && !this.gliding && !film.playing && !this.touching) {";
      if (!src.includes(a)) throw new Error("not found");
      src = src.replace(a, "if (lenis && !this.gliding && !film.playing && !this.touching && this.Ps < FILM_LEN - 0.05) {");
    }
    return { format: "module", source: ts.transpileModule(src, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText, shortCircuit: true };
  },
});
let T = 1000; performance.now = () => T;
let timers = [], tid = 1, rafs = [];
globalThis.setTimeout = (fn, ms = 0) => (timers.push({ id: tid, at: T + ms, fn }), tid++);
globalThis.clearTimeout = (id) => (timers = timers.filter((t) => t.id !== id));
globalThis.requestAnimationFrame = (fn) => (rafs.push(fn), rafs.length);
globalThis.cancelAnimationFrame = () => {};
const VH = 900, LEN = 36.38;
class Window extends EventTarget {
  innerWidth = 1440; innerHeight = VH; scrollX = 0; scrollY = 0; pending = false;
  scrollTo(a, b) { const y = typeof a === "object" ? a.top : b; const to = Math.max(0, Math.min((LEN - 1) * VH, y)); if (to !== this.scrollY) { this.scrollY = to; this.pending = true; } }
}
class HTMLElement extends EventTarget { closest() { return null; } isContentEditable = false; }
Object.assign(globalThis, { Window, HTMLElement, HTMLAnchorElement: class extends HTMLElement {}, ResizeObserver: class { observe() {} disconnect() {} } });
const window = (globalThis.window = new Window()); setMaxListeners(0, window);
const classes = new Set();
const rootEl = Object.assign(new HTMLElement(), { classList: { add: (c) => classes.add(c), remove: (c) => classes.delete(c), [Symbol.iterator]: () => classes[Symbol.iterator]() } });
Object.defineProperty(rootEl, "scrollHeight", { get: () => LEN * VH }); Object.defineProperty(rootEl, "scrollWidth", { get: () => 1440 });
const track = { style: { getPropertyValue: () => `${VH}px`, setProperty() {} }, getBoundingClientRect: () => ({ top: -window.scrollY }) };
globalThis.document = { documentElement: rootEl, querySelector: (q) => (q === ".st-track" ? track : null), activeElement: null };
globalThis.getComputedStyle = () => ({}); globalThis.location = { search: "" };
const load = (m) => import(new URL(`components/story/${m}.ts`, root).href);
const { Clock } = await load("film/clock"); const { film } = await load("store");
const stage = Object.assign(new HTMLElement(), { setPointerCapture() {} });
Object.assign(film, { P: 0, Ps: 0, vw: 1440, vh: VH, started: true, ready: true, playing: false });
const run = (c, s) => { const end = T + s * 1000; while (T < end) { T += 1000 / 60; for (const t of timers.filter((t) => t.at <= T)) { timers = timers.filter((x) => x !== t); t.fn(); } if (window.pending) { window.pending = false; window.dispatchEvent(new Event("scroll")); } const r = rafs; rafs = []; for (const f of r) f(T); c.update(1 / 60, T); } };
const wheel = (d) => window.dispatchEvent(Object.assign(new Event("wheel", { cancelable: true, bubbles: true }), { deltaX: 0, deltaY: d, deltaMode: 0, ctrlKey: false }));
const make = () => { window.scrollY = 0; const c = new Clock(); c.start(stage); return c; };
const y = () => (window.scrollY / VH).toFixed(2);
console.log(MEND ? "with one condition more:" : "as it is:");
{ const c = make(); c.jump(29.6); run(c, 1.5); for (let i = 0; i < 60; i++) { wheel(120); run(c, 0.1); } run(c, 2); console.log("  60 notches of the wheel from the end:", y(), "of", LEN - 1);
  for (let i = 0; i < 90; i++) { wheel(-120); run(c, 0.1); } run(c, 3); console.log("  ...and 90 back:", y(), "the film at", c.Ps.toFixed(2)); }
{ const c = make(); c.jump(29.6); run(c, 1.5); window.scrollTo(0, 33.1 * VH); run(c, 1.5); console.log("  the closing button (#contact, 33.10):", y()); }
{ const c = make(); c.jump(9.2); run(c, 1.5); window.scrollTo(0, 33.1 * VH); run(c, 1.5); console.log("  a link from the middle of the film to 33.10:", y()); }
{ const c = make(); c.jump(9.2); run(c, 1.5); for (let i = 0; i < 10; i++) { wheel(120); run(c, 0.05); } run(c, 4); console.log("  ten quick notches in the film, as ever:", y(), "the film at", c.Ps.toFixed(2)); }
const { RESTS } = await load("timeline");
{ const c = make(); c.jump(RESTS[12]); run(c, 1.5); const out = []; window.scrollTo(0, 33.1 * VH); for (let i = 0; i < 6; i++) { run(c, 1 / 60); out.push(`${y()} P ${c.P.toFixed(2)} Ps ${c.Ps.toFixed(2)} ${c.lenis.isScrolling}`); } console.log("  frame by frame:", out.join(" | ")); }
