/**
 * THE PAGE'S WORDS AND ITEMS: every list the home page renders, in one place,
 * so the client's real material drops straight in. Plain, specific, no
 * invented numbers and no em dashes (CLAUDE.md, docs/BLOG-GUIDE.md).
 * Projects live in content/work.ts, photographs in content/images.ts.
 */

import { PHOTOS, type Photo } from "@/content/images";

const BASE = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

/**
 * Where the site lives, for absolute URLs (share cards, the sitemap). Set
 * NEXT_PUBLIC_SITE_URL when it moves to its own domain (https://nerodyn.com).
 */
export const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL || (BASE ? `https://artinamr.github.io${BASE}` : "http://localhost:3000")
).replace(/\/$/, "");

/** What each discipline actually delivers (the "What we build" panels). */
export const DELIVERABLES: Record<"websites" | "platforms" | "ai", string[]> = {
  websites: ["Designed for your business only", "Quick to load on phones", "Set up to be found on Google", "Easy for your team to edit"],
  platforms: ["Client portals", "Booking and payments", "Internal tools and dashboards", "Connected to the software you use"],
  ai: ["Answers questions and takes bookings", "Sorts email and drafts replies", "Reads documents and fills in records", "Works inside the tools you have"],
};

/** Questions a buyer asks before the first call. (For the client's sign-off.) */
export const FAQ = [
  {
    q: "What does it cost?",
    a: "It depends on what you need, so there is no price list. After the free audit you get a fixed quote in writing, with the scope, price and timeline, before anything starts.",
  },
  {
    q: "How long does it take?",
    a: "Most websites go live in about fourteen days. Platforms and automation depend on the systems involved; the quote says how long, and that is the date we work to.",
  },
  {
    q: "Who owns the website and the code?",
    a: "You do. The code, the domain, the content and every account are in your name. No licence to keep paying, and nothing that locks you to us.",
  },
  {
    q: "Can you work with the tools we already use?",
    a: "Yes. We connect to what you have (your CRM, accounting, booking and email) instead of asking you to replace it.",
  },
  {
    q: "Is AI safe to put in front of our customers?",
    a: "When it is built with limits, yes. Every assistant has clear rules on what it may say and do, a person in the loop for anything that matters, and your data stays yours.",
  },
  {
    q: "What happens after launch?",
    a: "We stay on: fixes, updates and improvements, and for AI, tuning as it learns your business. You decide how much looking after you want.",
  },
];

const QA = Object.fromEntries(FAQ.map((f) => [f.q, f])) as Record<string, { q: string; a: string }>;

/** The questions page: everything a buyer asks, grouped. (For the client's sign-off.) */
export const FAQ_ALL: { group: string; items: { q: string; a: string }[] }[] = [
  {
    group: "Getting started",
    items: [
      {
        q: "What does the free audit include?",
        a: "We look at your website the way your customers do: on a phone, on a laptop and in search. Within two days you get a short, plain write-up: what is working, what is costing you enquiries, and what we would build instead. No pitch, and no obligation.",
      },
      {
        q: "What do you need from us to start?",
        a: "A thirty-minute call, and access to what you already have: your current site, your brand files and the tools your team uses. We take it from there and tell you exactly what we need from you, and when.",
      },
      {
        q: "Can you take over our existing website?",
        a: "Yes. We start with the audit, keep what is working, and rebuild or improve the rest, without taking your site offline while we do it.",
      },
    ],
  },
  {
    group: "Price and time",
    items: [
      QA["What does it cost?"],
      QA["How long does it take?"],
      {
        q: "How do payments work?",
        a: "The written quote sets out the price and when each part is paid, before anything starts. What is in the quote is what you pay.",
      },
    ],
  },
  {
    group: "Working together",
    items: [
      {
        q: "Who will we be working with?",
        a: "The people who build it. There are no account managers in between: you talk to the team designing and engineering your project, you see progress as it happens, and you approve each stage.",
      },
      QA["Can you work with the tools we already use?"],
      {
        q: "Do you write the content?",
        a: "We can. We work from what you know about your business and write in plain language; you approve every word before it goes live.",
      },
    ],
  },
  {
    group: "Ownership and after launch",
    items: [
      QA["Who owns the website and the code?"],
      {
        q: "Where is the site hosted?",
        a: "On modern, secure hosting set up in your name, so it stays fast, stays yours and can move with you if you ever want it to.",
      },
      QA["What happens after launch?"],
    ],
  },
  {
    group: "AI automation",
    items: [
      {
        q: "What can AI automation actually do for us?",
        a: "Take repetitive work off your team: answering and routing enquiries, booking, handling documents and data, and drafting replies. It works inside your website and inside the tools your team already uses.",
      },
      QA["Is AI safe to put in front of our customers?"],
      {
        q: "Will it replace our staff?",
        a: "That is not the aim. It takes the repetitive work off your people, so they spend their time on the work that needs a person.",
      },
    ],
  },
];

export type Stage = {
  /** Two-digit number. */
  n: string;
  title: string;
  /** What the stage is for, in one line. */
  line: string;
  /** What happens in it. */
  happens: string;
  /** What you bring to it. */
  bring: string[];
  /** What we produce in it. */
  produce: string[];
  /** When it typically happens, for a website (`whenShort` on the home page's band). */
  when: string;
  whenShort: string;
  /** Its photograph (content/images.ts). */
  photo: Photo;
};

/**
 * The methodology: five stages, each with what happens, what you bring and
 * what we produce. The days are typical for a website; a platform or an
 * automation is planned stage by stage in its own quote. ("About fourteen
 * days" is the client's to confirm.)
 */
export const STAGES: Stage[] = [
  {
    n: "01",
    title: "Discover",
    line: "A half-hour call and a free audit of what you have now.",
    happens:
      "A thirty-minute call and the free audit. We look at what you have the way your customers do, how enquiries reach you today, and what is slowing you down.",
    bring: ["Half an hour for the call", "Access to the current site, its analytics and the tools you use", "A few real enquiries, good and bad"],
    produce: ["The audit write-up: what works, what costs you enquiries, what we would build", "Your goals and constraints, written down"],
    when: "Days 1–2",
    whenShort: "Days 1–2",
    photo: PHOTOS["method-discover"],
  },
  {
    n: "02",
    title: "Define",
    line: "A written scope, a fixed quote and a launch date.",
    happens:
      "We turn what we learned into a written scope (the pages and screens, the features, the integrations, who supplies which content and how success is judged) and a fixed quote with a launch date.",
    bring: ["Decisions on what matters most", "The person who signs off", "Any dates that can’t move"],
    produce: ["The written scope", "A fixed quote and a launch date", "A plan of who does what, and when"],
    when: "By day 3",
    whenShort: "By day 3",
    photo: PHOTOS["method-define"],
  },
  {
    n: "03",
    title: "Design",
    line: "A version you can click through, with your real words in it.",
    happens:
      "The plan of every page, the words (written with you) and a clickable prototype with your real content in it. You approve it before a line of production code is written.",
    bring: ["The facts only you know", "Feedback within the agreed windows", "Your brand files, if you have them"],
    produce: ["A plan of every page", "The copy", "A clickable prototype you approve"],
    when: "From day 3",
    whenShort: "From day 3",
    photo: PHOTOS["method-design"],
  },
  {
    n: "04",
    title: "Build",
    line: "Built, tested on real phones and connected to your tools.",
    happens:
      "Production code, the editor your team will use, the integrations and automations, testing on real phones and screens, and accessibility and speed checks, all on a review link you can click through.",
    bring: ["Access to the systems it connects to", "Test data, where it is needed", "Time to try it"],
    produce: ["The working site or platform on a review link", "Its test results"],
    when: "To day 11",
    whenShort: "To day 11",
    photo: PHOTOS["method-build"],
  },
  {
    n: "05",
    title: "Launch and care",
    line: "It goes live, in your name, and we look after it for as long as you want.",
    happens:
      "The launch checklist (old addresses redirected, analytics and search set up, backups on), then the handover and training, and care for as long as you want it.",
    bring: ["Domain and hosting access, in your name", "The people who will use it"],
    produce: ["The live site", "Every account, the code and the content in your name", "Plain notes on how it all works"],
    when: "Day 14, and after",
    whenShort: "Day 14",
    photo: PHOTOS["method-live"],
  },
];

/**
 * A typical website's fourteen days: the last day of each stage, in STAGES'
 * order, and the days the client decides (the home page's day counter and the
 * methodology's plan).
 */
export const STAGE_ENDS = [2, 3, 6, 11, 14];
export const DECISIONS = [
  { day: 3, label: "You sign the scope" },
  { day: 6, label: "You approve the prototype" },
  { day: 11, label: "You approve the build" },
  { day: 14, label: "Live" },
];

/** How we work, in four words (methodology, studio). */
export const PRINCIPLES = [
  { name: "Ownership", line: "You own it all: the code, the domain and every asset. No platform holds you hostage." },
  { name: "Craft", line: "Made to fit your business, not stamped from a theme ten others bought." },
  { name: "Clarity", line: "Straight answers in plain language, tied to your bottom line. Never left guessing." },
  { name: "Proof", line: "Useful first: we audit what you have, free, before you spend anything." },
];

/** Contact. The social profiles show only once they are filled in (the client supplies them). */
export const CONTACT = {
  email: "artin@nerodyn.com",
  linkedin: "",
  instagram: "",
};

/**
 * Where the studio is. nerodyn.com says "Engineered in Auckland"; no street
 * address is published (there is no shopfront), so the city and country are
 * all the site states, here and in the structured data.
 */
export const PLACE = { city: "Auckland", country: "New Zealand", timeZone: "Pacific/Auckland" };

/**
 * Where the audit form posts (JSON, CORS). The static site has no server of its
 * own: by default it goes through FormSubmit to CONTACT.email (the address
 * confirms once — FormSubmit emails an "Activate Form" link on the first
 * submission). NEXT_PUBLIC_FORM_ENDPOINT overrides it with any JSON endpoint.
 */
export const FORM_ENDPOINT = process.env.NEXT_PUBLIC_FORM_ENDPOINT || `https://formsubmit.co/ajax/${CONTACT.email}`;

/** The site's own pages. */
export const PAGES = {
  home: `${BASE}/`,
  services: `${BASE}/services/`,
  service: (slug: string) => `${BASE}/services/${slug}/`,
  work: `${BASE}/work/`,
  project: (slug: string) => `${BASE}/work/${slug}/`,
  methodology: `${BASE}/methodology/`,
  story: `${BASE}/story/`,
  audit: `${BASE}/audit/`,
  studio: `${BASE}/studio/`,
  pricing: `${BASE}/pricing/`,
  blog: `${BASE}/blog/`,
  article: (slug: string) => `${BASE}/blog/${slug}/`,
  glossary: `${BASE}/blog/glossary/`,
  standards: `${BASE}/blog/how-we-write/`,
  contact: `${BASE}/contact/`,
  faq: `${BASE}/faq/`,
  privacy: `${BASE}/privacy/`,
  terms: `${BASE}/terms/`,
};

/**
 * Search engines index the site only on its real domain (NEXT_PUBLIC_SITE_URL
 * set). The GitHub Pages preview says noindex, so it never competes with
 * nerodyn.com; links shared from it still show their cards.
 */
export const INDEXABLE = Boolean(process.env.NEXT_PUBLIC_SITE_URL);

/** A page's absolute URL (for structured data) from its href (which carries the base path). */
export const abs = (href: string) => `${SITE_URL}${href.slice(BASE.length)}`;

/** A page's or file's path relative to the site root, for metadata (metadataBase adds the rest). */
export const rel = (href: string) => href.slice(BASE.length).replace(/^\//, "");

/** A page's share card (public/og/<name>.jpg, 1200×630, made by tools/qa/ogcards.mjs). */
export const ogCard = (name: string, alt: string) => ({ url: `og/${name}.jpg`, width: 1200, height: 630, alt });

