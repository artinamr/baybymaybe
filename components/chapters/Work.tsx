import type { CSSProperties } from "react";
import { PageSection, PageMarker } from "./Section";
import { NextWindow } from "./NextWindow";
import { PAGES } from "@/lib/content";
import { HOME_WORK } from "@/content/work";

/**
 * 03 · SELECTED WORK: the proof, as a sheet over the film (held on the AI's
 * last frame). The three concept websites (HOME_WORK, content/work.ts), each in
 * a browser window as wide as the page. The windows pile up: one stays while
 * the next slides over it, its tab still showing, and the last one is empty,
 * with the reader's own address to fill in (NextWindow). Sticky positioning
 * and a scroll-driven animation: no script, nothing measured.
 * A server component but for that last window, so the work registry
 * (content/work.ts, content/sites.ts) stays out of the page's JS. The pictures
 * are lazy in the HTML; PageReveal loads them once the stage's downloads are
 * done.
 */
export function Work() {
  return (
    <PageSection id="work" labelledBy="work-title">
      <header className="ps-head ww-head">
        <PageMarker of="work">Selected work</PageMarker>
        <h2 id="work-title" className="ps-title" data-rv>
          Websites you can click through.
        </h2>
        <p className="ps-lede" data-rv>
          Three concept websites for fictional businesses: a bakery, an architecture studio and an adventure company. Every
          page works. Try one, then read how it was built.
        </p>
      </header>
      <div className="ww">
        {HOME_WORK.map((w, i) => {
          const live = w.site!.live;
          const home = w.site!.home;
          return (
            <article key={w.slug} className="ww-win" style={{ "--i": i } as CSSProperties}>
              <div className="ww-in">
                <header className="ww-bar">
                  <span className="ww-dots" aria-hidden />
                  <h3 className="ww-name">
                    <a href={PAGES.project(w.slug)}>{w.client}</a>
                  </h3>
                  <p className="ww-what">
                    {w.site!.sector}, {w.site!.place}
                  </p>
                  <span className="ww-go">
                    <a className="text-link" href={PAGES.project(w.slug)} aria-label={`How it was built: ${w.client}`}>
                      How it was built
                    </a>
                    <a className="ww-live" href={live} target="_blank" rel="noopener" aria-label={`Open the site: ${w.client} (new tab)`}>
                      Open the site <span aria-hidden>↗</span>
                    </a>
                  </span>
                </header>
                <a className="work-media ww-view" href={live} target="_blank" rel="noopener" tabIndex={-1} aria-hidden>
                  <img src={home.src} srcSet={`${home.half} 1200w, ${home.src} 2400w`} sizes="92vw" alt="" width={home.w} height={home.h} loading="lazy" fetchPriority="low" decoding="async" />
                  <span className="ww-shine" aria-hidden />
                </a>
              </div>
            </article>
          );
        })}
        <NextWindow i={HOME_WORK.length} />
      </div>
      <p className="work-all" data-rv>
        <a className="text-link" href={PAGES.work}>
          All the work <span aria-hidden>→</span>
        </a>
      </p>
    </PageSection>
  );
}
