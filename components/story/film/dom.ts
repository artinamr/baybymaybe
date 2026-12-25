import { CHAPTERS, PARTS, type PartId } from "@/content/story";
import { CARDS, FACT_DELAY, FILM_LEN, SPANS, cardOn, chapterAt } from "../timeline";
import { film } from "../store";
import { nightAt } from "./script";
import type { World } from "./world";

/**
 * The page's live words and controls, written straight from the film's
 * frame (attributes and text only when they change: no React per frame).
 */
export class Dom {
  private cards: { el: HTMLElement; i: number; on: boolean; fact: boolean; has: boolean }[] = [];
  private shade: HTMLElement | null;
  private count: HTMLElement | null;
  private countN: HTMLElement | null;
  private countBy: Record<string, HTMLElement> = {};
  private yours: HTMLElement | null;
  private fill: HTMLElement | null;
  private ticks: HTMLElement[];
  private nowN: HTMLElement | null;
  private nowT: HTMLElement | null;
  private tip: HTMLElement | null;
  private tipN: HTMLElement | null;
  private tipL: HTMLElement | null;
  private drop: HTMLElement | null;
  private endSum: HTMLElement | null;
  private last: Record<string, string | number | boolean> = {};
  /** The part the tip is about (chosen when the pointer last moved). */
  private tipFor: PartId | null = null;
  private tipMove = 0;
  private tipX = 0;
  private tipY = 0;

  constructor() {
    const q = <T extends HTMLElement>(s: string) => document.querySelector<T>(s);
    CARDS.forEach((c, i) => {
      const el = q(`[data-card="${c.id}-${c.part}"]`);
      if (!el) return;
      const card = { el, i, on: false, fact: false, has: !!el.querySelector(".st-fact") };
      this.cards.push(card);
      // (Gone: only now may it go back to how it starts. Until then it leaves as it stood.)
      el.addEventListener("transitionend", (e) => {
        if (e.target !== el || e.propertyName !== "visibility" || card.on) return;
        el.removeAttribute("data-out");
        el.removeAttribute("data-fact");
        card.fact = false;
      });
    });
    this.shade = q(".st-cards");
    this.count = q(".st-count");
    this.countN = q(".st-count-n");
    document.querySelectorAll<HTMLElement>(".st-count-by li").forEach((li) => {
      const b = li.querySelector("b");
      if (b && li.dataset.leak) this.countBy[li.dataset.leak] = b as HTMLElement;
    });
    this.yours = q(".st-count-yours");
    this.fill = q(".st-prog-fill");
    this.ticks = Array.from(document.querySelectorAll<HTMLElement>(".st-ticks li"));
    this.nowN = q(".st-now-n");
    this.nowT = q(".st-now-t");
    this.tip = q(".st-tip");
    this.tipN = q(".st-tip-n");
    this.tipL = q(".st-tip-l");
    this.drop = q(".st-drop");
    this.endSum = q(".st-end-sum");
  }

  private set(key: string, v: string | number | boolean, fn: () => void) {
    if (this.last[key] === v) return;
    this.last[key] = v;
    fn();
  }

  /** Returns true when a title has just landed (the score gives it a thump). */
  update(P: number, w: World, pointer: { cx: number; cy: number; has: boolean; moved: number }): boolean {
    // The words.
    let words = false;
    let landed = false;
    for (const c of this.cards) {
      const card = CARDS[c.i];
      const on = cardOn(card, P);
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
      if (on) words = true;
    }
    this.set("shade", words, () => this.shade?.style.setProperty("--shade", words ? "1" : "0"));

    // The counter: the film's own customers.
    const sim = w.sim;
    const lost = sim.lost.website + sim.lost.inbox + sim.lost.admin + sim.lost.followup;
    const mode = P >= 16.88 ? "kept" : "lost";
    const show = (P > 3.16 && P < 15.2) || (P > 18.56 && P < 27.8);
    const full = (P > 13.9 && P < 15.2) || (P > 26.9 && P < 27.8);
    this.set("cmode", mode, () => this.count?.setAttribute("data-mode", mode));
    this.set("cshow", show, () => this.count?.toggleAttribute("data-show", show));
    this.set("cfull", full && mode === "lost", () => this.count?.toggleAttribute("data-full", full && mode === "lost"));
    const kept = sim.kept;
    const n = mode === "lost" ? lost : kept;
    this.set("cn", n, () => {
      if (this.countN) this.countN.textContent = String(n);
    });
    for (const k of ["website", "inbox", "admin", "followup"] as const) {
      const v = sim.lost[k];
      this.set(`by-${k}`, v, () => {
        if (this.countBy[k]) this.countBy[k].textContent = String(v);
      });
    }
    const yours =
      sim.yoursIn > 0
        ? mode === "lost"
          ? `Yours: ${sim.yoursIn} dropped in, ${sim.yoursLost} lost`
          : `Yours: ${sim.yoursIn} dropped in, ${sim.yoursKept} came back`
        : "";
    this.set("yours", yours, () => {
      if (this.yours) this.yours.textContent = yours;
    });
    film.lost = { ...sim.lost };
    film.kept = kept;
    if (P > 27.9) {
      const sum =
        lost > 0
          ? `In the film, while you watched: ${lost} customers lost the old way${kept > 0 ? `, ${kept} kept the new way` : ""}.`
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
    const canDrop = P < 14.9 || (P > 18.0 && P < 27.6);
    this.set("drop", canDrop, () => this.drop?.toggleAttribute("data-hidden", !canDrop));
    const paper = P > FILM_LEN - 0.8;
    // (The controls bow out before the page's last sheet comes up over them.)
    const last = P > FILM_LEN - 1.2;
    this.set("last", last, () => document.documentElement.toggleAttribute("data-st-last", last));
    this.set("paper", paper, () => document.documentElement.toggleAttribute("data-st-paper", paper));

    // The new half is daylight: the words and controls turn to ink (and back to paper for its one night).
    const light = P > 16.82 && nightAt(P) < 0.5;
    this.set("light", light, () => document.documentElement.toggleAttribute("data-st-light", light));
    // (At the turn the day reaches the floor first, and with it the controls along the bottom.)
    const low = P > 16.56 && nightAt(P) < 0.5;
    this.set("low", low, () => document.documentElement.toggleAttribute("data-st-low", low));

    // Hover a part: what it is in your business. Only the part you moved
    // onto, kept while you stay on it: parts the film slides under a resting
    // pointer (while you read, or scroll) don't pop up over the words.
    const under = pointer.has && P < 27.9 && !(P > 14.95 && P < 18.0) ? (w.hover as PartId | null) : null;
    if (pointer.moved !== this.tipMove) {
      this.tipMove = pointer.moved;
      this.tipFor = under;
    } else if (under !== this.tipFor) this.tipFor = null;
    const id = this.tipFor;
    this.set("tip", id ?? "", () => {
      if (!this.tip) return;
      if (id && PARTS[id]) {
        if (this.tipN) this.tipN.textContent = PARTS[id].name;
        if (this.tipL) this.tipL.textContent = PARTS[id].line;
      }
      this.tip.toggleAttribute("data-on", !!id);
      document.documentElement.toggleAttribute("data-st-hover", !!id);
    });
    if (id) {
      this.tipX += (pointer.cx + 18 - this.tipX) * 0.35;
      this.tipY += (pointer.cy + 20 - this.tipY) * 0.35;
      if (this.tip) this.tip.style.transform = `translate3d(${this.tipX.toFixed(1)}px, ${this.tipY.toFixed(1)}px, 0)`;
    } else {
      this.tipX = pointer.cx + 18;
      this.tipY = pointer.cy + 20;
    }
    return landed;
  }
}
