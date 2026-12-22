"use client";

import { Fragment, useEffect, useRef, type CSSProperties } from "react";
import { Section, Marker, Line } from "./Section";
import { onScrollFrame } from "@/lib/scroll";
import { filmS } from "@/lib/chapters";
import { WHY_S } from "@/lib/beats";
import { PAGES } from "@/lib/content";

const CLAIMS = [
  {
    n: "01",
    title: "No hand-offs.",
    body: "The people you meet are the people who design it, build it and set up the automation. Nothing is lost between an agency, a freelancer and a plugin.",
  },
  {
    n: "02",
    title: "Nothing off the shelf.",
    body: "Every line is written for your business. No template a competitor can buy tomorrow, no page builder slowing it down.",
  },
  {
    n: "03",
    title: "Nothing rented.",
    body: "The code, the data and every account are in your name. No licence fees to us, and you can take it all elsewhere whenever you like.",
  },
];

/** The section's words. Rendered twice: in ink, and in paper where glass passes behind them. */
function Words({ inverted = false }: { inverted?: boolean }) {
  return (
    <>
      <div className="why-top">
        <Marker of="why">Why Nerodyn</Marker>
        <h2 id={inverted ? undefined : "why-title"} className="h2 why-h2">
          <Line i={0}>One team builds it.</Line> <Line i={1}>You own all of it.</Line>
        </h2>
      </div>
      <div className="why-claims rv-fade" style={{ "--i": 2 } as CSSProperties}>
        <div className="claim-index" aria-hidden>
          {CLAIMS.map((c, i) => (
            <span key={c.n} className="claim-tick mono" data-i={i}>
              {c.n}
            </span>
          ))}
          <span className="claim-bar">
            <span />
          </span>
        </div>
        <div className="claims">
          {CLAIMS.map((c, i) => (
            <article key={c.n} className="claim" data-i={i}>
              <h3 className="claim-title">
                {c.title.split(" ").map((w, k) => (
                  <Fragment key={k}>
                    <span className="claim-w" style={{ "--k": k } as CSSProperties}>
                      {w}
                    </span>{" "}
                  </Fragment>
                ))}
              </h3>
              <p className="claim-body">{c.body}</p>
            </article>
          ))}
        </div>
        {/* The paper copy is a picture of the words: no second link for the keyboard or a screen reader. */}
        {inverted ? (
          <span className="text-link why-more">
            How we&rsquo;re set up <span aria-hidden>→</span>
          </span>
        ) : (
          <a className="text-link why-more" href={PAGES.studio}>
            How we&rsquo;re set up <span aria-hidden>→</span>
          </a>
        )}
      </div>
    </>
  );
}

/**
 * 03 · WHY NERODYN. On the salt flat the falling spiral lands and builds ONE
 * colossal stone round the core — open, the camera inside it, round the
 * burning heart — and closes as the camera pulls out, the crown last. The
 * headline holds at the top; one claim at a time below. Where glass passes
 * behind the words they turn from ink to paper (the same inversion as the
 * statement — lib/project.ts clips the paper copy to every piece's silhouette).
 */
export function Why() {
  const ref = useRef<HTMLDivElement>(null);
  const inv = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let last = "";
    return onScrollFrame((pageS) => {
      // The claims follow the film (its clock holds under page sections).
      const S = filmS(pageS);
      const k = S < WHY_S[1] ? 0 : S < WHY_S[2] ? 1 : 2;
      const v = String(k);
      const p = Math.max(0, Math.min(1, (S - WHY_S[0]) / (WHY_S[3] - WHY_S[0]))).toFixed(4);
      // (Only when it moves: a custom property restyles the whole chapter.)
      const moved = p !== last;
      last = p;
      for (const el of [ref.current, inv.current]) {
        if (!el) continue;
        if (el.dataset.claim !== v) el.dataset.claim = v;
        if (moved) {
          const bar = el.querySelector<HTMLElement>(".claim-bar > span");
          if (bar) bar.style.transform = `scaleX(${p})`;
        }
      }
    });
  }, []);

  return (
    <Section id="why" labelledBy="why-title">
      <div className="why-sec" ref={ref} data-claim="0">
        <Words />
      </div>
      <div className="why-sec why-inv" ref={inv} data-claim="0" data-inv-why aria-hidden>
        <Words inverted />
      </div>
    </Section>
  );
}
