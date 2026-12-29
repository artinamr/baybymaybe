// The page as a video. Every section is a clip. It lasts as long as the words in it need at
// 6 a second, plus a fixed time for what there is to watch (data-fixed). An empty gap between
// two sections is a pause, and a pause lasts 1.2 seconds. Those numbers are what the ask bar
// reports, and Play plays the page in exactly that time.
import { $, $$, clamp, scrollNow } from "./loop.js";

export const WORDS_A_SECOND = 6;
export const GAP = 1.2;
export const main = $("#main");
export const page = { clips: [], items: [], total: 0, speed: 1, vh: innerHeight, vw: innerWidth, max: 0, bar: 0, dockTop: innerHeight };

// The film's words are read while the clips run, so its fixed time covers them.
const SKIP = ".sr,[hidden],[aria-hidden='true'],svg,script,style,button,.credit,html.live .beats";
/** Words a reader can see in an element, right now. */
export function words(el) {
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
    acceptNode: (n) => {
      if (n.nodeType === 3) return NodeFilter.FILTER_ACCEPT;
      if (n.matches(SKIP) && !n.matches("[data-ask]")) return NodeFilter.FILTER_REJECT;
      if (n.parentElement?.matches("details:not([open])") && n.localName !== "summary") return NodeFilter.FILTER_REJECT;
      return n.checkVisibility && !n.checkVisibility({ visibilityProperty: true }) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_SKIP;
    },
  });
  let text = "";
  while (walk.nextNode()) text += walk.currentNode.data;
  return text.trim().split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length;
}

// The parts and the gaps that are on the page, and how long each of them lasts.
const shown = () => $$("[data-clip],[data-pause]", main).filter((el) => !el.closest("[hidden]"));
const closed = (el) => el.hasAttribute("data-pause") && document.documentElement.dataset.pauses === "cut";
const lasts = (el) => (closed(el) ? 0 : el.hasAttribute("data-pause") ? GAP : Number(el.dataset.fixed) + words(el) / WORDS_A_SECOND);
/** How long the page is as it stands. Nothing has to be laid out to know that. */
export const length = () => shown().reduce((t, el) => t + lasts(el), 0) / page.speed;

const heard = [];
export const onMeasure = (fn) => { heard.push(fn); };

/** Read the page as it is now: what is on it, where, and how long each part takes.
 *  Quietly, when nothing has changed and nobody needs to hear about it. */
export function measure(quiet) {
  const vh = innerHeight, y = scrollY;
  page.vh = vh;
  page.vw = document.documentElement.clientWidth;
  page.max = Math.max(0, document.documentElement.scrollHeight - vh);
  page.bar = $("[data-top]")?.offsetHeight ?? 0;
  const dock = $("[data-dock]");
  page.dockTop = dock && !dock.hidden ? dock.offsetTop : vh;
  const items = shown().filter((el) => !closed(el)).map((el) => {
    const pause = el.hasAttribute("data-pause"), top = el.getBoundingClientRect().top + y;
    return { el, pause, id: pause ? "" : el.id || "top", name: el.dataset.clip ?? "", brief: el.dataset.brief ?? "", y0: top, bottom: top + el.offsetHeight, seconds: lasts(el) };
  });
  items.forEach((it, i) => { it.y1 = items[i + 1]?.y0 ?? it.bottom; });

  // Time is read at a line 40% down the screen; near the very top it slides up to meet it.
  const f = vh * 0.4, k = vh * 0.6;
  const scrollFor = (at) => clamp(at < k + f ? (at * k) / (k + f) : at - f, 0, page.max);
  let t = 0;
  for (const it of items) {
    it.s0 = scrollFor(it.y0);
    it.s1 = Math.max(it.s0, scrollFor(it.y1));
    it.t0 = t;
    t += it.seconds;
    it.t1 = t;
  }
  page.items = items;
  page.clips = items.filter((it) => !it.pause);
  page.total = t;
  if (quiet !== true) heard.forEach((fn) => fn(page));
}
let timer = 0;
/** Read it again in a moment: the window changed, or some of the words did. */
export const again = () => { clearTimeout(timer); timer = setTimeout(measure, 60); };

export const timeAt = (scroll) => {
  for (const it of page.items) if (scroll < it.s1) return it.t0 + (it.t1 - it.t0) * clamp((scroll - it.s0) / (it.s1 - it.s0 || 1));
  return page.total;
};
export const scrollAt = (time) => {
  for (const it of page.items) if (time < it.t1) return it.s0 + (it.s1 - it.s0) * clamp((time - it.t0) / (it.t1 - it.t0 || 1));
  return page.items.at(-1)?.s1 ?? 0;
};
export const clipAt = (time) => page.clips.findLast((c) => time >= c.t0 - 0.001) ?? page.clips[0];

/** Go to a scroll position at once, the way one clip cuts to the next. */
export const cutTo = (y) => scrollNow(Math.max(0, y));

/** Do something that changes the layout without the part being read moving away. */
export function holding(fn) {
  const line = innerHeight * 0.4;
  const el = page.clips.map((c) => c.el).find((e) => { const r = e.getBoundingClientRect(); return r.top <= line && r.bottom > line; }) ?? page.clips[0]?.el;
  const before = el?.getBoundingClientRect().top ?? 0;
  fn();
  if (el && !el.closest("[hidden]")) cutTo(scrollY + el.getBoundingClientRect().top - before);
}

export const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
/** Seconds the way the app says them: 4.64 s. */
export const secs = (s) => `${s.toFixed(2)} s`;
