import { bars } from "../bars";
import { CHAPTERS, PARTS, type PartId } from "@/content/story";
import { CARDS, FACT_DELAY, FILM_LEN, GROUND, SPANS, cardOn, chapterAt, lightAt } from "../timeline";
import { film } from "../store";
import { B } from "./script";
import type { Tally } from "./tally";

/** A label comes up once the pointer has rested on a part for so long (ms): whoever only carries the light about meets none. */
const RESTS_ON = 380;

/**
 * The page's live words and controls, written straight from the film's
 * frame (attributes and text only when they change: no React per frame).
 */
export class Dom {
  private cards: { el: HTMLElement; i: number; on: boolean; fact: boolean; has: boolean }[] = [];
  private ground: HTMLElement | null;
  private count: HTMLElement | null;
  private countN: HTMLElement | null;
  private countBy: Record<string, HTMLElement> = {};
  private fill: HTMLElement | null;
  private ticks: HTMLElement[];
  private nowN: HTMLElement | null;
  private nowT: HTMLElement | null;
  private tip: HTMLElement | null;
  private tipN: HTMLElement | null;
  private tipL: HTMLElement | null;
  private endSum: HTMLElement | null;
  private last: Record<string, string | number | boolean> = {};
  /** The part the tip is about; and the one it will be about, if the pointer stays there (chosen when it last moved). */
  private tipFor: PartId | null = null;
  private tipNext: PartId | null = null;
  private tipMove = 0;
  private tipX = 0;
  private tipY = 0;
  private tipOn = false;
  /** How large it is, with what it says now. */
  private tipW = 0;
  private tipH = 0;

  constructor(signal: AbortSignal) {
    const q = <T extends HTMLElement>(s: string) => document.querySelector<T>(s);
    CARDS.forEach((c, i) => {
      const el = q(`[data-card="${c.id}-${c.part}"]`);
      if (!el) return;
      // (As it stands: made anew in the middle of the film, the words that are on the picture are still there.)
      const card = { el, i, on: el.hasAttribute("data-on"), fact: el.hasAttribute("data-fact"), has: !!el.querySelector(".st-fact") };
      this.cards.push(card);
      // (Gone: only now may it go back to how it starts. Until then it leaves as it stood.)
      el.addEventListener("transitionend", (e) => {
        if (e.target !== el || e.propertyName !== "visibility" || card.on) return;
        el.removeAttribute("data-out");
        el.removeAttribute("data-fact");
        card.fact = false;
      }, { signal });
    });
    this.ground = q(".st-ground");
    this.count = q(".st-count");
    this.countN = q(".st-count-n");
    document.querySelectorAll<HTMLElement>(".st-count-by li").forEach((li) => {
      const b = li.querySelector("b");
      if (b && li.dataset.leak) this.countBy[li.dataset.leak] = b as HTMLElement;
    });
    this.fill = q(".st-prog-fill");
    this.ticks = Array.from(document.querySelectorAll<HTMLElement>(".st-ticks li"));
    this.nowN = q(".st-now-n");
    this.nowT = q(".st-now-t");
    this.tip = q(".st-tip");
    this.tipN = q(".st-tip-n");
    this.tipL = q(".st-tip-l");
    this.endSum = q(".st-end-sum");
  }

  /** The film is put away, and nothing of it stays on the page: that is paper and ink then. (`anew`: it is only made once more. Its words wait for it.) */
  clear(anew: boolean) {
    this.tip?.removeAttribute("data-on");
    if (anew) return;
    for (const c of this.cards) for (const a of ["data-on", "data-out", "data-fact"]) c.el.removeAttribute(a);
    // (Given up behind somebody who reads: whether it is paper their bar stands on is the page's to say, and nothing of that has changed.)
    for (const a of ["light", "dusk", "last", "paper"]) if (a !== "paper" || !film.reading) document.documentElement.removeAttribute(`data-st-${a}`);
    bars();
    for (const a of ["show", "full"]) this.count?.removeAttribute(`data-${a}`);
  }

  /** There are words on the picture, at its upper left (on an upright screen they stand under it). */
  get words(): boolean {
    return !this.sheet.matches && !!this.last.ground && !this.last.at;
  }
  private sheet = matchMedia("(max-width: 760px) and (max-aspect-ratio: 5/4), (max-aspect-ratio: 4/5)");

  /** The label of a part of the picture is open, or one on the bar for somebody at the keys. */
  get reading(): boolean {
    return !!this.tipNext || !!document.activeElement?.matches(".st-prog :focus-visible");
  }
  /** The pointer is on the words themselves: whoever reads them, or lets it rest there, wants no label over them. */
  private onWords(p: { cx: number; cy: number }): boolean {
    const el = this.cards.find((c) => c.on)?.el;
    if (!el) return false;
    if (this.box?.el !== el || this.box.vw !== film.vw || this.box.wh !== film.wh) this.box = { el, vw: film.vw, wh: film.wh, r: el.getBoundingClientRect() };
    const { r } = this.box;
    return p.cx > r.left - 16 && p.cx < r.right + 16 && p.cy > r.top - 16 && p.cy < r.bottom + 24;
  }
  private box: { el: HTMLElement; vw: number; wh: number; r: DOMRect } | null = null;

  private set(key: string, v: string | number | boolean, fn: () => void) {
    if (this.last[key] === v) return;
    this.last[key] = v;
    fn();
  }

  /** Returns true when a title has just landed (the score gives it a thump). `racing`: nobody could read a word of it. */
  update(P: number, tally: Tally, pointer: { cx: number; cy: number; has: boolean; moved: number }, racing = false): boolean {
    // The words, and the ground they stand on.
    let up: (typeof CARDS)[number] | null = null;
    let landed = false;
    for (const c of this.cards) {
      const card = CARDS[c.i];
      const on = !racing && cardOn(card, P);
      if (on !== c.on) {
        c.on = on;
        c.el.toggleAttribute("data-on", on);
        if (on) landed = true;
        else c.el.setAttribute("data-out", "");
      }
      const fact = c.has && P >= card.in + FACT_DELAY;
      if (on && fact !== c.fact) {
        c.fact = fact;
        c.el.toggleAttribute("data-fact", fact);
      }
      if (on) up = card;
    }
    const strong = up ? (up.ground ?? GROUND) : 0;
    this.set("ground", strong, () => this.ground?.style.setProperty("--shade", String(strong)));
    // (Where it stands it stays, until the next words come.)
    if (up) {
      const at = up.at ?? "";
      this.set("at", at, () => this.ground?.setAttribute("data-at", at));
    }

    // The counter: the film's own customers.
    const by = tally.lost;
    const lost = by.website + by.inbox + by.admin + by.followup;
    const mode = P >= B.day ? "kept" : "lost";
    const show = (P > 3.44 && P < B.handsOff) || (P > 18.56 && P < 27.2);
    const full = P > 13.8 && P < B.handsOff;
    this.set("cmode", mode, () => this.count?.setAttribute("data-mode", mode));
    this.set("cshow", show, () => this.count?.toggleAttribute("data-show", show));
    this.set("cfull", full, () => this.count?.toggleAttribute("data-full", full));
    const kept = tally.kept;
    const n = mode === "lost" ? lost : kept;
    this.set("cn", n, () => {
      if (this.countN) this.countN.textContent = String(n);
    });
    for (const k of ["website", "inbox", "admin", "followup"] as const) {
      const v = by[k];
      this.set(`by-${k}`, v, () => {
        if (this.countBy[k]) this.countBy[k].textContent = String(v);
        this.countBy[k]?.parentElement?.toggleAttribute("data-none", !v);
      });
    }
    film.lost = by;
    film.kept = kept;
    if (P > 27.9) {
      const sum =
        lost > 0
          ? `In this film: ${lost} customers lost the old way${kept > 0 ? `, ${kept} kept the new way` : ""}.`
          : "";
      this.set("sum", sum, () => {
        if (this.endSum) this.endSum.textContent = sum;
      });
    }

    // Progress and where we are.
    const prog = Math.min(1, P / FILM_LEN);
    this.set("prog", Math.round(prog * 1000), () => {
      if (this.fill) this.fill.style.transform = `scaleX(${prog.toFixed(3)})`;
    });
    const ci = chapterAt(P);
    this.set("chapter", ci, () => {
      const ch = CHAPTERS.find((c) => c.id === SPANS[ci].id)!;
      const m = ch.kicker?.match(/^(\d\d)\s/);
      if (this.nowN) this.nowN.textContent = m ? m[1] : "";
      if (this.nowT) this.nowT.textContent = ch.name;
      this.ticks.forEach((li, k) => li.toggleAttribute("data-past", k <= ci));
    });
    // The page's last words lie over the film's last picture, unseen, until its paper is all but whole.
    const paper = tally.paper > 0.9 || P > FILM_LEN - 0.05;
    // (The controls bow out before them: nothing but the evening is left to look at.)
    const last = P > FILM_LEN - 1.2;
    this.set("last", last, () => document.documentElement.toggleAttribute("data-st-last", last));
    this.set("paper", paper, () => document.documentElement.toggleAttribute("data-st-paper", paper));

    // The new half is daylight: the words and controls turn to ink (and back to paper for its one night).
    const light = lightAt(P);
    this.set("light", light, () => document.documentElement.toggleAttribute("data-st-light", light));
    // (The last evening's dark is another than the night's: changed over in the middle of the day, unseen.)
    const dusk = P > 24;
    this.set("dusk", dusk, () => document.documentElement.toggleAttribute("data-st-dusk", dusk));
    // (And a phone's browser paints its own bars to match.)
    this.set("bars", `${paper}${light}${dusk}`, bars);

    // Hover a part: what it is in your business. Only the part you moved
    // onto, kept while you stay on it: parts the film slides under a resting
    // pointer (while you read, or scroll) don't pop up over the words, nor
    // does what it only passes on its way.
    const under = pointer.has && P < 27.9 && !(P > B.handsOff && P < B.laid) ? tally.hover : null;
    if (pointer.moved !== this.tipMove) {
      this.tipMove = pointer.moved;
      this.tipNext = under && !this.onWords(pointer) ? under : null;
    } else if (under !== this.tipNext) this.tipNext = null;
    if (this.tipNext !== this.tipFor) this.tipFor = this.tipNext && performance.now() - pointer.moved > RESTS_ON ? this.tipNext : null;
    const id = this.tipFor;
    this.set("tip", id ?? "", () => {
      if (!this.tip) return;
      if (id && PARTS[id]) {
        if (this.tipN) this.tipN.textContent = PARTS[id].name;
        if (this.tipL) this.tipL.textContent = PARTS[id].line;
        this.tipW = this.tip.offsetWidth;
        this.tipH = this.tip.offsetHeight;
      }
      this.tip.toggleAttribute("data-on", !!id);
    });
    if (id && this.tip) {
      // (Beside the pointer, on the side that has the room for it: inside the window, and clear of the bar.)
      const { cx, cy } = pointer;
      const x = cx + 18 + this.tipW > film.vw - 14 ? cx - 14 - this.tipW : cx + 18;
      const y = cy + 20 + this.tipH > film.wh - 84 ? cy - 14 - this.tipH : cy + 20;
      const k = this.tipOn ? 0.35 : 1;
      this.tipX += (x - this.tipX) * k;
      this.tipY += (y - this.tipY) * k;
      this.tip.style.transform = `translate3d(${this.tipX.toFixed(1)}px, ${this.tipY.toFixed(1)}px, 0)`;
    }
    this.tipOn = !!id;
    return landed;
  }
}
