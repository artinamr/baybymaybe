// What the parts of the page do when you get to them: the style card you can change, the
// price that answers you, the gap between the founders, and the pile of everything cut.
import { CARD, LONGEST, cellAt, plan, strip } from "../content/card.mjs";
import { FEED } from "../content/reel.mjs";
import { PRICE, usd } from "../content/site.mjs";
import { $, $$, mix, onFrame, still, wake } from "./loop.js";
import { apply } from "./ask.js";
import { cut, onCut } from "./edits.js";
import { again as remeasure, onMeasure, page } from "./page.js";
import { hull, outline, pebble, world } from "./physics.js";
import { avoid, mood, sit } from "./rider.js";
import { PARTS } from "./say.js";

/** Call fn once, the first time this much of an element is on screen. */
const once = (el, part, fn) => { const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { io.disconnect(); fn(); } }, { threshold: part, rootMargin: "0px 0px -76px 0px" }); io.observe(el); };

// ---- the style card ----------------------------------------------------------------------------
function card() {
  const view = $("[data-style-view]"), img = $(".sv-img", view), cap = $(".sv-cap", view), word = $("span", cap), run = $(".sv-run", view), head = $(".sv-head", view), again = $("[data-style-play]"), same = $("[data-style-same]");
  const at = Object.fromEntries(Object.keys(CARD).map((k) => [k, 0]));
  const value = (k) => CARD[k][at[k]][1];
  let p = plan({ pace: value("pace"), words: value("words"), air: value("air") }), t = -1, shot = -1, said = null;
  const say = (s) => (value("case") === "upper" ? s.toUpperCase() : value("case") === "lower" ? s.toLowerCase() : s);
  const show = (time) => {
    const i = Math.max(0, p.clips.findLastIndex((c) => time >= c.t)), c = p.caps.find((x) => time >= x.t && time < x.t + x.d);
    if (i !== shot) { shot = i; img.style.backgroundPosition = cellAt(p.clips[i].raw); }
    const s = c ? say(c.text) : "";
    if (s !== said) { said = s; word.textContent = s; }
    head.style.left = `${(time / LONGEST) * 100}%`;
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
    p = plan({ pace: value("pace"), words: value("words"), air: value("air") });
    run.innerHTML = strip(p);
    cap.style.setProperty("--at", `${value("place")}%`);
    play();
  };
  const turn = (el) => {
    const k = el.dataset.pick;
    at[k] = (at[k] + 1) % CARD[k].length;
    const [label, , out] = CARD[k][at[k]];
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
  again.addEventListener("click", play);
  // Cut this page the way the card says: its headlines are its captions.
  same.addEventListener("click", () => {
    const want = Object.keys(CARD).flatMap((k) => CARD[k][at[k]][3]);
    const off = Object.values(CARD).flatMap((v) => v.flatMap((o) => o[3])).filter((x) => !want.includes(x) && cut.list.includes(x));
    apply(want, off, "This page is already cut the way the card says.");
  });
  rest();
  once(view, 0.6, play);
}

// ---- the price ------------------------------------------------------------------------------------
function price() {
  const box = $("[data-slide]"), n = $("#n"), out = $("[data-n]"), says = $("[data-answer]"), stones = $$(".stones i", box), plans = $$("[data-plan]");
  const each = (v) => { const c = Math.round((PRICE.pro / v) * 100); return c >= 100 ? usd(c / 100) : `${c} cents`; };
  let ride = 0, last = "";
  const put = () => {
    const v = Number(n.value), pro = v > PRICE.freeVideos;
    out.textContent = v;
    n.style.setProperty("--f", `${((v - 1) / 59) * 100}%`);
    stones.forEach((s, i) => { s.toggleAttribute("data-on", i < v); s.toggleAttribute("data-free", i < Math.min(v, PRICE.freeVideos)); });
    plans.forEach((p) => p.toggleAttribute("data-on", p.dataset.plan === (pro ? "pro" : "free")));
    const s = !pro ? "Free covers that. You pay nothing." : v <= PRICE.proVideos ? `That’s Pro, ${usd(PRICE.pro)} a month. About ${each(v)} a video.` : `Pro stops at ${PRICE.proVideos} AI videos a month. Editing by hand has no limit.`;
    if (s !== last) { says.textContent = last = s; remeasure(); }
    n.setAttribute("aria-valuetext", `${v} video${v === 1 ? "" : "s"} a month`);
  };
  box.hidden = false;
  put();
  let timer = 0;
  // He comes and sits on the stone you are moving.
  const on = () => { ride = 1; clearTimeout(timer); timer = setTimeout(() => { ride = 0; wake(); }, 2600); wake(); };
  n.addEventListener("input", () => { put(); on(); });
  n.addEventListener("pointerdown", on);
  sit("slider", 2, () => {
    if (!ride || box.closest("[hidden]")) return null;
    const r = n.getBoundingClientRect();
    if (r.top < 60 || r.bottom > page.dockTop) return null;
    return { x: r.left + 22 + (r.width - 44) * ((n.value - 1) / 59), y: r.top + r.height / 2 - 16, s: 0.86, mood: "focused" };
  });
}

// ---- 11,000 km --------------------------------------------------------------------------------------
function gap() {
  const far = $("[data-far]"), a = $(".who-a", far), b = $(".who-b", far);
  const lay = () => {
    if (far.closest("[hidden]")) return;
    const W = far.offsetWidth, w = a.offsetWidth * (innerWidth < 900 ? 0.6 : 1);
    for (const [k, v] of [["who", $("img", a).offsetHeight], ["away", W - b.offsetLeft - b.offsetWidth], ["from", w], ["to", W - w]]) far.style.setProperty(`--${k}`, `${v}px`);
  };
  onMeasure(lay);
  lay();
  once(a, 0.85, () => { lay(); far.dataset.seen = ""; mood("wow", 1400); });
}

// ---- the floor -------------------------------------------------------------------------------------------
// Everything this page cut, in a pile you can poke: the two stumbles from the headline, the
// tries that broke off, the pauses, and whatever you cut yourself.
function floor() {
  const box = $("[data-floor]"), note = $("p", box), drops = $(".drop", box);
  if (!box) return;
  let pile = null, stones = [], seen = false, held = null, top = 0, left = 0, W = 0, H = 0, edge = 0, sleepy = true;
  const wide = () => W >= 900;
  const label = (t, cls = "") => { const b = document.createElement("b"); b.textContent = t; if (cls) b.className = cls; drops.append(b); return b; };
  /** One of his tries, as a stone: the same outline for the eye and for the physics. */
  const photo = (raw, seed) => {
    const w = wide() ? 150 : 98, h = (w * 184) / 252, b = label("", "try"), s = pebble(seed);
    b.style.cssText = `width:${w}px;height:${h}px;background-position:${cellAt(raw)};clip-path:polygon(${outline(s, w / 2, h / 2, 44).map(([x, y]) => `${(x + w / 2).toFixed(1)}px ${(y + h / 2).toFixed(1)}px`).join(",")})`;
    b._pts = outline(s, w / 2, h / 2);
    return b;
  };
  const drop = (el, x, y, a = 0) => {
    const w = el.offsetWidth / 2, h = el.offsetHeight / 2, c = Math.min(h, 20) * 0.5;
    const pts = el._pts ?? hull([[-w + c, -h], [w - c, -h], [w, -h + c], [w, h - c], [w - c, h], [-w + c, h], [-w, h - c], [-w, -h + c]]);
    const body = pile.add({ pts, x, y, a, el, density: 0.7, upright: el._pts ? 0 : 70 });
    stones.push(body);
    return body;
  };
  const build = () => {
    for (const s of stones) s.el?.remove();
    stones = [];
    W = box.clientWidth;
    let seed = 5;
    const rnd = () => ((seed = (seed * 48271) % 2147483647) - 1) / 2147483646;
    const mine = cut.list.filter((t) => /^no-(?!pauses)/.test(t)).map((t) => PARTS[t.slice(3)].said).sort((a, b) => / and /.test(b) - / and /.test(a));
    const gone = cut.list.includes("no-pauses") ? 7 : cut.list.filter((t) => /^gap-/.test(t)).length;
    const tries = FEED.filter((f) => f.say && !f.good);
    const make = [...tries.map((f, i) => () => photo(f.raw, 20 + i)), () => label("um,", "word"), () => label("like,", "word"), ...Array(gone).fill(() => label("1.2 s", "gone")), ...mine.map((t) => () => label(t, "mine"))];
    const list = ["2 stumbles", `${tries.length} tries that broke off`, gone && `${gone} pause${gone === 1 ? "" : "s"} you took out`, ...mine].filter(Boolean);
    note.textContent = `Cut from this page: ${list.slice(0, -1).join(", ")} and ${list.at(-1)}.`;
    // Nothing falls across the words: it all comes out from under them. And the more there is,
    // the taller the floor, so the pile never reaches them either.
    edge = note.offsetTop + note.offsetHeight + 8;
    drops.style.clipPath = `inset(${edge}px 0 0)`;
    const all = make.map((fn) => fn()), room = all.reduce((n, el) => n + el.offsetWidth * el.offsetHeight, 0) / (W * (wide() ? 0.52 : 0.92)) / 0.72;
    box.style.minHeight = `${Math.min(560, Math.round(note.offsetTop + note.offsetHeight + 56 + room))}px`;
    H = box.clientHeight;
    pile = world({ gravity: 2400, friction: 0.6 });
    pile.wall(0, -1, -H); pile.wall(1, 0, 6); pile.wall(-1, 0, -W + 6);
    all.forEach((el, i) => drop(el, mix(wide() ? 0.13 : 0.18, wide() ? 0.6 : 0.82, (i * 0.618 + rnd() * 0.16) % 1) * W, -70 - i * 84, (rnd() - 0.5) * 1.1));
    sleepy = false;
    // With less motion it is simply there, already fallen.
    if (still.matches) { for (let i = 0; i < 1500 && !pile.asleep; i++) pile.tick(1 / 120); put(); sleepy = true; }
    wake();
  };
  const put = () => { for (const s of stones) s.el.style.transform = `translate(${(s.x - s.el.offsetWidth / 2).toFixed(1)}px, ${(s.y - s.el.offsetHeight / 2).toFixed(1)}px) rotate(${s.a.toFixed(4)}rad)`; };
  const place = () => { const r = box.getBoundingClientRect(); top = r.top; left = r.left; };
  // He gets out of the way of these as they fall, not only once they have landed.
  avoid(() => {
    if (!pile || !box.offsetParent) return [];
    place();
    if (top > innerHeight || top + H < 0) return [];
    return stones.map(({ wp }) => {
      const x = wp.map((p) => p[0]), y = wp.map((p) => p[1]);
      return [left + Math.min(...x), top + Math.max(edge, Math.min(...y)), left + Math.max(...x), top + Math.max(...y)];
    }).filter(([, t, , b]) => b > t);
  });
  onFrame((_, dt) => {
    if (!pile || sleepy) return false;
    const on = pile.tick(dt);
    put();
    if (!on) sleepy = true;
    return on;
  });
  once(box, 0.35, () => { seen = true; build(); });
  onCut(() => { if (seen) build(); });
  let w0 = innerWidth;
  onMeasure(() => { if (seen && innerWidth !== w0) build(); w0 = innerWidth; });

  box.addEventListener("pointerdown", (e) => {
    if (!pile || e.button) return;
    place();
    const s = pile.at(e.clientX - left, e.clientY - top, 4);
    if (!s) return;
    if (e.pointerType === "mouse") { e.preventDefault(); held = s; pile.grab(s, e.clientX - left, e.clientY - top); box.setPointerCapture(e.pointerId); }
    else { s.vy -= 520; s.w += (s.x > e.clientX - left ? 1 : -1) * 4; pile.wake(); }
    sleepy = false;
    wake();
  });
  box.addEventListener("pointermove", (e) => { if (held) { place(); held.hold.x = e.clientX - left; held.hold.y = Math.max(edge + 14, e.clientY - top); pile.wake(); sleepy = false; wake(); } });
  const let_go = () => { if (held) { held.hold = null; held = null; pile.wake(); sleepy = false; wake(); } };
  box.addEventListener("pointerup", let_go);
  box.addEventListener("pointercancel", let_go);
}

export function startSections() {
  card();
  price();
  const w = $("[data-wont]");
  once(w, 0.3, () => { w.dataset.seen = ""; });
  gap();
  floor();
  // At the end he sits on the code you point your phone at.
  const code = $("[data-scan]");
  sit("code", 1, () => {
    if (!code.offsetParent) return null;
    const r = code.getBoundingClientRect();
    return r.top > 84 && r.top + r.width * 0.6 < page.dockTop ? { x: r.left + r.width / 2, y: r.top + 2, s: 1.3, mood: "happy" } : null;
  });
  once($("#end"), 0.5, () => mood("wow", 1600));
}
