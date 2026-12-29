// The cut of this page. A cut is a list of small edits, in the order they were asked for:
// ["no-pauses", "bigger", "price-first"]. The list is the whole truth: the page is drawn
// from it, undo drops the last step, and it is what the address bar carries, so any cut of
// the page is a link. Nothing is stored.
import { $, $$, still } from "./loop.js";
import { cutTo, holding, length, main, measure, page } from "./page.js";
import { setTheme, theme } from "./theme.js";
import { isEdit, orderOf, without } from "./tokens.js";

export { without };
const root = document.documentElement;
const reel = $(".reel"), pauses = $$("[data-pause]", main), fifteen = $("#short");
const SIZE = { small: 0.86, bigger: 1.18, biggest: 1.36 };

// ---- drawing a cut ---------------------------------------------------------------------------
const long = new Map();
for (const el of $$("[data-short]")) long.set(el, el.innerHTML);
const wrap = (s) => s.split(/([ \u00a0])/).map((w) => (/^[ \u00a0]$/.test(w) ? w : `<span class="w">${w.replace(/&/g, "&amp;").replace(/</g, "&lt;")}</span>`)).join("");
const plain = (s) => s.toLowerCase().replace(/\u00a0/g, " ").replace(/[’]/g, "'").replace(/[^\p{L}\p{N}' ]/gu, "").trim();

function text(short, pop, big) {
  for (const [el, html] of long) {
    const s = el.dataset.short;
    let want = !short ? html : el.id === "h1" ? s.split("|").map((l) => `<span class="ln">${l}</span>`).join("") : el.hasAttribute("data-h") ? wrap(s) : s;
    if (big && el.hasAttribute("data-h") && !el.closest(".beat")) want = want.replace(/&nbsp;|\u00a0/g, " ");   // bigger words need every place to break
    if (el.innerHTML !== want) el.innerHTML = want;
  }
  delete root.dataset.pop;
  if (pop) for (const el of $$("[data-h]", main)) mark(el, pop);
}
/** Put a highlight behind words in a headline, wherever they fall in its markup. */
function mark(el, phrase) {
  const want = plain(phrase).split(" ").filter(Boolean);
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const found = [];
  while (walk.nextNode()) for (const m of walk.currentNode.data.matchAll(/\S+/g)) found.push({ node: walk.currentNode, i: m.index, w: m[0], p: plain(m[0]) });
  const runs = [];
  for (let i = 0; i + want.length <= found.length; i++) if (want.every((w, j) => found[i + j].p === w || (want.length === 1 && w.length > 3 && found[i + j].p.startsWith(w)))) { runs.push(found.slice(i, i + want.length)); i += want.length - 1; }
  // Words side by side in one piece of text share one highlight. From the back, so the
  // places in a text node stay right while it is being split.
  const spans = runs.flatMap((run) => run.reduce((out, h) => { const last = out.at(-1); if (last?.node === h.node) last.end = h.i + h.w.length; else out.push({ node: h.node, i: h.i, end: h.i + h.w.length }); return out; }, []));
  for (const { node, i, end } of spans.reverse()) {
    const word = node.splitText(i);
    word.splitText(end - i);
    const span = document.createElement("span");
    span.className = "pop";
    word.replaceWith(span);
    span.append(word);
  }
  if (spans.length) root.dataset.pop = "";
}
export const canPop = (phrase) => $$("[data-h]", main).some((el) => { const p = ` ${plain(el.textContent)} `, w = plain(phrase); return w && (p.includes(` ${w} `) || (w.length > 3 && !w.includes(" ") && p.includes(` ${w}`))); });

/** Everything about the page that a cut decides. */
export function draw(list) {
  const has = (t) => list.includes(t);
  const only = has("15s");
  const gone = new Set(list.filter((t) => /^no-(?!pauses)/.test(t)).map((t) => t.slice(3)));
  still.ask(has("still"));
  root.toggleAttribute("data-caps", has("caps"));
  root.toggleAttribute("data-lower", has("lower"));
  root.style.setProperty("--cap", String(SIZE[list.find((t) => t in SIZE)] ?? 1));
  if (has("one-word")) root.dataset.words = "1"; else if (has("three-words")) root.dataset.words = "3"; else delete root.dataset.words;
  root.toggleAttribute("data-logo", has("big-logo"));
  root.toggleAttribute("data-punchy", has("punchy"));
  if (has("no-pauses")) root.dataset.pauses = "cut"; else delete root.dataset.pauses;
  page.speed = has("fastest") ? 2 : has("faster") ? 1.5 : has("slower") ? 0.75 : 1;
  text(has("punchy"), list.find((t) => t.startsWith("pop:"))?.slice(4), has("bigger") || has("biggest"));

  // The order of the parts, and which are in
  const order = orderOf(list), front = order.indexOf("reel");
  const parts = order.map((id) => (id === "reel" ? reel : document.getElementById(id)));
  const on = (el) => !only && !(el === reel ? gone.has("top") && gone.has("how") : gone.has(el.id));
  const intro = $(".intro"), how = $("#how");
  intro.hidden = gone.has("top");
  how.hidden = gone.has("how");
  reel.toggleAttribute("data-no-top", intro.hidden);
  let before = null, n = 0;
  const line = [];
  for (const el of parts) {
    el.hidden = !on(el);
    if (el.hidden) continue;
    if (before) line.push(pauses[n++]);
    line.push(el);
    before = el;
  }
  pauses.forEach((p, i) => { p.hidden = i >= n; });
  for (const el of parts) el.toggleAttribute("data-lead", el === line[0]);
  fifteen.hidden = !only;
  // Everything moves around the film, never the film itself, so what is playing keeps playing.
  const want = [...line, ...parts.filter((p) => p.hidden), ...pauses.slice(n), fifteen];
  const mid = want.indexOf(reel);
  for (const el of want.slice(0, mid)) main.insertBefore(el, reel);
  let last = reel;
  for (const el of want.slice(mid + 1)) { if (last.nextElementSibling !== el) last.after(el); last = el; }
  root.toggleAttribute("data-no-intro", !only && (gone.has("top") || front > 0));
  root.toggleAttribute("data-fifteen", only);

  const t = has("dark") ? "dark" : has("light") ? "light" : null;
  if (t && theme() !== t) { if (!("before" in themeWas)) themeWas.before = theme(); setTheme(t); }
  else if (!t && "before" in themeWas) { const was = themeWas.before; delete themeWas.before; if (theme() !== was) setTheme(was); }
}
const themeWas = {};
/** The footer's switch sets the theme for good: a cut no longer decides it. */
export function themeByHand() {
  delete themeWas.before;
  if (cut.list.some((t) => t === "dark" || t === "light")) { cut.list = cut.list.filter((t) => t !== "dark" && t !== "light"); address(); }
}

// ---- the cut, its history, and the address ------------------------------------------------------
export const cut = { list: [], past: [], next: [] };
const heard = [];
export const onCut = (fn) => { heard.push(fn); };
const address = () => {
  const hash = cut.list.map((t) => encodeURIComponent(t).replace(/%3A/g, ":").replace(/%20/g, "+")).join(",");
  history.replaceState(null, "", hash ? `#${hash}` : location.pathname + location.search);
};
export const readAddress = (hash = location.hash) => {
  let s = "";
  try { s = decodeURIComponent(hash.slice(1).replace(/\+/g, " ")); } catch { return null; }
  const list = s.split(",").map((t) => t.trim()).filter(Boolean);
  return list.length && list.every(isEdit) ? list : null;
};
export const link = () => location.href;

// ---- the wipe --------------------------------------------------------------------------------------
// The orange line crosses the page and the new cut is behind it. Where the browser can't show
// two versions at once the page just changes.
let busy = null;
export async function wipe(change, back = false) {
  if (still.matches || document.hidden || !document.startViewTransition) { change(); return; }
  if (busy) { busy.skipTransition(); await busy.finished.catch(() => {}); }
  const name = (n) => root.style.setProperty("view-transition-name", n);
  root.dataset.wipe = back ? "back" : "on";
  name("was");
  const v = (busy = document.startViewTransition(() => { name("now"); change(); }));
  v.ready.catch(() => {});
  v.finished.catch(() => {}).then(() => { if (busy === v) { busy = null; delete root.dataset.wipe; name(""); } });
  await v.updateCallbackDone;
}

/** Make the page into this cut. `top` starts it from the beginning, `y` puts it at a place;
 *  otherwise the part being read stays where it is. Returns the length before and after. */
export async function set(list, { back = false, top = false, y, quiet = false, remember = true } = {}) {
  const was = length();                                 // as it is right now: a slider or an open answer may have changed it
  if (remember) { cut.past.push({ list: cut.list, y: scrollY }); cut.next = []; }
  cut.list = list;
  const change = () => {
    const apply = () => { draw(list); };
    if (top || y !== undefined) { apply(); cutTo(y ?? 0); } else holding(apply);
    measure();
  };
  if (quiet || list.includes("still")) change(); else await wipe(change, back);
  address();
  heard.forEach((fn) => fn(cut));
  return { was, is: page.total / page.speed };
}
/** What the page would measure as other cuts, without showing them: fn gets a function that
 *  says how long a cut would be, and can ask as often as it likes. */
export function trying(fn) {
  const y = scrollY, out = fn((list) => { draw(list); return length(); });
  draw(cut.list);
  measure(true);
  if (scrollY !== y) cutTo(y);
  return out;
}
