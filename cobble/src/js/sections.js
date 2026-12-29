// What the parts of the page do when you get to them: the style card you can change, the
// three kinds of video being cut, the editor's screens, the price that answers you, and Sid
// and Peter's own teaser.
// Everything plays once, when it can be seen, and again if you ask.
import { CARD, LONGEST, cellAt, plan, strip } from "../content/card.mjs";
import { FPS, KINDS, REST } from "../content/kinds.mjs";
import { MINUTES, PRICE, usd } from "../content/site.mjs";
import { $, $$, onFrame, span, still, wake } from "./loop.js";
import { quiet } from "./device.js";
import { apply } from "./ask.js";
import { cut } from "./edits.js";
import { again as remeasure, onMeasure } from "./page.js";

const save = navigator.connection?.saveData;
const HERE = "-64px 0px -76px 0px";        // the screen, without the bar at the top and the box at the bottom
/** Call fn once, the first time this much of an element is on screen. */
const once = (el, part, fn) => {
  const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { io.disconnect(); fn(); } }, { threshold: part, rootMargin: HERE });
  io.observe(el);
};

// ---- the style card ----------------------------------------------------------------------------
function card() {
  const view = $("[data-style-view]"), img = $(".look-i", view), cap = $(".look-c", view), word = $("span", cap), run = $(".look-run", view), head = $(".look-head", view), same = $("[data-style-same]");
  const which = Object.fromEntries(Object.keys(CARD).map((k) => [k, 0]));
  const value = (k) => CARD[k][which[k]][1];
  const now = () => plan({ pace: value("pace"), words: value("words"), air: value("air") });
  let p = now(), t = -1, shot = -1, said = null;
  const say = (s) => (value("case") === "upper" ? s.toUpperCase() : value("case") === "lower" ? s.toLowerCase() : s);
  const show = (time) => {
    const i = Math.max(0, p.clips.findLastIndex((c) => time >= c.t)), c = p.caps.find((x) => time >= x.t && time < x.t + x.d);
    if (i !== shot) { shot = i; img.style.backgroundPosition = cellAt(p.clips[i].raw); }
    const s = c ? say(c.text) : "";
    if (s !== said) { said = s; word.textContent = s; }
    head.style.setProperty("--h", (time / LONGEST).toFixed(4));
  };
  const rest = () => { t = -1; shot = -1; show(p.caps[0].t + 0.01); };
  const play = () => { if (still.matches) { rest(); return; } t = 0; shot = -1; wake(); };
  onFrame((_, dt) => {
    if (t < 0) return false;
    t += dt;
    if (t >= p.total) { rest(); return false; }
    show(t);
    return true;
  });
  const set = () => {
    p = now();
    run.innerHTML = strip(p);
    cap.style.setProperty("--at", `${value("place")}%`);
    play();
  };
  const turn = (el) => {
    const k = el.dataset.pick;
    which[k] = (which[k] + 1) % CARD[k].length;
    const [label, , out] = CARD[k][which[k]];
    el.textContent = label;
    const o = $(`[data-out="${k}"]`);
    if (o && out) o.textContent = out;
    for (const n of [el, k === "pace" ? o : null]) if (n) { delete n.dataset.new; void n.offsetWidth; n.dataset.new = ""; }
    set();
    remeasure();                                       // "second and a half" takes longer to read than "three seconds"
  };
  for (const el of $$("[data-pick]")) {
    el.addEventListener("click", () => turn(el));
    el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); turn(el); } });
  }
  $("[data-style-play]").addEventListener("click", play);
  // Cut this page the way the card says: its headlines are its captions.
  same.addEventListener("click", () => {
    const want = Object.keys(CARD).flatMap((k) => CARD[k][which[k]][3]);
    const off = Object.values(CARD).flatMap((v) => v.flatMap((o) => o[3])).filter((x) => !want.includes(x) && cut.list.includes(x));
    apply(want, off, "This page is already cut the way the card says.");
  });
  rest();
  once(view, 0.6, play);
}

// ---- the videos in the page ------------------------------------------------------------------------
// Each stands on a still. Its video is asked for when it is near, plays when it is here, and
// goes back to the still when it is over or when you leave. Tap it and it stops where it is, tap
// again and it goes on. Once you have seen it through, or stopped it, it waits to be asked.
function plays(view, { tick, rest, is } = {}) {
  const v = $("video", view);
  let on = false, seen = false, stopped = false;
  const shown = () => "on" in view.dataset, tell = () => is?.(on ? "pause" : seen && !shown() ? "again" : "play");
  const load = () => { if (!v.src) { v.preload = "auto"; v.src = v.dataset.src; } };
  const home = () => { on = false; v.pause(); delete view.dataset.on; rest?.(); tell(); };
  const play = () => {
    if (on) return;
    load();
    on = true;
    if (!shown()) v.currentTime = 0;
    v.play().then(() => { if (on) { view.dataset.on = ""; tell(); wake(); } }).catch(() => { if (on) home(); });
    tell();
  };
  if (tick) onFrame(() => { if (!on || !shown()) return false; tick(v.currentTime); return true; });
  v.addEventListener("ended", () => { seen = true; home(); });
  view.addEventListener("click", () => { stopped = on; if (on) { on = false; v.pause(); tell(); } else play(); });
  new IntersectionObserver(([e], near) => { if (e.isIntersecting && !save) { near.disconnect(); load(); } }, { rootMargin: "80% 0px" }).observe(view);
  new IntersectionObserver(([e]) => { if (!e.isIntersecting && (on || shown())) home(); }).observe(view);
  new IntersectionObserver(([e]) => { if (e.intersectionRatio >= 0.69 && !seen && !stopped && !still.matches && !save) play(); }, { threshold: 0.7, rootMargin: HERE }).observe(view);
  return play;
}

// ---- talk, voiceover, montage --------------------------------------------------------------------
// A few seconds of each, with its own timeline running under it. Side by side they start
// together; on a phone they are a row you swipe, and each starts when it gets there.
function kind(el) {
  const { clips, words } = KINDS[el.dataset.kind], cuts = clips.reduce((all, n) => [...all, all.at(-1) + n / FPS], [0]);
  const view = $(".kind-v", el), line = $(".kind-c span", view), row = $(".k-row", el), bits = $$("b", row), head = $(".kind-h", el);
  let shot = -1, at = 0, places = [];
  const say = (s) => { if (line && s !== line.textContent) line.textContent = s; };
  const put = (t) => {
    at = t;
    const i = Math.min(bits.length - 1, Math.max(0, cuts.findLastIndex((c) => t >= c))), [x, w] = places[i];
    head.style.transform = `translate3d(${(x + w * span(t, cuts[i], cuts[i + 1])).toFixed(1)}px, 0, 0)`;
    if (i !== shot) { shot = i; bits.forEach((b, j) => b.toggleAttribute("data-on", j === i)); }
  };
  onMeasure(() => { places = bits.map((b) => [b.offsetLeft - row.offsetLeft, b.offsetWidth]); put(at); });
  const play = plays(view, {
    tick(t) { put(t); if (words) say(words.findLast(([from]) => t >= from / FPS)[1]); },
    rest() { put(0); if (words) say(words[REST[el.dataset.kind]][1]); },
  });
  view.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse" && !still.matches) play(); });
}
function kinds() {
  $$("[data-kind]").forEach(kind);
  const row = $(".kinds"), swipe = matchMedia("(max-width: 699px)"), keys = () => { if (swipe.matches) row.tabIndex = 0; else row.removeAttribute("tabindex"); };
  swipe.addEventListener("change", keys);
  keys();
}

// ---- the editor's screens --------------------------------------------------------------------------
function editor() {
  const tabs = $$("[data-tab]"), screens = $$("[data-screens] img");
  tabs.forEach((b, i) => b.addEventListener("click", () => {
    tabs.forEach((x, j) => { if (i === j) x.setAttribute("aria-current", "true"); else x.removeAttribute("aria-current"); });
    screens.forEach((x, j) => x.toggleAttribute("data-on", i === j));
    remeasure();
  }));
}

// ---- the price ------------------------------------------------------------------------------------
const long = (m) => (m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`);
function price() {
  const box = $("[data-calc]"), n = $("#n"), m = $("#m"), then = $('[data-bar="then"]'), plans = $$("[data-plan]");
  const each = (v) => { const c = Math.round((PRICE.pro / v) * 100); return c >= 100 ? usd(c / 100) : `${c} cents`; };
  const text = (s, v) => { const el = $(s); if (el.textContent !== v) el.textContent = v; };
  const fill = (el) => el.style.setProperty("--f", `${((el.value - el.min) / (el.max - el.min)) * 100}%`);
  let read = "";
  const put = () => {
    const v = Number(n.value), min = Number(m.value), pro = v > PRICE.freeVideos;
    text("[data-n]", String(v));
    text("[data-m]", long(min));
    text("[data-now-h]", long(v * min));
    text("[data-then-h]", long(v * MINUTES));
    text("[data-back]", long(v * (min - MINUTES)));
    then.style.setProperty("--k", (MINUTES / min).toFixed(4));
    fill(n);
    fill(m);
    for (const p of plans) {
      const mine = p.dataset.plan === (pro ? "pro" : "free"), s = $(".this", p);
      p.toggleAttribute("data-on", mine);
      s.hidden = !mine;
      s.textContent = !mine ? "" : pro ? `Your ${v} a month, at about ${each(v)} each.` : `Your ${v} a month, for nothing.`;
    }
    n.setAttribute("aria-valuetext", `${v} video${v === 1 ? "" : "s"} a month`);
    m.setAttribute("aria-valuetext", long(min));
    // "$2.50" is one word and "40 cents" is two: the page takes longer to read.
    const words = String(box.textContent.split(/\s+/).length + $(".plan[data-on] .this").textContent.split(/\s+/).length);
    if (read && words !== read) remeasure();
    read = words;
  };
  box.hidden = false;
  n.addEventListener("input", put);
  m.addEventListener("input", put);
  put();
}

// ---- sid and peter's teaser -----------------------------------------------------------------------
const SAYS = { play: "Play our teaser", pause: "Pause", again: "Watch it again" };
function us() {
  const view = $("[data-us]"), button = $(".again", view), says = $("span", button);
  plays(view, { is(now) { if (now === "pause") quiet(); if (button.dataset.is !== now) { button.dataset.is = now; says.textContent = SAYS[now]; } } });
}

export function startSections() {
  card();
  kinds();
  editor();
  price();
  us();
  const far = $(".far");
  once(far, 0.6, () => { far.dataset.seen = ""; });
}
