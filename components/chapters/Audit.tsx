"use client";

import { useEffect, useRef, useSyncExternalStore, type CSSProperties, type FormEvent } from "react";
import { Section, Marker } from "./Section";
import { jumpToAudit } from "@/lib/scroll";
import { CONTACT } from "@/lib/content";
import { onYours, setLine, setSite, yours } from "@/lib/yours";

const LINE = "Let’s talk.";

/**
 * 06 · LET'S TALK. The film's end card: the line stands on the floor, as large
 * as the frame, and as it arrives the stone in front of it clears to cut glass
 * and the letters bend through it (lib/yours.ts, lib/crystal.ts). Under it, one
 * sentence and the one thing an audit needs: their website. What they type
 * goes with them into the form, which opens the footer.
 */
export function Audit() {
  const line = useRef<HTMLSpanElement>(null);
  const site = useSyncExternalStore(
    onYours,
    () => yours.site,
    () => ""
  );

  // Where the line is and how large, for the glass: it reads the same letters.
  useEffect(() => {
    const el = line.current;
    if (!el) return;
    const measure = () => {
      const w = el.offsetWidth;
      const box = el.closest<HTMLElement>(".back");
      if (w && box) setLine(parseFloat(getComputedStyle(el).fontSize), w, (box.clientWidth - w) / 2);
    };
    measure();
    let live = true;
    document.fonts?.ready.then(() => live && measure());
    window.addEventListener("resize", measure);
    return () => {
      live = false;
      window.removeEventListener("resize", measure);
    };
  }, []);

  const go = (e: FormEvent) => {
    e.preventDefault();
    jumpToAudit();
  };

  return (
    <Section
      id="audit"
      labelledBy="mark-title"
      back={
        <div className="mark-display">
          <h2 id="mark-title" className="mark-line rv-fade" style={{ "--i": 0 } as CSSProperties}>
            <span ref={line} data-yours className="mark-type">
              {LINE}
            </span>
          </h2>
          <span className="mark-line mark-floor rv-fade" style={{ "--i": 1 } as CSSProperties} aria-hidden>
            <span className="mark-type">{LINE}</span>
          </span>
        </div>
      }
    >
      <div className="mark-front">
        <div className="mark-head">
          <Marker of="audit">Start with a free audit</Marker>
        </div>
        <div className="mark-foot rv-fade" style={{ "--i": 3 } as CSSProperties}>
          <p className="mark-body">
            Send us your website. Within two days you get a straight answer: what is working, what is costing you
            enquiries, and what we would build instead.
          </p>
          <div className="mark-ctas">
            <form className="mark-ask" onSubmit={go} noValidate>
              <input
                className="mark-site"
                aria-label="Your website"
                value={site}
                placeholder="yourbusiness.co.nz"
                inputMode="url"
                autoComplete="url"
                autoCapitalize="none"
                autoCorrect="off"
                spellCheck={false}
                enterKeyHint="go"
                onChange={(e) => setSite(e.currentTarget.value)}
              />
              <button type="submit" className="pill btn-shine">
                <span>Get my free audit</span>
                <span className="pill-arrow" aria-hidden>
                  <span>→</span>
                  <span>→</span>
                </span>
              </button>
            </form>
            <p className="mark-or">
              No website yet? Leave it empty, or write to{" "}
              <a className="mark-mail" href={`mailto:${CONTACT.email}`}>
                {CONTACT.email}
              </a>
            </p>
          </div>
        </div>
      </div>
    </Section>
  );
}
