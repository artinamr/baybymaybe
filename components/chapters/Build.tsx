"use client";

import { useEffect, useRef, type CSSProperties } from "react";
import { Section, Marker } from "./Section";
import { onScrollFrame } from "@/lib/scroll";
import { filmS } from "@/lib/chapters";
import { scroll } from "@/lib/stores";
import { DISCIPLINE_OUT, DISCIPLINE_S } from "@/lib/beats";
import { DELIVERABLES, PAGES } from "@/lib/content";

const DISCIPLINES = [
  {
    key: "web",
    word: "Websites",
    name: "Websites",
    title: "Built to bring in enquiries.",
    body: "We plan every page around what your customers came to find out, then make it easy to call, book or ask.",
    list: DELIVERABLES.websites,
    href: PAGES.service("websites"),
    more: "Explore websites",
  },
  {
    key: "plat",
    word: "Platforms",
    name: "Platforms",
    title: "The whole job in one place.",
    body: "Quotes, bookings, payments and files in one system your team and your clients log in to. Nobody types the same details twice.",
    list: DELIVERABLES.platforms,
    href: PAGES.service("platforms"),
    more: "Explore platforms",
  },
  {
    key: "ai",
    word: "AI",
    name: "AI automation",
    title: "Routine admin, drafted for you.",
    body: "It takes the first pass at the repetitive work. A person on your team approves anything that matters before it goes out.",
    list: DELIVERABLES.ai,
    href: PAGES.service("ai-automation"),
    more: "Explore AI automation",
  },
];

/** A discipline's word, set as large as its frame allows. Its letters rise one after another. */
function Word({ word }: { word: string }) {
  return (
    <>
      {word.split("").map((c, k) => (
        <span key={k} className="dw-l" style={{ "--k": k } as CSSProperties}>
          {c}
        </span>
      ))}
    </>
  );
}

/**
 * 02 · WHAT WE BUILD. The wreckage lines up into a whole stone from the one
 * place it can (websites), is cut into plates that build a tower (platforms),
 * and, closed again, draws in on itself and leaves clear glass, one small black
 * stone alive inside it (AI automation).
 *
 * Each discipline is one enormous word placed for its own frame: across it, up
 * the side of the tower, behind the glass. The first two are set twice, in ink
 * and in paper, the paper copy clipped to the glass that passes behind it; the
 * third stands under the canvas, in the room, and the glass bends it
 * (lib/project.ts, lib/wordPlane.ts). The small copy always stands on clear
 * paper. Only the discipline on screen takes the keyboard's focus.
 */
export function Build() {
  const ref = useRef<HTMLDivElement>(null);
  const back = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let last = -1;
    return onScrollFrame((pageS) => {
      const el = ref.current;
      if (!el) return;
      // The disciplines follow the film as it is on screen: it trails the scroll
      // a little, and the words come and go with the glass, not ahead of it.
      const S = Number.isNaN(scroll.film) ? filmS(pageS) : scroll.film;
      const d = S < DISCIPLINE_S[1] ? 0 : S < DISCIPLINE_S[2] ? 1 : 2;
      const out = S > DISCIPLINE_OUT[d];
      const v = d + (out ? 0.5 : 0);
      if (v === last) return;
      last = v;
      el.dataset.disc = String(d);
      for (const root of [el, back.current])
        root?.querySelectorAll<HTMLElement>("[data-i]").forEach((a) => {
          const i = Number(a.dataset.i);
          a.dataset.pos = i === d && !out ? "on" : i <= d ? "past" : "next";
        });
      el.querySelectorAll<HTMLAnchorElement>(".disc-more").forEach((a, i) => (a.tabIndex = i === d && !out ? 0 : -1));
    });
  }, []);

  return (
    <Section
      id="build"
      labelledBy="build-title"
      back={
        <div className="glass-words" ref={back} aria-hidden>
          <div className="glass-layer" data-glass-layer="build">
            <div className="disc" data-i={2} data-pos="next">
              <span className="glass-word" data-glass-word="AI">
                <Word word="AI" />
              </span>
            </div>
          </div>
        </div>
      }
    >
      <div className="build" ref={ref} data-disc="0">
        <Marker of="build" as="h2">
          <span id="build-title">What we build</span>
        </Marker>
        {DISCIPLINES.map((d, i) => (
          <article key={d.key} className={`disc disc-${d.key}`} data-i={i} data-pos={i ? "next" : "on"}>
            <h3 className="disc-word">
              <span className="sr-only">{d.name}</span>
              {d.key === "ai" ? null : (
                <span aria-hidden>
                  <Word word={d.word} />
                </span>
              )}
            </h3>
            <div className="disc-copy">
              <div className="disc-say">
                <p className="disc-title" style={{ "--k": 0 } as CSSProperties}>
                  {d.title}
                </p>
                <p className="disc-body" style={{ "--k": 1 } as CSSProperties}>
                  {d.body}
                </p>
              </div>
              <div className="disc-get">
                <ul className="disc-list">
                  {d.list.map((item, k) => (
                    <li key={item} style={{ "--k": k + 2 } as CSSProperties}>
                      {item}
                    </li>
                  ))}
                </ul>
                <a className="text-link disc-more" style={{ "--k": 6 } as CSSProperties} href={d.href} tabIndex={i === 0 ? 0 : -1}>
                  {d.more} <span aria-hidden>→</span>
                </a>
              </div>
            </div>
          </article>
        ))}
        <div className="build-inv" data-inv-build aria-hidden>
          {DISCIPLINES.slice(0, 2).map((d, i) => (
            <div key={d.key} className={`disc disc-${d.key}`} data-i={i} data-pos={i ? "next" : "on"}>
              <div className="disc-word">
                <span>
                  <Word word={d.word} />
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </Section>
  );
}
