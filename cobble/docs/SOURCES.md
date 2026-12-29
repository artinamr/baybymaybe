# Where every claim comes from

Everything the site says about Cobble, with its source. If a fact changes, change it in
`src/content/site.mjs` and it changes everywhere: the page, the ask bar's answers, the
structured data and `llms.txt`.

Checked on 28 December 2026 against:

- **App Store**: the US listing, https://apps.apple.com/app/id6821470021 (version 1.0.6): its
  description, its six screenshots and its version history
- **cobble.video**: the home page, and the privacy, terms, support and delete-my-data pages
- **The reel**: Peter's “I’m 16 and i just left school to build a startup”, and its raw clips
- **The teaser**: the video Sid and Peter made before the launch, on their older page,
  https://www.cobble.video/classic
- **Sid's channel**: https://www.youtube.com/@buildwsid

## The page

| What it says | Source |
|---|---|
| “Film it. Cobble edits it.” and “Five minutes later you have a reel, cut in your style.” | Our words for theirs: “Edit a video in 5 minutes, in your style. Pick the clips you filmed. Cobble cuts them the way you like, and you change anything by asking” (cobble.video) |
| 20 clips in, 5 minutes of editing | cobble.video, the caption on Peter's reel and the FAQ |
| 29 seconds out, 16 shots, the cut points and the captions | Read off the reel (28.97 s) |
| The clip lengths | Burnt into the raw clips' thumbnails on cobble.video |
| “Peter said this one six times. Cobble listens to every try and keeps the best.” | cobble.video: “One line was said six times. Five broke off. The sixth is in the reel” |
| “What you meant to say plays in full.” | App Store, version 1.0.2: “every sentence plays in full” |
| The style card's sentence | App Store, the screenshot of the style card, word for word |
| “Make the opening punchier” and Cobble's answer; the editor, the captions, the export | App Store, its screenshots |
| “Cobble makes the change and can tell you why … Undo that one and keep the rest.” | App Store: “Tap "Why?" on any edit to see why it was made, and undo just that one” |
| Talk, voiceover, montage. It works out which one it is | App Store description |
| Each kind has its own style card; a voiceover you record or bring; a montage cut on the song's beats | App Store, version 1.0.2 |
| Trim, reorder, add b-roll, music and text, change the captions | App Store description |
| “how long it was, how long it is now, and what it took out” | App Store, the screenshot “Your first cut is ready. 0:44 to 0:37. 4 stumbles cut, captions on” |
| 720p, 1080p or 4K, at 24, 30 or 60 frames a second, saved to Photos | App Store, the screenshot of the export |
| Free: 3 AI videos a month, unlimited editing by hand, HD with a small mark | App Store description, cobble.video |
| Pro: $19.99 a month, 50 AI videos, no watermark, up to 4K | App Store description, cobble.video |
| “New subscribers may get their first month for $9.99.” | App Store description |
| “7 h 20 min back, every month” and the bars | Worked out on the page from the two sliders: your time, less 5 minutes a video. The 5 is Peter's reel, and the line under the bars says so |
| Videos, camera roll and projects stay on the phone; it listens on the phone | Privacy page, App Store description |
| What you ask, the words as text and a few small still frames go to the AI, and nothing does until you turn it on | Privacy page, App Store description |
| It is Anthropic's Claude, and Anthropic doesn't train on it | Privacy page |
| With the AI off, the editor keeps working | Privacy and support pages |
| iPhone, iOS 26 or later | App Store (minimum iOS 26.0) |
| Sid and Peter, 11,000 km apart, a couple of years of making content | cobble.video, word for word |
| “When we each shut down a startup to build this one, we had never met in person.” | The teaser: “We've never met (irl), but we're building a startup together. One week ago we both killed our startups for this” |
| “Can I cancel?” and “Who do I ask when I’m stuck?” | Support page |
| The other questions and answers | cobble.video, word for word. The ones we wrote are marked `ours` in `site.mjs` |
| Privacy, terms, support, delete my data | Copied from the live pages. `npm run legal` copies them again |

## What the ask bar answers

| Asked about | What it says | Source |
|---|---|---|
| Montages, voiceovers, vlogs | Talking to camera, a voiceover or a montage; it works out which it is | App Store description |
| How it picks | It listens on your phone, keeps the best go at each line, cuts pauses and stumbles | App Store description |
| Editing by hand | Trim, reorder, change the captions, add b-roll, music and text | App Store description |
| Why it made an edit | Tap “Why?” on any edit, and undo just that one | App Store description |
| Working offline | The AI needs a connection. It says no more than that | App Store description, FAQ |
| Training AI on your videos | Not with the iPhone app: the videos stay on the phone, and Anthropic doesn't train on the words and stills it gets. The computer version is different, so the answer names the iPhone app | Privacy page |
| Turning the AI off | In Settings. The editor keeps working | Privacy and support pages |
| HD, 4K, the watermark, Free or Pro | What each plan exports, and the price | App Store |
| The price in other places | $19.99 in US dollars. The App Store shows the local price | App Store, cobble.video |
| Whether it's hard | Pick clips, say what you want, it asks when unsure | FAQ, “How does it work?” |
| Cancelling | iPhone Settings, your name, Subscriptions | Support page |
| An account | A random number per install, not linked to a name | Privacy page |
| Reviews | New, out since December 2026, see the App Store. The rating isn't quoted: hardly anyone has rated it yet | App Store (released 8 December 2026) |
| A yearly plan | There is one; the App Store shows the price | App Store |
| Posting for you | It doesn't publish without you | FAQ, “Is it going to replace me?” |
| Music | You can add it, and a montage is cut to its beat | App Store, version 1.0.2 |
| Its languages, its age rating | The App Store shows them. The page doesn't guess | |
| The mascot | “A chill little cobblestone who does the boring part of your edit” | `docs/brand/brand.md` in Cobble's own site |
| Their pages and accounts | Deleting data, terms, privacy, @_trycobble, @cobble_vid, @buildwsid | Their own links |
| Cookies on this page | None. It remembers light or dark if you pick one | `src/js/theme.js` |
| Who built the page, and whether AI did | Nerodyn built it, and can answer for themselves | |
| Anything else | It says it doesn't know, and links to support | |

Questions about the page itself (“Cut the intro, 9.17 s”) are answered with measurements
of the page, made when you ask.

## Footage and pictures

All of it is Sid's, Peter's or Cobble's own, already published by them, and used with their
leave. It was cut, cropped and resized, nothing else: no retouching, nothing generated.
Burnt-in captions are cropped out of a clip and left on a finished reel.

| File | What it is |
|---|---|
| `video/reel.mp4`, `reel-small.mp4`, `img/reel*.webp`, `img/shots*.webp` | Peter's finished reel, and its 16 shots |
| `img/clips.webp` | Stills of his 20 raw clips, from cobble.video |
| `video/us.mp4`, `img/us.webp` | The teaser, from “We've never met” to where the story ends |
| `video/wall.mp4`, `wall-small.mp4` | The ten clips that play in the wall, side by side: shots of the teaser and of Peter's reel |
| `video/talk.mp4`, `voice.mp4`, `song.mp4`, `img/talk.webp`, `voice.webp`, `song.webp`, `strips.webp` | The three kinds: talk is the teaser's, the voiceover is the end of Peter's reel, the montage is shots of both. We cut them |
| `img/cast.webp` | The wall's stills: the first frame of each clip that plays, then stills of Sid's videos, of Cobble's animated ad, and the pictures on cobble.video/classic |
| `img/style.webp` | Sid talking to the camera, for the style card's preview |
| `img/word.webp` | Twelve of the same, for the name in the footer |
| `img/editor*.webp` | The app's editor, from cobble.video |
| `img/app-*.webp` | The app's screens, from the App Store |
| `img/sid.webp`, `img/peter.webp` | The founders' photos from cobble.video |
| `icon.svg`, `apple-icon.png`, `favicon.ico` | The three stones, traced from the App Store icon |

The teaser is https://www.cobble.video/hero/main.mp4: two phones on a desk, with a video
running on each. `tools/cut.py` cuts everything that moves out of it and out of Peter's reel,
and has the frame numbers. Left out: how old they are, a shot with toys that belong to a film
studio, and the ending about the launch.

Sid's stills are the public covers of these videos on [@buildwsid](https://www.youtube.com/@buildwsid):
`7ffOFo3vj-s` `5lXFYvswhoQ` `yCtUIZFjpu4` `h1ftghxWAPI` `DNhl_szkGt8` `cTU2d02xlQU`, and the ad
is `thJ53VWdbZc`. `tools/cast.py` packs them, and says how to swap in the originals.

Nothing on the page says Sid's videos or the teaser were edited in Cobble. Peter's reel was,
and it is the only one that says so.

The fonts are Nunito, Geist and Geist Mono, all under the SIL Open Font Licence
(`public/fonts/`).

## To confirm

1. **The original videos.** What plays in the wall and in the three kinds is cut out of two
   finished videos, and the other stills are public covers. Their videos on Instagram, X,
   TikTok and YouTube can't be saved without signing in, so nothing that moves is from there.
   The original clips would be sharper, and any of them can take a stone: put the shot in
   `tools/cut.py`, and run it and `tools/cast.py` again.
2. **The yearly price.** The App Store says $119.99 a year. The home page doesn't name one, so
   the new page doesn't either; the ask bar says there is one and links to the App Store.
3. **The founders' ages.** Two of Cobble's own texts disagree, so the new page gives none of
   its own. The only one on it is in the title and the words of Peter's reel.
4. **The legal pages.** They are copies. If the originals change, run `npm run legal`, or
   keep serving the originals (README, “Putting it live”).
5. **The app icon.** The brand notes say the App Store icon needs new art. If it changes,
   replace `public/icon.svg` and run `node tools/icons.mjs`.

## Not used, on purpose

- The rating: too few to mean anything.
- Names of other editing apps, and any comparison with them.
- The computer version, which is by invitation.
- Any view counts, user counts or quotes. None are published, so none are here.
- The seller's legal name on the App Store.
