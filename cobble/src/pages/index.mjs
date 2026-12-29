import { APP_STORE, FAQ, LINKS, PLANS, PRICE, PRICE_SMALL, REQUIRES } from "../content/site.mjs";
import { SAID } from "../content/reel.mjs";
import { QR_SVG } from "../content/qr.mjs";
import { homeBody } from "./home.mjs";
import { bigCob, doc, footer, top } from "./parts.mjs";
import privacy from "../legal/privacy.json";
import terms from "../legal/terms.json";
import support from "../legal/support.json";
import deleteData from "../legal/delete-data.json";

const TITLE = "Cobble: AI video editor for iPhone that cuts in your style";
const DESCRIPTION = "Pick your clips. Cobble keeps the best tries, cuts the pauses, adds the captions and hands you a reel in your style. Change anything by asking. Free to start.";

const ld = (url) => {
  const org = { "@type": "Organization", "@id": `${url}/#cobble`, name: "Cobble", url: `${url}/`, logo: `${url}/apple-icon.png`, sameAs: [LINKS.instagram, LINKS.x, LINKS.youtube, APP_STORE] };
  const graph = [
    org,
    { "@type": "WebSite", "@id": `${url}/#site`, url: `${url}/`, name: "Cobble", description: DESCRIPTION, publisher: { "@id": org["@id"] }, inLanguage: "en" },
    {
      "@type": "SoftwareApplication", "@id": `${url}/#app`, name: "Cobble", applicationCategory: "MultimediaApplication", operatingSystem: "iOS 26 or later",
      url: `${url}/`, downloadUrl: APP_STORE, installUrl: APP_STORE, publisher: { "@id": org["@id"] },
      description: "An iPhone video editor for short-form video. You import your own clips, Cobble builds a first cut, and you change anything by asking or by hand. No stock footage. Nothing generated.",
      featureList: ["Keeps your best try of each line", "Cuts pauses and stumbles", "Adds captions", "Follows your own style card", "Edits by typing or by voice", "A full editor by hand", "Exports up to 4K at 60 frames a second"],
      offers: [
        { "@type": "Offer", name: "Free", price: "0", priceCurrency: "USD", description: PLANS[0].points.join(". ") },
        { "@type": "Offer", name: "Pro, monthly", price: String(PRICE.pro), priceCurrency: "USD", description: PLANS[1].points.join(". ") },
      ],
    },
    { "@type": "FAQPage", "@id": `${url}/#questions`, mainEntity: FAQ.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })) },
  ];
  return `<script type="application/ld+json">${JSON.stringify({ "@context": "https://schema.org", "@graph": graph }).replace(/</g, "\\u003c")}</script>\n`;
};

const LEGAL = [
  ["privacy", privacy, "What Cobble collects, what it doesn’t, and where your videos stay."],
  ["terms", terms, "The terms for using Cobble."],
  ["support", support, "Restore a purchase, cancel, redeem a code, or turn off the AI."],
  ["delete-data", deleteData, "How to have your Cobble data deleted."],
];

export const pages = (ctx) => {
  const image = "og.jpg";
  const base = { url: ctx.url, image, index: !ctx.noindex };
  return [
    {
      file: "index.html",
      html: doc({
        ...base, title: TITLE, description: DESCRIPTION, path: "/", css: ctx.css.home, ld: ld(ctx.url), js: ctx.script("main"),
        body: homeBody().replaceAll("{{qr}}", QR_SVG),
      }),
    },
    ...LEGAL.map(([slug, d, description]) => ({
      file: `${slug}/index.html`,
      html: doc({
        ...base, title: `${d.title} | Cobble`, description, path: `/${slug}`, css: ctx.css.plain, js: ctx.script("plain"),
        body: `${top(false)}
<main id="main" class="doc">
  <h1>${d.title}</h1>
  ${d.updated ? `<p class="date">Last updated: ${d.updated}</p>` : ""}
  <div class="t">${d.body}</div>
</main>
${footer()}`,
      }),
    })),
    {
      file: "404.html",
      html: doc({
        ...base, index: false, title: "This page was cut | Cobble", description: "There’s nothing at this address.", path: "/404.html", css: ctx.css.plain, js: ctx.script("plain"),
        body: `${top(false)}
<main id="main" class="lost">
  <div class="lost-card" >${bigCob("sleepy")}
    <h1>This one got cut.</h1>
    <p>There’s nothing at this address. Everything that stayed in is on the home page.</p>
    <a class="btn" href="{{base}}">Back to the start</a>
  </div>
</main>
${footer()}`,
      }),
    },
  ];
};

const today = () => new Date().toISOString().slice(0, 10);
/** A preview. Nothing in it goes into a search engine: the pages say so themselves, and for the
 *  pictures and videos, which can't, the host does (_headers is what Cloudflare and Netlify
 *  read). Nobody is kept out, or a link to it would unfold without its picture in a chat. */
const preview = ({ base }) => ({
  "robots.txt": "User-agent: *\nAllow: /\n",
  _headers: `${base}*
  X-Robots-Tag: noindex
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
${base}js/*
  Cache-Control: public, max-age=31536000, immutable
${base}fonts/*
  Cache-Control: public, max-age=2592000
${base}img/*
  Cache-Control: public, max-age=31536000, immutable
`,
});
export const files = (ctx) => (ctx.noindex ? preview(ctx) : {
  // Everyone is welcome, the assistants by name, as on the site before this one.
  "robots.txt": `${["*", "GPTBot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot", "Google-Extended"].map((a) => `User-agent: ${a}\nAllow: /\n`).join("\n")}\nSitemap: ${ctx.url}/sitemap.xml\n`,
  "sitemap.xml": `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${["/", ...LEGAL.map(([s]) => `/${s}`)].map((p) => `  <url><loc>${ctx.url}${p}</loc><lastmod>${today()}</lastmod></url>`).join("\n")}\n</urlset>\n`,
  // The site in plain text, for assistants and anyone who asks one about Cobble.
  "llms.txt": `# Cobble

> An iPhone video editor for short-form video. You import your own clips, Cobble builds a first cut in your style, and you change anything by asking in plain words or by hand. No stock footage. Nothing generated.

- Get it: ${APP_STORE}
- Works on: ${REQUIRES}
- Made by: Sid and Peter

## How it works

1. Pick the clips you filmed. Peter picked 20 for one reel.
2. Cobble makes the first cut: it keeps the best try of each line, cuts the pauses and the stumbles, and adds captions. It follows your style card, which says how you like your videos: how they open, the pace, the captions, the cutaways.
3. Change anything by asking, typed or said out loud ("Make the captions bigger", "Cut the pauses", "Make the opening punchier"). Cobble can tell you why it made a cut, and you can undo just that one.
4. Or do it by hand: trim, reorder, captions, b-roll, music and text on a real timeline, unlimited on Free too.
5. Export in 720p, 1080p or 4K, at 24, 30 or 60 frames a second, saved to your Photos.

## What it makes

- Talk: you and the camera. It keeps your best try of each line, cuts the pauses and adds captions.
- Voiceover: record your voice or bring a recording. Your clips go over it where they fit the words.
- Montage: pick a song and it cuts your clips on the beat.

Proof: Peter's reel, "I'm 16 and i just left school to build a startup". 20 clips in, 5 minutes of editing, 29 seconds out. What he says in it: ${SAID}

## Price (US dollars, monthly)

${PLANS.map((p) => `- ${p.name}, ${p.price}${p.id === "pro" ? " a month" : ""}: ${p.points.join("; ")}.`).join("\n")}

${PRICE_SMALL}

## Privacy

Your videos, your camera roll and your projects stay on your phone. Nothing goes to the AI until you turn it on. When it is on, what you ask for, the words in your clips (as text) and a few small still frames go to Anthropic's Claude, and are not used to train it.

## Questions

${FAQ.map((f) => `### ${f.q}\n\n${f.a}`).join("\n\n")}

## Pages

- [Home](${ctx.url}/)
${LEGAL.map(([s, d]) => `- [${d.title}](${ctx.url}/${s})`).join("\n")}
- [Instagram](${LINKS.instagram})
- [X](${LINKS.x})
- [YouTube](${LINKS.youtube})
`,
});
