import { CHAPTERS } from "@/content/story";
import { film } from "../store";
import { FILM_LEN, SPANS, chapterAt, entry, played } from "../timeline";
import type { Clock } from "./clock";
import { clamp01 } from "./ease";

/**
 * THE LINE ON THE BAR does what the page's scrollbar would (that one is out of sight, so that the picture reaches the
 * window's edge: story.css). Take hold of it anywhere, or of its head, and the film comes along; let go of it, and the
 * film settles as after any scroll (clock.ts, `hold`). A press on one of its points is still the way to that chapter.
 * For the keys, and for a screen reader, it is a slider (`.st-seek`): it says which chapter the film is in, and how far
 * it has got.
 */

/** So near its head (pixels) it is that which is taken hold of, and it doesn't move until the hand does. */
const NEAR = 14;
/** A press that strays no farther is still a press; and a finger's tap one that is lifted no farther above or below the line. */
const STRAYS = 4;
const BESIDE = 24;

const NAMES = SPANS.map((s) => CHAPTERS.find((c) => c.id === s.id)!.name);
const ENTRIES = SPANS.map((s) => entry(s.id));

/** A length of time as it is said ("1 minute 12 seconds"). */
export function said(ms: number): string {
  const s = Math.round(ms / 1000);
  const of = (n: number, what: string) => (n ? `${n} ${what}${n === 1 ? "" : "s"}` : "");
  return [of(Math.floor(s / 60), "minute"), of(s % 60, "second")].filter(Boolean).join(" ") || "0 seconds";
}
const ALL = said(played(FILM_LEN));
/** Where P is, as it is said: the chapter, and the time it plays to there. */
export const where = (P: number) => `${NAMES[chapterAt(P)]}, ${said(played(P))} of ${ALL}`;

type Press = { id: number; x: number; y: number; left: number; width: number; by: number; point: boolean; held: boolean };

export class Seek {
  /** Where the hand has it (P). */
  private at: number | null = null;
  private press: Press | null = null;
  private line = document.querySelector<HTMLElement>(".st-prog");
  private bar = document.querySelector<HTMLElement>(".st-hud");
  private slider = document.querySelector<HTMLInputElement>(".st-seek");
  private head = document.querySelector<HTMLElement>(".st-head");
  private label = document.querySelector<HTMLElement>(".st-head-l");
  /** When it was last let go of. */
  private left = -1e9;
  /** The head's place (P); what was last written of it, and said. */
  private x = 0;
  private drawn = -1;
  private second = -1;
  private name = -1;

  constructor(
    private clock: Clock,
    signal: AbortSignal
  ) {
    const { line, slider } = this;
    if (!line || !slider) return;
    const on = { signal };

    line.addEventListener(
      "pointerdown",
      (e) => {
        if (e.button || this.press?.held || !film.started) return;
        const { left, width } = line.getBoundingClientRect();
        const off = e.clientX - left - (film.P / FILM_LEN) * width;
        const point = e.target instanceof Element && !!e.target.closest("button");
        this.press = { id: e.pointerId, x: e.clientX, y: e.clientY, left, width, by: Math.abs(off) < NEAR ? off : 0, point, held: false };
        // (On a point it may be meant for that; and a finger may only be on its way up the page.)
        if (e.pointerType === "mouse" && !point) this.take(e.clientX);
      },
      on
    );
    const move = (e: PointerEvent) => {
      const p = this.press;
      if (p?.id !== e.pointerId) return;
      // (Let go of where nobody could hear it.)
      if (!e.buttons) end(e);
      else if (p.held || Math.abs(e.clientX - p.x) >= STRAYS) this.take(e.clientX);
    };
    const end = (e: PointerEvent) => {
      const p = this.press;
      // (A finger is held by what it came down on, until the line takes it over: a point losing it is not the end.)
      if (p?.id !== e.pointerId || (e.type === "lostpointercapture" && e.target !== line)) return;
      // (A finger's tap on the line.)
      if (!p.held && !p.point && e.type === "pointerup" && Math.abs(e.clientY - p.y) < BESIDE) this.take(e.clientX);
      this.press = null;
      if (!p.held) return;
      this.at = null;
      this.bar?.removeAttribute("data-held");
      clock.free();
      this.left = performance.now();
    };
    line.addEventListener("pointermove", move, on);
    line.addEventListener("lostpointercapture", end, on);
    // (Pressed on the line, and let go of anywhere.)
    for (const type of ["pointerup", "pointercancel"] as const) window.addEventListener(type, end, on);
    // (What was pulled along was not clicked. And the keys stay with the page.)
    line.addEventListener("click", (e) => performance.now() - this.left < 60 && e.stopPropagation(), { capture: true, signal });
    line.addEventListener("mousedown", (e) => e.preventDefault(), on);

    slider.addEventListener(
      "keydown",
      (e) => {
        if (e.ctrlKey || e.altKey || e.metaKey) return;
        const by = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
        const far = { PageUp: 1, PageDown: -1 }[e.key];
        if (!by && !far && e.key !== "Home" && e.key !== "End") return;
        e.preventDefault();
        e.stopPropagation();
        // (A key held down: on from there once it is all but there.)
        if (e.repeat && clock.sent) return;
        const P = clock.goal ?? film.P;
        if (by) clock.step(by > 0 ? 1 : -1);
        else if (far) this.to(far > 0 ? (ENTRIES.find((E) => E > P + 0.05) ?? FILM_LEN) : (ENTRIES.findLast((E) => E < P - 0.05) ?? 0));
        else this.to(e.key === "Home" ? 0 : FILM_LEN);
      },
      on
    );
    // (Moved by something that has no keys, as a screen reader on a phone does it.)
    slider.addEventListener("input", () => clock.step(Number(slider.value) < (clock.goal ?? film.P) ? -1 : 1), on);
  }

  private to(P: number) {
    this.clock.touched();
    this.clock.goto(P);
  }

  /** The hand has it at `x`. */
  private take(x: number) {
    const p = this.press!;
    const first = !p.held;
    if (first) {
      p.held = true;
      this.line!.setPointerCapture(p.id);
      this.bar?.setAttribute("data-held", "");
    }
    this.at = clamp01((x - p.by - p.left) / p.width) * FILM_LEN;
    this.clock.hold(this.at, first);
  }

  /** Once a frame: the film is at `P`. */
  update(P: number, dt: number) {
    const { head, label, slider, clock, at } = this;
    if (!head || !label || !slider) return;
    // The head: in the hand, or where that has sent the film; else with the film.
    this.x += ((at ?? (film.scrub ? film.P : P)) - this.x) * (at === null ? 1 - Math.exp(-dt / 0.06) : 1);
    if (Math.abs(this.x - this.drawn) > 0.002) {
      this.drawn = this.x;
      const share = clamp01(this.x / FILM_LEN) * 100;
      head.style.transform = `translate3d(${share.toFixed(3)}%, 0, 0)`;
      // (Its label stays over the line, at either end of it too.)
      label.style.translate = `${(-share).toFixed(1)}% 0`;
    }
    // What it says: where the film was sent, not every second of the way there. (And while it plays under somebody who
    // is on it, only when a new chapter begins: they are listening to something else.)
    const to = Math.min(FILM_LEN, Math.max(0, at ?? clock.goal ?? film.P));
    const name = chapterAt(to);
    const second = Math.round(played(to) / 1000);
    if (name === this.name && (second === this.second || (film.playing && document.activeElement === slider))) return;
    if (name !== this.name) label.textContent = NAMES[(this.name = name)];
    this.second = second;
    slider.value = to.toFixed(1);
    slider.setAttribute("aria-valuetext", where(to));
  }
}
