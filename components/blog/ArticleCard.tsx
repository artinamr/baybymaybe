import { Photo } from "@/components/site/Photo";
import { PAGES } from "@/lib/content";
import { longDate, topicLabel, type ArticleMeta } from "@/content/blog";

/**
 * An article as a card: its photograph, the topic, date and reading time, the
 * title and the one-line description. The whole card is the link; the title
 * is a real heading, one level under the heading of the section it sits in
 * (h3 everywhere the site lists articles today).
 * `data-slug` is what the index's search and topic filter hide or show.
 */
export function ArticleCard({
  a,
  level = "h2",
  delay = 0,
  featured = false,
  sizes = "(min-width: 1100px) 26vw, (min-width: 700px) 45vw, 92vw",
}: {
  a: ArticleMeta;
  level?: "h2" | "h3";
  delay?: number;
  featured?: boolean;
  sizes?: string;
}) {
  const H = level;
  return (
    <a className={`bl-card${featured ? " bl-featured" : ""}`} href={PAGES.article(a.slug)} data-slug={a.slug} data-topic={a.topic} data-rv style={delay ? { transitionDelay: `${delay}ms` } : undefined}>
      <span className="bl-card-img">
        <Photo p={a.cover} sizes={sizes} decorative />
      </span>
      <span className="bl-kind">
        <b>{topicLabel(a.topic)}</b>
        <span>
          <time dateTime={a.published}>{longDate(a.published)}</time>
        </span>
        <span>{a.minutes} min read</span>
      </span>
      <H className="bl-card-title">{a.title}</H>
      <span className="bl-card-desc">{a.description}</span>
      <span className="bl-card-go" aria-hidden>
        Read the article <span>→</span>
      </span>
    </a>
  );
}
