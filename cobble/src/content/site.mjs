// Every fact, price and link on the site. Change it here and it changes everywhere,
// the ask bar's answers and the structured data included.
// Where each one comes from: docs/SOURCES.md.

export const APP_ID = "6821470021";
export const APP_STORE = `https://apps.apple.com/app/id${APP_ID}`;
export const CTA = "Download on the App Store";
export const REQUIRES = "iPhone, iOS 26 or later";

export const LINKS = {
  instagram: "https://www.instagram.com/_trycobble/",
  peter: "https://www.instagram.com/peter__ishere/",
  sid: "https://www.instagram.com/buildwsid/",
  x: "https://x.com/cobble_vid",
  nerodyn: "https://nerodyn.com",
};

// US dollars. The yearly price is left off the page: the App Store says $119.99 and
// the old site's constants said $149.99 (see docs/SOURCES.md, "To confirm").
export const PRICE = { pro: 19.99, first: 9.99, freeVideos: 3, proVideos: 50 };
export const usd = (n) => (Number.isInteger(n) ? `$${n}` : `$${n.toFixed(2)}`);

export const PLANS = [
  {
    id: "free",
    name: "Free",
    price: usd(0),
    note: "Free to download",
    points: [`${PRICE.freeVideos} AI videos a month`, "Unlimited editing by hand", "Export in HD with a small Cobble mark"],
  },
  {
    id: "pro",
    name: "Pro",
    price: usd(PRICE.pro),
    note: "a month",
    points: [`${PRICE.proVideos} AI videos a month`, "Unlimited editing by hand", "No watermark, up to 4K"],
  },
];
export const PRICE_SMALL = `New subscribers may get their first month for ${usd(PRICE.first)}. Bought in the app through the App Store. Prices in US dollars; the App Store shows your local price.`;
export const PRICE_SMALL_SHORT = `New subscribers may get month one for ${usd(PRICE.first)}. US dollars, through the App Store.`;

// The founders' own answers, word for word.
export const FAQ = [
  { id: "style", q: "How does it know my style?", a: "You have a style card in the app. It says how you like your videos: how they open, the pace, the captions, the cutaways. Every first cut follows it, and you can change it." },
  { id: "five", q: "Does it really take 5 minutes?", a: "Peter’s reel about leaving school did: 20 clips in, 5 minutes of editing. Yours depends on how much you filmed and how much you change." },
  { id: "what", q: "What is Cobble?", a: "An iPhone video editor for short-form video. You import your own clips, Cobble builds a first cut, and you change anything by asking or by hand. No stock footage. Nothing generated." },
  { id: "how", q: "How does it work?", a: "You give Cobble your clips and say what you want: the cut, the captions, the b-roll, the pace. If it is unsure, it asks instead of guessing. You can change any of it by hand." },
  { id: "replace", q: "Is it going to replace me?", a: "No. Cobble is built so you stay in control of the edit, not so it publishes without you." },
  { id: "phones", q: "Which phones does it work on?", a: "iPhone, on iOS 26 or later." },
  { id: "free", q: "Is it free?", a: `It is free to download. The Free plan gives you ${PRICE.freeVideos} AI videos a month and unlimited editing by hand. Pro is ${usd(PRICE.pro)} a month.` },
  { id: "footage", q: "Where does my footage go?", a: "Your videos stay on your phone. When the AI is on, the spoken words and some still frames are sent to the AI model (Anthropic’s Claude). You can turn AI off in Settings and use Cobble as a manual editor." },
];
