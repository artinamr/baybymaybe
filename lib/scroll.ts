"use client";

import { dev } from "./dev";
import { useSyncExternalStore } from "react";
import Lenis from "lenis";
import { filmS, CHAPTERS, FOOT_S, chapter, holds, inPage, jumpS, measureChapters, pageS, type ChapterId } from "./chapters";
import { bus, intro, pointer, scroll, type ChapterState } from "./stores";
import { computeLayout, invalidateTextMetrics, layout, type Layout } from "./layout";
import { easeInOutCubic, easeInOutQuart } from "./ease";

/**
 * SCROLL, POINTER, LAYOUT — the page's inputs (CONTRACTS §3 E5).
 *
 * Lenis eases the wheel; everything else reads `scroll.S` (screens). Section
 * heights are multiples of --vh, set from innerHeight and only refreshed when
 * the width changes or the height moves by more than 120px — so a mobile URL
 * bar sliding in and out never re-flows the film.
 */

let lenis: Lenis | null = null;
let vhPx = 9;
let lastW = 0;
let lastH = 0;
let sections: HTMLElement[] = [];
const frameHooks = new Set<(S: number) => void>();

export function getLenis(): Lenis | null {
  return lenis;
}

/** Run `cb` once per frame after the scroll store updates. Returns an unsubscribe. */
export function onScrollFrame(cb: (S: number) => void): () => void {
  frameHooks.add(cb);
  return () => frameHooks.delete(cb);
}

function px(n: number) {
  return `${Math.round(n * 100) / 100}px`;
}

/** Write the layout authority's numbers as CSS custom properties. */
function writeLayoutVars(L: Layout) {
  const s = document.documentElement.style;
  const h = L.hero;
  const vars: [string, number][] = [
    ["--g", L.G],
    ["--nav-h", L.navH],
    ["--pot-size", h.potSize],
    ["--pot-left", h.potLeft],
    ["--pot-width", h.potWidth],
    ["--pot-baseline", h.potBaseline],
    ["--pot-cap", h.potCapTop],
    ["--l1-size", h.l1Size],
    ["--l1-left", h.l1Left],
    ["--l1-cap", h.l1CapTop],
    ["--l2-size", h.l2Size],
    ["--l2-left", h.l2Left],
    ["--l2-indent", h.l2Indent],
    ["--l2-baseline", h.l2Baseline],
    ["--eyebrow-top", h.eyebrowTop],
    ["--band-top", h.bandTop],
    ["--cta-left", h.ctaLeft],
    ["--cta-right", h.ctaRight],
    ["--desc-width", h.descWidth],
    // The stone at rest, apex to culet (its door to the story sits on it).
    ["--stone-top", h.apexY * L.vh],
    ["--stone-bottom", h.culetY * L.vh],
  ];
  for (const [k, v] of vars) if (Number.isFinite(v)) s.setProperty(k, px(v));
  s.setProperty("--hero-axis", `${(h.axisX * 100).toFixed(3)}%`);
  measureDisplay(s);
  document.documentElement.dataset.layout = L.mode;
}

let metricsCtx: CanvasRenderingContext2D | null = null;

/**
 * The display face's real vertical metrics, as ratios of font-size:
 *   --dA / --dD   ascent / descent CSS uses to build the line box
 *   --dCap        cap height (ink top of "H")
 * so CSS can place a line by its BASELINE (or cap top) exactly where the
 * layout authority solved it, for any face — no magic offsets.
 */
function measureDisplay(s: CSSStyleDeclaration) {
  metricsCtx ??= document.createElement("canvas").getContext("2d");
  const ctx = metricsCtx;
  if (!ctx) return;
  const fam = getComputedStyle(document.documentElement).getPropertyValue("--font-inter").trim() || "Inter, system-ui, sans-serif";
  ctx.font = `500 100px ${fam}`;
  const m = ctx.measureText("H");
  const a = m.fontBoundingBoxAscent / 100;
  const d = m.fontBoundingBoxDescent / 100;
  const cap = m.actualBoundingBoxAscent / 100;
  if (a > 0 && d >= 0 && cap > 0) {
    s.setProperty("--dA", a.toFixed(4));
    s.setProperty("--dD", d.toFixed(4));
    s.setProperty("--dCap", cap.toFixed(4));
  }
}

function relayout(force = false) {
  const w = window.innerWidth;
  const h = window.innerHeight;
  if (force || w !== lastW || Math.abs(h - lastH) > 120 || lastH === 0) {
    lastW = w;
    lastH = h;
    vhPx = h / 100;
    document.documentElement.style.setProperty("--vh", px(vhPx));
    scroll.vw = w;
    scroll.vh = h;
    // Look-dev `?heroaxis=0.72`: stand the hero stone there (a fraction of the width).
    const ax = Number(new URLSearchParams(location.search).get("heroaxis") || NaN);
    layout.current = computeLayout(w, h, Number.isFinite(ax) ? ax : undefined);
    writeLayoutVars(layout.current);
    // `?debug=safe`: the solve, asserts and all, for look-dev scripts.
    if (location.search.includes("debug=safe")) (window as unknown as { __layout: Layout }).__layout = layout.current;
  }
  sections = Array.from(document.querySelectorAll<HTMLElement>("[data-chapter]"));
  measure();
}

/**
 * Page sections flow with their content: measure where every chapter really
 * sits, so the film's holds (and every page S0 after them) follow the page.
 */
function measure() {
  if (sections.length !== CHAPTERS.length) return;
  const y = window.scrollY;
  const vh = Math.max(1, vhPx * 100);
  const tops: number[] = [];
  const ends: number[] = [];
  for (const el of sections) {
    const r = el.getBoundingClientRect();
    tops.push((r.top + y) / vh);
    ends.push((r.bottom + y) / vh);
  }
  const foot = document.querySelector(".site-foot");
  measureChapters(tops, ends, foot ? (foot.getBoundingClientRect().top + y) / vh : Infinity);
  for (let i = 0; i < CHAPTERS.length; i++) scroll.chapters[i].S0 = CHAPTERS[i].S0;
}

/**
 * Mount once. Starts Lenis (native scroll under reduced motion), the pointer
 * store, layout + CSS vars, and the intro skip. Returns cleanup.
 */
export function initScroll(): () => void {
  const root = document.documentElement;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  root.toggleAttribute("data-reduced", reduced);

  relayout(true);
  if (!reduced) {
    lenis = new Lenis({ lerp: 0.085, wheelMultiplier: 0.9, smoothWheel: true, syncTouch: false, autoRaf: false });
  }

  const onResize = () => relayout();
  window.addEventListener("resize", onResize);
  const ro = new ResizeObserver(() => relayout());
  ro.observe(document.body);
  document.fonts?.ready.then(() => {
    invalidateTextMetrics();
    relayout(true);
  });

  const onMove = (e: PointerEvent) => {
    if (e.pointerType !== "mouse" && e.pointerType !== "pen") return;
    pointer.has = true;
    pointer.x = e.clientX;
    pointer.y = e.clientY;
    pointer.nx = (e.clientX / window.innerWidth) * 2 - 1;
    pointer.ny = -((e.clientY / window.innerHeight) * 2 - 1);
    pointer.moved = true;
    pointer.lastMove = performance.now();
  };
  window.addEventListener("pointermove", onMove, { passive: true });

  // Any wheel / touch before the intro finishes fast-forwards it; scroll is never blocked.
  const onEarly = () => {
    if (intro.state !== "done" && !intro.skipped) {
      intro.skipped = true;
      root.setAttribute("data-intro-skip", "");
    }
  };
  window.addEventListener("wheel", onEarly, { passive: true });
  window.addEventListener("touchstart", onEarly, { passive: true });
  window.addEventListener("keydown", onEarly);

  const inputs = ["wheel", "touchstart", "touchmove", "keydown", "pointerdown"] as const;
  inputs.forEach((t) => window.addEventListener(t, onUserInput, { passive: true }));

  // Tabbing into a film chapter whose words are still waiting for their frame
  // (the browser's scroll-into-view stops short of it): land on the chapter's
  // frame, as the nav does. Keyboard focus only — never a pointer's.
  const onFocus = (e: FocusEvent) => {
    const el = e.target as Element | null;
    const sec = el?.closest?.<HTMLElement>("section[data-chapter]");
    if (!sec || sec.dataset.state === "active" || !el?.matches(":focus-visible")) return;
    const c = CHAPTERS.find((d) => d.id === sec.dataset.chapter);
    if (c?.kind === "film") requestAnimationFrame(() => jumpToS(jumpS(c)));
  };
  document.addEventListener("focusin", onFocus);

  return () => {
    document.removeEventListener("focusin", onFocus);
    window.removeEventListener("resize", onResize);
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("wheel", onEarly);
    window.removeEventListener("touchstart", onEarly);
    window.removeEventListener("keydown", onEarly);
    inputs.forEach((t) => window.removeEventListener(t, onUserInput));
    ro.disconnect();
    lenis?.destroy();
    lenis = null;
  };
}

/* ------------------------------------------------------------------------ */
/* Auto-framing                                                              */
/* ------------------------------------------------------------------------ */

/**
 * The film's composed frames, in FILM time. When you stop scrolling between
 * two of them, the page glides on to one — the way igloo.inc finishes a move
 * for you: the hero · the statement over the stone · the wreckage lined up
 * whole · the tower from the floor · the well · its last frame · the vault ·
 * the vault turned to a star · the stone closed · let's talk · the film's end. The top of every page section (and of the
 * footer, the last rest) is one too, but never while you are reading one.
 * Chapter jumpF values sit on these — keep them in sync.
 */
const REST_FILM = [0, 1.62, 3.6, 4.7, 5.6, 5.94, 7.45, 8.14, 9.3, 10.4];
const restPts: number[] = [];

function anchors(): number[] {
  restPts.length = 0;
  for (const f of REST_FILM) restPts.push(pageS(f));
  for (const c of CHAPTERS) if (c.kind === "page") restPts.push(c.S0);
  // Where a run of page sections has gone and its scene is back.
  for (const h of holds) restPts.push(h.S1);
  restPts.push(Math.max(0, (document.documentElement.scrollHeight - window.innerHeight) / Math.max(1, scroll.vh)));
  // The footer is the page's last sheet: its top edge is the last rest, and
  // nothing inside it is one (autoFrame leaves a reader there alone).
  if (Number.isFinite(FOOT_S)) {
    for (let i = restPts.length - 1; i >= 0; i--) if (restPts[i] > FOOT_S) restPts.splice(i, 1);
    restPts.push(FOOT_S);
  }
  restPts.sort((a, b) => a - b);
  return restPts;
}

/** Nearest composed frame, biased toward the way you were travelling. */
function pickAnchor(S: number, dir: number): number {
  const pts = anchors();
  if (S <= pts[0]) return pts[0];
  if (S >= pts[pts.length - 1]) return pts[pts.length - 1];
  let prev = pts[0];
  let next = pts[pts.length - 1];
  for (const p of pts) {
    if (p <= S) prev = p;
    else {
      next = p;
      break;
    }
  }
  const f = (S - prev) / Math.max(1e-4, next - prev);
  if (dir > 0 && f > 0.2) return next;
  if (dir < 0 && f < 0.8) return prev;
  return f < 0.5 ? prev : next;
}

const frame = { lastInput: 0, lastMove: 0, lastS: 0, dir: 0, gliding: false };

/** Any hand on the scroll cancels a glide and restarts the idle clock. */
function onUserInput() {
  frame.lastInput = performance.now();
  frame.gliding = false;
}

function autoFrame(now: number) {
  const dS = scroll.S - frame.lastS;
  frame.lastS = scroll.S;
  if (Math.abs(dS) > 1e-4) {
    frame.lastMove = now;
    if (!frame.gliding) frame.dir = Math.sign(dS);
  }
  if (!lenis || dev.freeze || frame.gliding || intro.state !== "done") return;
  if (now - frame.lastInput < 900 || now - frame.lastMove < 200 || frame.lastInput === 0) return;
  // Reading a page section, or the footer: leave the page exactly where the
  // reader put it.
  if (inPage(scroll.S) || scroll.S >= FOOT_S - 0.01) return;
  const a = pickAnchor(scroll.S, frame.dir);
  const d = Math.abs(a - scroll.S);
  if (d < 0.012) return;
  frame.gliding = true;
  lenis.scrollTo(a * scroll.vh, {
    duration: Math.min(2.2, 0.9 + d * 1.1),
    easing: easeInOutCubic,
    force: true,
    lock: false,
    onComplete: () => {
      frame.gliding = false;
    },
  });
}

/** Reveal state of a chapter from its local s. */
function stateFor(i: number, s: number): ChapterState {
  const c = CHAPTERS[i];
  const end = c.leaveAt ?? (c.sticky ? c.holdEnd + 0.45 : c.S1 - c.S0 - 0.4);
  if (s < (c.revealAt ?? -0.35)) return "before";
  if (s > end) return "after";
  return "active";
}

/** Once per frame, after lenis.raf. */
export function updateScroll(time: number): void {
  if (lenis) lenis.raf(time);
  const y = lenis ? lenis.scroll : window.scrollY;
  scroll.y = y;
  scroll.S = y / Math.max(1, scroll.vh);
  scroll.v = lenis ? lenis.velocity : 0;
  scroll.cut = scroll.cutFrames > 0;
  if (scroll.cutFrames > 0) scroll.cutFrames--;

  let active = 0;
  for (let i = 0; i < CHAPTERS.length; i++) {
    const c = scroll.chapters[i];
    c.s = scroll.S - c.S0;
    const st = stateFor(i, c.s);
    const el = sections[i];
    // (No per-frame custom properties on sections: a changed custom property
    // restyles the whole subtree, every frame — the page sections are big.)
    if (el && (st !== c.state || el.dataset.state !== st)) el.dataset.state = st;
    c.state = st;
    if (scroll.S >= c.S0 - 0.5) active = i;
  }
  const scrolled = scroll.S > 0.15;
  if (scrolled !== document.documentElement.hasAttribute("data-scrolled")) {
    document.documentElement.toggleAttribute("data-scrolled", scrolled);
  }
  // The page is moving under the bar (a sheet is pushing the film's words up,
  // or leaving): the bar takes the site's frosted paper, so it stays readable.
  let reading = scroll.S > 0.2 && scroll.S < 1; // (the hero's own words, leaving)
  for (const h of holds) if (scroll.S > h.S0 + 0.04 && scroll.S < h.S1 - 0.07) reading = true;
  // …and on until the lens has passed the great black word behind the glass.
  const f = filmS(scroll.S);
  if (f > 5.93 && f < 6.6) reading = true;
  // …and over the footer, the page's last sheet.
  if (scroll.S > CHAPTERS[CHAPTERS.length - 1].S1 - 0.5) reading = true;
  if (reading !== document.documentElement.hasAttribute("data-reading")) {
    document.documentElement.toggleAttribute("data-reading", reading);
  }
  if (active !== scroll.active) {
    scroll.active = active;
    bus.emit("chapter", { id: CHAPTERS[active].id, index: active });
  }
  pointer.moved = false;
  autoFrame(time);
  frameHooks.forEach((cb) => cb(scroll.S));
}

/** Smooth-scroll to a global S (screens). */
export function scrollToS(S: number, durationSec?: number, easing?: (t: number) => number): void {
  const target = S * scroll.vh;
  const d = durationSec ?? Math.min(2.8, Math.max(1.2, 0.35 * Math.abs(S - scroll.S)));
  // A deliberate jump is its own glide: auto-framing stands off until it lands.
  frame.gliding = true;
  frame.lastInput = performance.now();
  if (lenis)
    lenis.scrollTo(target, {
      duration: d,
      easing: easing ?? easeInOutQuart,
      force: true,
      onComplete: () => {
        frame.gliding = false;
      },
    });
  else window.scrollTo({ top: target, behavior: document.documentElement.hasAttribute("data-reduced") ? "auto" : "smooth" });
}

/**
 * JUMP to a global S at once: a chosen destination never makes the reader
 * wait through a glide. The film cuts with it (scroll.cut): its clock, the
 * shards and the camera land on the new frame in the same frame.
 */
export function jumpToS(S: number): void {
  const target = Math.max(0, S * scroll.vh);
  frame.gliding = false;
  frame.lastInput = performance.now();
  if (lenis) lenis.scrollTo(target, { immediate: true, force: true });
  else window.scrollTo({ top: target, behavior: "auto" });
  scroll.cutFrames = 2;
}

export function scrollToChapter(id: ChapterId): void {
  jumpToS(jumpS(chapter(id)));
}

/** Jump so an element's top sits just under the nav (e.g. the audit form in the footer). */
export function jumpToEl(el: Element | null, gap = 0): void {
  if (!el) return;
  const nav = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--nav-h")) || 72;
  const y = el.getBoundingClientRect().top + (lenis ? lenis.scroll : window.scrollY) - nav - gap;
  jumpToS(y / Math.max(1, scroll.vh));
}

/** The audit form (top of the footer): every "free audit" action lands on it. */
export function jumpToAudit(): void {
  jumpToEl(document.getElementById("contact"));
}


function subscribe(cb: () => void) {
  return bus.on("chapter", cb);
}

/** The active chapter index (re-renders only when it changes). */
export function useActiveChapter(): number {
  return useSyncExternalStore(
    subscribe,
    () => scroll.active,
    () => 0
  );
}
