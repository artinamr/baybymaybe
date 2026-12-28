# Where every claim comes from

Everything the site says about Cobble, with its source. If a fact changes, change it in
`src/content/site.mjs` and it changes everywhere: the page, the ask bar's answers, the
structured data and `llms.txt`.

Checked on 28 December 2026 against:

- **App Store**: the US listing, https://apps.apple.com/app/id6821470021 (version 1.0.6)
- **cobble.video**: the live site, and its source in `cobble-ai/website` at commit `65be038`
- **The reel**: Peter's “I’m 16 and i just left school to build a startup”, and its raw clips

## The page

| What it says | Source |
|---|---|
| “Edit a video in 5 minutes, in your style.” and the line under it | Word for word from cobble.video's home page |
| 20 clips in, 5 minutes of editing | cobble.video, the caption on Peter's reel and the FAQ |
| 29 seconds out, 16 shots, the cut points and the captions | Read off the reel (28.97 s) |
| The clip lengths (0:28, 0:15 …) | Burnt into the raw clips' thumbnails on cobble.video |
| “He said this one six times. Five are gone.” | cobble.video: “One line was said six times. Five broke off. The sixth is in the reel” |
| It cuts the pauses, keeps the best try of each line, captions in your style | App Store description |
| The style card's sentence | App Store, the screenshot of the style card, word for word |
| “Make the opening punchier” and Cobble's answer | App Store, the screenshot of the chat |
| The app's AI is Anthropic's Claude | App Store description, privacy policy, FAQ |
| It only uses clips you filmed, nothing is generated | FAQ, “What is Cobble?” |
| You stay in control, it doesn't publish without you | FAQ, “Is it going to replace me?” |
| Videos stay on the phone; words and some still frames go to the AI; it can be turned off | FAQ, “Where does my footage go?”, and the App Store description |
| Free: 3 AI videos a month, unlimited editing by hand, HD with a small mark | App Store description, cobble.video |
| Pro: $19.99 a month, 50 AI videos, no watermark, up to 4K | App Store description, cobble.video |
| “New subscribers may get their first month for $9.99.” | App Store description |
| iPhone, iOS 26 or later | App Store (minimum iOS 26.0) |
| Sid and Peter, 11,000 km apart, a couple of years of making content | cobble.video, the founders' section |
| The eight questions and answers | cobble.video, word for word. One price is shortened (see “To confirm”, 1) |
| Privacy, terms, support, delete my data | Copied from the live pages. `npm run legal` copies them again |

## What the ask bar answers

| Asked about | What it says | Source |
|---|---|---|
| Montages, voiceovers, vlogs | Talking to camera, a voiceover or a montage; it works out which it is | App Store description |
| How it picks | It listens on your phone, keeps the best go at each line, cuts pauses and stumbles | App Store description |
| Editing by hand | Trim, reorder, change the captions, add b-roll, music and text | App Store description |
| Why it made an edit | Tap “Why?” on any edit, and undo just that one | App Store description |
| Working offline | The AI needs a connection. It says no more than that | App Store description, FAQ |
| Training AI on your videos | Not with the iPhone app: the videos stay on the phone, and Anthropic doesn't train on the words and stills it gets. The computer version is different, so the answer names the iPhone app | Privacy policy |
| Turning the AI off | In Settings. The editor keeps working | Privacy policy |
| HD, 4K, the watermark, Free or Pro | What each plan exports, and the price | App Store |
| The price in other places | $19.99 in US dollars. The App Store shows the local price | App Store |
| Whether it's hard | Pick clips, say what you want, it asks when unsure | FAQ, “How does it work?” |
| Cancelling | In your App Store account settings, 24 hours before it renews | App Store description |
| An account | A random number per install, not linked to a name | Privacy policy |
| Reviews | New, out since December 2026, see the App Store. The rating isn't quoted: 2 people have rated it | App Store (released 8 December 2026) |
| A yearly plan | There is one; the App Store shows the price | App Store |
| Posting for you | It doesn't publish without you | FAQ, “Is it going to replace me?” |
| Its languages, its age rating | The App Store shows them. The page doesn't guess | |
| The mascot | “A chill little cobblestone who does the boring part of your edit” | `docs/brand/brand.md` |
| Their pages and accounts | Deleting data, terms, privacy, @_trycobble, @cobble_vid | Their own links |
| Cookies on this page | None. It remembers light or dark if you pick one | `src/js/theme.js` |
| Who built the page, and whether AI did | Nerodyn built it, and can answer for themselves | |
| Anything else | It says it doesn't know, and links to support | |

Questions about the page itself (“Cut 7 pauses, 8.40 s in total”) are answered with
measurements of the page, made when you ask.

## Footage and pictures

All of it is Cobble's own, already published by them. It was cropped and made smaller,
nothing else: no retouching, nothing generated, nothing enlarged.

| File | What it is |
|---|---|
| `video/reel.mp4`, `reel-small.mp4`, `img/reel.webp`, `img/shots.webp` | Peter's finished reel, and its 16 shots |
| `img/clips.webp` | Stills of his 20 raw clips |
| `img/editor.webp`, `img/editor-640.webp`, `img/ask.webp` | The app's own screens |
| `img/sid.webp`, `img/peter.webp` | The founders' photos from cobble.video |
| `icon.svg`, `apple-icon.png`, `favicon.ico` | The three stones, traced from the App Store icon |

The fonts are Nunito, Geist and Geist Mono, all under the SIL Open Font Licence
(`public/fonts/`).

## To confirm

1. **The yearly price.** The App Store says $119.99. The current site's code says $149.99.
   The new page doesn't name a yearly price until one of them is fixed.
2. **The founders' ages.** Two of Cobble's own texts disagree, so the new page gives no ages
   of its own. The only one on it is in the title and the words of Peter's reel.
3. **The four “What it won’t do” lines.** The facts are Cobble's, the wording is ours.
4. **The legal pages.** They are copies. If the originals change, run `npm run legal`, or
   keep serving the originals (README, “Putting it live”).
5. **The app icon.** The brand notes say the App Store icon needs new art. If it changes,
   replace `public/icon.svg` and run `node tools/icons.mjs`.
6. **Sharper footage.** The raw clips are only published as small stills. The originals
   would make the stones and the film crisper.

## Not used, on purpose

- The rating (5.0 from 2 ratings): too few to mean anything.
- Names of other editing apps, and any comparison with them.
- The computer version, which is by invitation.
- Any view counts, user counts or quotes. None are published, so none are here.
- The seller's legal name on the App Store.
