"use client";

import { useEffect, useRef } from "react";
import { PageSection, PageMarker } from "./Section";
import { DECISIONS, PAGES, STAGES, STAGE_ENDS } from "@/lib/content";
import { onScrollFrame } from "@/lib/scroll";
import { scroll } from "@/lib/stores";

/**
 * 05 · HOW WE WORK: fourteen days, counted by the scroll. One numeral as tall
 * as the page rolls like a counter from 1 to 14, and STOPS on the four days
 * the client decides something, when it turns indigo and says what is decided.
 * Beside it the stage that day belongs to (the methodology page's STAGES).
 * All five stages are in the page for a screen reader; phones and a page
 * without scripts show them as a plain list.
 */
const DAYS = 14;
/** [how far through the section, the day it shows]: level stretches are the stops. */
const KEYS: [number, number][] = [
  [0, 1],
  [0.05, 1],
  [0.17, 3],
  [0.29, 3],
  [0.42, 6],
  [0.54, 6],
  [0.71, 11],
  [0.83, 11],
  [0.95, 14],
  [1, 14],
];
const smooth = (t: number) => t * t * (3 - 2 * t);

function dayAt(p: number) {
  let i = 1;
  while (i < KEYS.length - 1 && KEYS[i][0] < p) i++;
  const [a, from] = KEYS[i - 1];
  const [b, to] = KEYS[i];
  return from + (to - from) * smooth(Math.max(0, Math.min(1, (p - a) / (b - a))));
}

export function Process() {
  const track = useRef<HTMLDivElement>(null);
  const tens = useRef<HTMLSpanElement>(null);
  const units = useRef<HTMLSpanElement>(null);
  const line = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const el = track.current;
    if (!el) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)");
    // The section's place on the page, measured only when the layout changes:
    // reading it back in the frame loop would force a layout on every frame.
    let top = 0;
    let run = 1;
    const measure = () => {
      top = el.getBoundingClientRect().top + window.scrollY;
      run = Math.max(1, el.offsetHeight - window.innerHeight);
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(document.body);
    let last = -1;
    const off = onScrollFrame(() => {
      const raw = dayAt(Math.max(0, Math.min(1, (scroll.y - top) / run)));
      const day = still.matches ? Math.round(raw) : raw;
      if (day === last) return;
      last = day;
      // Each figure rests on its number and rolls to the next, like a counter.
      const whole = Math.floor(day);
      const d = whole + smooth(smooth(day - whole));
      const ten = Math.max(0, Math.min(1, d - 9));
      if (units.current) units.current.style.transform = `translate3d(0, ${((-(d - 1) * 100) / DAYS).toFixed(3)}%, 0)`;
      if (tens.current) tens.current.style.transform = `translate3d(0, ${(-ten * 50).toFixed(3)}%, 0)`;
      if (line.current) line.current.style.transform = `scaleX(${((d - 1) / (DAYS - 1)).toFixed(4)})`;
      const near = Math.round(day);
      const stage = String(STAGE_ENDS.findIndex((end) => near <= end));
      if (el.dataset.stage !== stage) el.dataset.stage = stage;
      const stop = String(DECISIONS.some((x) => Math.abs(day - x.day) < 0.12));
      if (el.dataset.stop !== stop) el.dataset.stop = stop;
    });
    return () => {
      off();
      ro.disconnect();
    };
  }, []);

  return (
    <PageSection id="process" labelledBy="process-title">
      <header className="ps-head dy-head">
        <PageMarker of="process">How we work</PageMarker>
        <h2 id="process-title" className="ps-title" data-rv>
          From first call to launch.
        </h2>
        <p className="ps-lede" data-rv>
          Most websites go live in about fourteen days. Platforms and automation take longer: the quote after your audit
          says exactly how long, and that is the date we work to.
        </p>
      </header>
      <div className="dy" ref={track} data-stage="0" data-stop="false">
        <div className="dy-pin">
          <p className="dy-num" aria-hidden>
            <span className="dy-word">Day</span>
            <span className="dy-fig">
              <span ref={tens}>
                <b>0</b>
                <b>1</b>
              </span>
            </span>
            <span className="dy-fig">
              <span ref={units}>
                {Array.from({ length: DAYS }, (_, i) => (
                  <b key={i}>{(i + 1) % 10}</b>
                ))}
              </span>
            </span>
          </p>
          <ol className="dy-stages">
            {STAGES.map((s, i) => {
              const decide = DECISIONS.find((x) => x.day === STAGE_ENDS[i]);
              return (
                <li key={s.title} data-i={i}>
                  <p className="dy-when">{s.whenShort}</p>
                  <h3 className="dy-title">{s.title}</h3>
                  <p className="dy-body">{s.line}</p>
                  {decide ? <p className="dy-decide">{decide.label}</p> : null}
                </li>
              );
            })}
          </ol>
          <div className="dy-foot">
            <span className="dy-line" aria-hidden>
              <span ref={line} />
              {DECISIONS.map((x) => (
                <i key={x.day} style={{ left: `${((x.day - 1) / (DAYS - 1)) * 100}%` }} />
              ))}
            </span>
            <a className="text-link" href={PAGES.methodology}>
              Read the methodology <span aria-hidden>→</span>
            </a>
          </div>
        </div>
      </div>
    </PageSection>
  );
}
