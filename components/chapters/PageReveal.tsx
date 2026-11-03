"use client";

import { useEffect } from "react";
import { bus, intro } from "@/lib/stores";
import { frame } from "@/components/experience/frame";

/**
 * The page sections' motion: each [data-rv] item rises out of a soft blur as
 * it comes into view (the methodology page's voice), once. Without JS or with
 * reduced motion everything is simply shown (globals.css).
 *
 * And their pictures' loading: the Work covers are `loading="lazy"` in the
 * HTML, so they no longer share the network with the scripts and the stage
 * the loader waits for (on a phone they took ~0.9 s of that pipe). They load
 * as soon as the stage's chunks are in, or when the intro starts if that comes
 * first (no WebGL, reduced motion), so they are there before the loader
 * gives way, as before; a link straight to a section loads them at once.
 */
export function PageReveal() {
  useEffect(() => {
    const els = Array.from(document.querySelectorAll<HTMLElement>(".page-sec [data-rv]"));
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (!e.isIntersecting) continue;
          (e.target as HTMLElement).dataset.in = "1";
          io.unobserve(e.target);
        }
      },
      { rootMargin: "0px 0px -10% 0px", threshold: 0.1 }
    );
    els.forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, []);

  useEffect(() => {
    const covers = Array.from(document.querySelectorAll<HTMLImageElement>(".work-media img[loading='lazy']"));
    if (!covers.length) return;
    const load = () => {
      for (const img of covers) img.loading = "eager";
    };
    if (window.location.hash || intro.state !== "wait") {
      load();
      return;
    }
    const offStage = frame.whenLoaded(load);
    const offIntro = bus.on("intro:run", load);
    return () => {
      offStage();
      offIntro();
    };
  }, []);
  return null;
}
