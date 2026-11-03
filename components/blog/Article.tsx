import type { ReactNode } from "react";
import { Page, Crumbs, Closing } from "@/components/site/Page";
import { ArticleLd, QaLd } from "@/components/site/JsonLd";
import { Photo, BANNER_SIZES } from "@/components/site/Photo";
import { CONTACT, PAGES, abs } from "@/lib/content";
import { service } from "@/content/services";
import { KIND_LABEL, project } from "@/content/work";
import { LICENCE_URL } from "@/content/images";
import { article as findArticle, checkedOn, longDate, topicLabel, type ArticleMeta, type Source } from "@/content/blog";
import type { TocItem } from "@/content/blog/bodies";
import { ArticleCard } from "./ArticleCard";
import { Toc } from "./Toc";
import { Share } from "./Share";

/** Said to screen readers inside a link that opens a new tab (the sources and the photograph's credit). */
export const NewTab = () => <span className="sr-only"> (opens in a new tab)</span>;

/** What follows a source's linked title: "Title. Publisher. Checked 20 October 2026." (no second full stop after a "?"). */
export const sourceTail = (s: Source) => `${/[.?!]$/.test(s.title) ? "" : "."} ${s.publisher}. Checked ${longDate(s.accessed)}.`;

/**
 * AN ARTICLE: the trail, the topic, the title, who wrote it, when, and when
 * its facts were checked; the short answer up front with who it is for (and
 * who can skip it) beside it; the cover photograph; then the article with its
 * contents alongside (sticky on wide screens, marking where you are, with the
 * time left; a bar under the navigation on phones), a few questions answered
 * in a line or two, and at the end everything it rests on: the sources its
 * facts were checked against, the photograph's credit, and how we write and
 * correct. Then a way to pass it on (or print it), where to go next, and one ask.
 */
export function Article({ a, toc, children }: { a: ArticleMeta; toc: TocItem[]; children: ReactNode }) {
  const crumbs = [
    { name: "Blog", href: PAGES.blog },
    { name: a.title, href: PAGES.article(a.slug) },
  ];
  const next = a.related.articles
    .map((sl) => findArticle(sl))
    .filter((x): x is ArticleMeta => Boolean(x))
    .slice(0, 2);
  const svc = a.related.services.slice(0, 1).map((sl) => service(sl)!);
  const work = a.related.work.slice(0, 1).map((sl) => project(sl)!);
  const c = a.cover.credit;
  const checked = checkedOn(a);
  const url = abs(PAGES.article(a.slug));
  const fix = `mailto:${CONTACT.email}?subject=${encodeURIComponent(`A correction: ${a.title}`)}`;
  return (
    <Page here="blog" crumbs={crumbs}>
      <ArticleLd a={a} />
      {a.faq.length ? <QaLd items={a.faq} /> : null}
      {/* How far through you are: a hairline of indigo along the top (CSS, scroll-driven; no script). */}
      <div className="ar-progress" aria-hidden />
      <article className="ar" aria-labelledby="ar-title">
        <header className="ar-head">
          <Crumbs crumbs={crumbs} />
          <p className="ar-topic" data-rv>
            {topicLabel(a.topic)}
          </p>
          <h1 id="ar-title" className="ar-h1" data-rv>
            {a.title}
          </h1>
          <p className="ar-meta" data-rv>
            <span>
              By <a href={PAGES.studio}>the Nerodyn studio</a>
            </span>
            <span>
              <time dateTime={a.published}>{longDate(a.published)}</time>
            </span>
            {a.updated ? (
              <span>
                Updated <time dateTime={a.updated}>{longDate(a.updated)}</time>
              </span>
            ) : null}
            <span>{a.minutes} min read</span>
            <span>
              <a href="#sources">{a.sources.length} sources</a>, checked <time dateTime={checked}>{longDate(checked)}</time>
            </span>
          </p>
          <div className="ar-lead">
            <div className="ar-short" data-rv>
              <p className="ar-short-h">The short answer</p>
              <p className="ar-short-b">{a.short}</p>
            </div>
            <dl className="ar-for" data-rv>
              <div>
                <dt>Who it’s for</dt>
                <dd>{a.audience.for}</dd>
              </div>
              <div>
                <dt>Not for you if</dt>
                <dd>{a.audience.skip}</dd>
              </div>
            </dl>
          </div>
        </header>

        <figure className="sp-banner ar-cover" data-rv>
          <Photo p={a.cover} sizes={BANNER_SIZES} eager />
        </figure>

        <div className="doc ar-doc">
          <Toc
            items={[...toc, ...(a.faq.length ? [{ id: "people-ask", title: "Questions people ask" }] : []), { id: "sources", title: "Sources" }]}
            minutes={a.minutes}
            url={url}
          />
          <div className="doc-body prose">
            {children}

            {a.faq.length ? (
              <section className="ar-faq" aria-labelledby="people-ask">
                <h2 id="people-ask" className="ar-h2">
                  Questions people ask
                </h2>
                <dl>
                  {a.faq.map((f) => (
                    <div key={f.q}>
                      <dt>{f.q}</dt>
                      <dd>{f.a}</dd>
                    </div>
                  ))}
                </dl>
              </section>
            ) : null}

            <section className="ar-sources" aria-labelledby="sources">
              <h2 id="sources" className="ar-h2">
                Sources
              </h2>
              <p className="ar-sources-note">
                These are the pages behind the advice, with the date we checked each one. The numbers match the
                references in the article.
              </p>
              <ol>
                {a.sources.map((s, i) => (
                  <li key={s.url} id={`source-${i + 1}`}>
                    <a href={s.url} rel="noopener noreferrer" target="_blank">
                      {s.title}
                      <NewTab />
                    </a>
                    <span>
                      {sourceTail(s)}
                    </span>
                  </li>
                ))}
              </ol>
              <p className="ar-credit">
                <span className="ar-credit-h">Photograph</span> “{c.title}” by{" "}
                <a href={c.authorUrl} rel="noopener noreferrer" target="_blank">
                  {c.author}
                  <NewTab />
                </a>
                , from{" "}
                <a href={c.page} rel="noopener noreferrer" target="_blank">
                  {c.source}
                  <NewTab />
                </a>
                {c.via ? ` (${c.via})` : ""}. Public domain (
                <a href={LICENCE_URL[c.licence]} rel="noopener noreferrer" target="_blank">
                  {c.licence}
                  <NewTab />
                </a>
                ); cropped and colour-graded by us.
              </p>
            </section>

            <aside className="ar-about" aria-label="About this article">
              <p className="ar-about-h">About this article</p>
              <p>
                Written by the Nerodyn studio in Auckland. Sources last checked on {longDate(checked)}. We don’t accept
                payment for articles or product mentions. <a href={PAGES.standards}>Read our writing standards</a>.
              </p>
              <p>
                Spotted something wrong or out of date? <a href={fix}>Tell us</a>, and we’ll fix it and mark the article as
                updated.
              </p>
            </aside>

            <Share url={url} title={a.title} />
          </div>
        </div>
      </article>

      <section className="sp-block ar-rel" aria-labelledby="ar-rel-h">
        {/* The kicker's look, as the section's heading: the cards under it are h3s, not sections of the article. */}
        <h2 id="ar-rel-h" className="sp-kicker" data-rv>
          <span className="sp-rule" aria-hidden /> Keep reading
        </h2>
        {next.length ? (
          <div className="bl-grid bl-grid-2">
            {next.map((x, i) => (
              <ArticleCard key={x.slug} a={x} level="h3" delay={i * 90} sizes="(min-width: 900px) 42vw, 92vw" />
            ))}
          </div>
        ) : null}
        <div className="svc-others-grid ar-rel-more">
          {svc.map((s) => (
            <a key={s.slug} className="svc-other" href={PAGES.service(s.slug)} data-rv>
              <span className="svc-n mono">The service</span>
              <span className="svc-other-name">{s.name}</span>
              <span className="svc-line">{s.line}</span>
              <span className="svc-go" aria-hidden>
                →
              </span>
            </a>
          ))}
          {work.map((p) => (
            <a key={p.slug} className="svc-other" href={PAGES.project(p.slug)} data-rv>
              <span className="svc-n mono">{KIND_LABEL[p.kind]}</span>
              <span className="svc-other-name">{p.client}</span>
              <span className="svc-line">{p.title}</span>
              <span className="svc-go" aria-hidden>
                →
              </span>
            </a>
          ))}
        </div>
      </section>

      <Closing
        title="Let’s look at your website."
        line="Send us the link for a free audit. We’ll reply within two days with what we would fix first."
        more={{ label: "More from the blog", href: PAGES.blog }}
      />
    </Page>
  );
}
