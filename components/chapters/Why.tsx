"use client";

import { Fragment, useEffect, useRef, type CSSProperties } from "react";
import { Section, Marker, Line } from "./Section";
import { onScrollFrame } from "@/lib/scroll";
import { filmS } from "@/lib/chapters";
import { scroll } from "@/lib/stores";
import { WHY_HUSH, WHY_S } from "@/lib/beats";
import { PAGES } from "@/lib/content";

const CLAIMS = [
  {
    n: "01",
    title: ["No", "hand-offs."],
    body: "The people you meet are the people who design it, build it and look after it. Ask a question and it goes to whoever did the work.",
  },
  {
    n: "02",
    title: ["Nothing off", "the shelf."],
    body: "No bought theme and no page builder. We design and write the site for your business, so it carries only what it needs.",
  },
  {
    n: "03",
    title: ["Nothing", "rented."],
    body: "The code, the data and every account are in your name. There are no licence fees to us, and any developer can take it over from us.",
  },
];

/** The section's words. Rendered twice: in ink, and in paper where glass passes behind them. */
function Words({ inverted = false }: { inverted?: boolean }) {
  return (
    <>
      <div className="why-top">
        <Marker of="why">Why Nerodyn</Marker>
        <h2 id={inverted ? undefined : "why-title"} className="why-h2">
          <Line i={0}>One team builds it.</Line> <Line i={1}>You own all of it.</Line>
        </h2>
      </div>
      <div className="claims rv-fade" style={{ "--i": 2 } as CSSProperties}>
        {CLAIMS.map((c, i) => (
          <article key={c.n} className="claim" data-i={i} data-pos={i ? "next" : "on"}>
            <h3 className="claim-title">
              {c.title.map((l, k) => (
                <Fragment key={l}>
                  <span className="claim-l">
                    <span style={{ "--k": k } as CSSProperties}>{l}</span>
                  </span>{" "}
                </Fragment>
              ))}
            </h3>
            <p className="claim-body">{c.body}</p>
          </article>
        ))}
      </div>
      <div className="why-foot rv-fade" style={{ "--i": 3 } as CSSProperties}>
        <span className="claim-index mono" aria-hidden>
          {CLAIMS.map((c, i) => (
            <span key={c.n} className="claim-tick" data-i={i} data-pos={i ? "next" : "on"}>
              {c.n}
            </span>
          ))}
        </span>
        {/* The paper copy is a picture of the words: no second link for the keyboard or a screen reader. */}
        {inverted ? (
          <span className="text-link why-more">
            How we’re set up <span aria-hidden>→</span>
          </span>
        ) : (
          <a className="text-link why-more" href={PAGES.studio}>
            How we’re set up <span aria-hidden>→</span>
          </a>
        )}
      </div>
    </>
  );
}

/**
 * 04 · WHY NERODYN. Inside the clear stone. The one black stone opens into five
 * as the lens comes through the facet, and they close to one: "No hand-offs."
 * The whole hall turns a quarter round it: "Nothing off the shelf." It opens
 * again and grows until it has filled the glass: "Nothing rented.", in ink on
 * the page beside the whole stone. Nothing is said while any of that moves
 * (WHY_HUSH). Where glass passes behind the words, they turn to paper
 * (lib/project.ts).
 */
export function Why() {
  const ref = useRef<HTMLDivElement>(null);
  const inv = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let last = "";
    return onScrollFrame((pageS) => {
      // The claims follow the film as it is on screen: it trails the scroll a
      // little, and the words come and go with the glass, not ahead of it.
      const S = Number.isNaN(scroll.film) ? filmS(pageS) : scroll.film;
      const k = S < WHY_S[1] ? 0 : S < WHY_S[2] ? 1 : 2;
      // The glass itself runs ahead of the camera: quiet as soon as it moves.
      const ahead = filmS(pageS) - 0.06;
      const hush = WHY_HUSH.some(([a, b]) => (S > a && S < b) || (ahead > a && ahead < b));
      const v = `${k}${hush}`;
      if (v === last) return;
      last = v;
      for (const el of [ref.current, inv.current]) {
        if (!el) continue;
        el.toggleAttribute("data-hush", hush);
        el.querySelectorAll<HTMLElement>("[data-i]").forEach((a) => {
          const i = Number(a.dataset.i);
          a.dataset.pos = i === k ? "on" : i < k ? "past" : "next";
        });
      }
    });
  }, []);

  return (
    <Section
      id="why"
      labelledBy="why-title"
      back={
        // The great word still stands behind the glass as the lens goes in to it (Build.tsx).
        <div className="glass-words" aria-hidden>
          <div className="glass-layer" data-glass-layer="why">
            <span className="glass-word">AI</span>
          </div>
        </div>
      }
    >
      <div className="why-sec" ref={ref}>
        <Words />
      </div>
      <div className="why-sec why-inv" ref={inv} data-inv-why aria-hidden>
        <Words inverted />
      </div>
    </Section>
  );
}
