"use client";

import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore, type CSSProperties } from "react";
import { Section, Marker } from "./Section";
import { Pill } from "@/components/chrome/Pills";
import { jumpToAudit } from "@/lib/scroll";
import { CONTACT } from "@/lib/content";
import { NAME_MAX, onYours, setYours, yours } from "@/lib/yours";

const EMPTY = "Your name here";
const useIso = typeof window === "undefined" ? useEffect : useLayoutEffect;

/** The width of `text` in the display face, for one pixel of its size. */
let ruler: CanvasRenderingContext2D | null = null;
function widthOf(text: string, el: HTMLElement): number {
  ruler ??= document.createElement("canvas").getContext("2d");
  if (!ruler) return text.length * 0.55;
  const cs = getComputedStyle(el);
  ruler.font = `${cs.fontWeight} 200px ${cs.fontFamily}`;
  // (The tracking is the class's, in em: .yours-type.)
  return ruler.measureText(text).width / 200 + TRACK * text.length;
}
const TRACK = -0.05;

/**
 * 06 · LET'S TALK. The film's end card is the visitor's: one enormous field
 * standing on the floor behind the stone, "Your name here". As they type, the
 * black draws in, the stone is clear cut glass, and their own name bends
 * through it (lib/yours.ts, lib/crystal.ts). It stays in this browser; the
 * button carries it into the form. Left alone, it is the page's last line and
 * the way on.
 */
export function Audit() {
  const field = useRef<HTMLInputElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const name = useSyncExternalStore(
    onYours,
    () => yours.name,
    () => ""
  );
  const [size, setSize] = useState(0);
  const shown = name || EMPTY;

  // A link can carry a name: nerodyn.com/?for=Your+Business.
  useEffect(() => {
    const q = new URLSearchParams(window.location.search).get("for");
    if (q && !yours.name) setYours(q);
  }, []);

  // One line, as large as the frame allows.
  useIso(() => {
    const el = field.current;
    const box = stage.current;
    if (!el || !box) return;
    const fit = () => {
      const W = box.clientWidth;
      const H = box.clientHeight;
      if (!W || !H) return;
      const u = widthOf(shown, el);
      const side = parseFloat(getComputedStyle(box).paddingLeft) || 0;
      const s = Math.min(H * 0.34, W * 0.23, (W - 2 * side) / Math.max(0.5, u + 0.06));
      setSize(s);
      yours.size = s;
      yours.width = widthOf(yours.name || EMPTY, el) * s;
      yours.left = (W - yours.width) / 2;
      setYours(yours.name);
    };
    fit();
    let live = true;
    document.fonts?.ready.then(() => live && fit());
    window.addEventListener("resize", fit);
    return () => {
      live = false;
      window.removeEventListener("resize", fit);
    };
  }, [shown]);

  const forWhom = name.trim();
  return (
    <Section
      id="audit"
      labelledBy="mark-title"
      back={
        <div className="mark-display yours" ref={stage} style={size ? ({ "--ys": `${size.toFixed(2)}px` } as CSSProperties) : undefined} data-typed={forWhom ? "" : undefined}>
          <h2 id="mark-title" className="sr-only">
            Let’s talk
          </h2>
          <div className="yours-line rv-fade" style={{ "--i": 0 } as CSSProperties}>
            <input
              ref={field}
              data-yours
              className="yours-type"
              aria-label="Your business name"
              value={name}
              maxLength={NAME_MAX}
              placeholder={EMPTY}
              autoComplete="organization"
              autoCapitalize="words"
              autoCorrect="off"
              spellCheck={false}
              enterKeyHint="go"
              onChange={(e) => setYours(e.currentTarget.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && forWhom) jumpToAudit();
              }}
            />
            <span className="yours-type yours-floor" aria-hidden>
              {shown}
            </span>
          </div>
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
            <Pill onClick={jumpToAudit}>{forWhom ? `Get a free audit for ${forWhom}` : "Start my free audit"}</Pill>
            <a className="text-link mark-mail" href={`mailto:${CONTACT.email}`}>
              {CONTACT.email}
            </a>
          </div>
        </div>
      </div>
    </Section>
  );
}
