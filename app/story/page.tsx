import type { Metadata } from "next";
import { preconnect } from "react-dom";
import { CrumbsLd, PageLd, SiteLd } from "@/components/site/JsonLd";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SubReveal } from "@/components/site/SubReveal";
import { StoryBar } from "@/components/story/StoryBar";
import { StoryFilm } from "@/components/story/StoryFilm";
import { Transcript } from "@/components/story/Transcript";
import { LOST } from "@/components/story/lost";
import { ELSEWHERE } from "@/components/story/where";
import { STORY_TITLE } from "@/content/story";
import { PAGES, ogCard } from "@/lib/content";
import { pageMeta } from "@/lib/meta";

const DESCRIPTION =
  "See where a business loses customers, from a slow website to a forgotten follow-up, and how to close the gaps. An interactive short film by Nerodyn.";

export const metadata: Metadata = pageMeta({
  title: `${STORY_TITLE}: a short film`,
  description: DESCRIPTION,
  path: "story/",
  image: ogCard("story", "A dark hall with “The quiet leak” on a station board. Below it, one person turns a great wheel by hand to drive a line of job tiles past an inbox and a press."),
});

/**
 * THE STORY (/story/, docs/STORY.md): a film about where customers leak out
 * of a business, the turn, and the rebuild, ending on the free audit. The
 * film is its own lazily loaded chunk behind the door; the words are in the
 * page as the transcript; the footer carries the audit form.
 */
export default function StoryPage() {
  if (ELSEWHERE) preconnect(ELSEWHERE, { crossOrigin: "anonymous" });
  return (
    <div className="st">
      <script dangerouslySetInnerHTML={{ __html: LOST }} />
      <SiteLd />
      <PageLd href={PAGES.story} name={`${STORY_TITLE}: a short film by Nerodyn`} description={DESCRIPTION} />
      <CrumbsLd crumbs={[{ name: "Home", href: PAGES.home }, { name: "The story", href: PAGES.story }]} />
      <SubReveal />
      <StoryBar />
      <main id="main" className="st-main">
        <StoryFilm />
        <Transcript />
      </main>
      <SiteFooter />
      <noscript>
        <style>{`.st-door-go,.st-door-how,.st-hud,.st-count,.st-track,.st-cards,.st-again{display:none!important}.st-door{position:relative!important;inset:auto!important;padding-top:90px!important;min-height:80vh}.st-still,.st-door::after{position:absolute!important}html{overflow:auto!important}`}</style>
      </noscript>
    </div>
  );
}
