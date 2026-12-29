# cobble.video

The website for Cobble, the iPhone video editor you talk to. **The page is a video you edit
by asking**: type “cut the pauses” or “put the price first” and the page is re-cut in front
of you, with a measured result and an Undo.

- The idea and the rules it follows: [docs/CONCEPT.md](docs/CONCEPT.md)
- Where every claim comes from, and what to confirm: [docs/SOURCES.md](docs/SOURCES.md)

Plain HTML, CSS and JavaScript. No framework, no trackers, no cookies, nothing loaded from
anyone else. This folder stands on its own and shares nothing with the rest of this
repository (`.ignore` keeps it out of the other site's build; delete that file, and
`.rgignore`, when the folder moves to a home of its own).

## Run it

```bash
npm install
```

```bash
npm run dev
```

It opens on http://localhost:4400 and rebuilds when a file changes.

| Command | What it does |
|---|---|
| `npm run build` | Builds the site into `dist/` |
| `npm run preview` | Builds it and serves it on http://localhost:4400 |
| `npm run single` | The home page as one file to send to someone: `preview/cobble.html` |
| `npm test` | What people type and what the page makes of it, where the wall's stones go, and whether the videos are what the page thinks they are |
| `npm run test:browser` | The whole page in a real browser. Needs Playwright. `-- --only="price"` runs the ones with that in their name, `-- --part=1/4` a quarter of them |
| `npm run legal` | Copies the privacy, terms, support and delete-my-data text from the live site again |
| `npm run deploy` | Puts the preview on cobble.nerodyn.com (below) |

`SITE_URL`, `BASE_PATH` and `NOINDEX` change the address it is built for: see the top of
`build.mjs`.

## The preview at cobble.nerodyn.com

```bash
npm run deploy
```

Builds the preview and puts it on Cloudflare, which looks after nerodyn.com's addresses. The
first time, it opens a browser to sign in to that account. Cloudflare makes the address and its
certificate, and touches nothing else on the domain. The settings are in `wrangler.jsonc`, the
address is in `host/preview.env`.

It is the whole site, with one difference: search engines are asked not to list it, so it
never competes with cobble.video. Links to it still unfold with their picture.

It answers at cobble2.nerodyn.com too, to put it side by side with **cobble1.nerodyn.com**: the
site's first version (commit `da46f00`), on a Worker of its own called `cobble1`. Nothing here
deploys to that one, so it stays as it is. When nobody needs to compare any more, delete that
Worker in Cloudflare and take the `cobble2` line out of `wrangler.jsonc`.

Cloudflare adds its own visit counter to every page on nerodyn.com, so to these too. It isn't part
of the site, and it won't be there on cobble.video.

## Putting it live

### In the Next.js site Cobble has now (recommended)

This changes the home page and nothing else. The privacy, terms and support pages, `/gift`,
`/launch`, `/studio`, `/classic`, the waitlist and the unsubscribe links all stay as they
are. It was tried on a copy of the site on 28 December 2026 and every one of them answered.

1. Build it, then copy it into the site's `public` folder, leaving out what the site already has:

```bash
npm run build
```

```bash
rsync -a --exclude /privacy --exclude /terms --exclude /support --exclude /delete-data --exclude /404.html --exclude /favicon.ico --exclude /icon.svg --exclude /apple-icon.png dist/ ../website/public/
```

(`../website` is wherever the site is. `robots.txt` and `llms.txt` are replaced on purpose.)

2. Add this to `next.config.ts`, inside `nextConfig`:

```ts
async rewrites() {
  return { beforeFiles: [{ source: "/", destination: "/index.html" }], afterFiles: [], fallback: [] };
},
```

3. Deploy as usual. To go back to the old home page, take those three lines out.

The icons are left out because the site makes its own. For the app's icon in the browser
tab, put `public/icon.svg`, `favicon.ico` and `apple-icon.png` over the ones in the site's
`app/` folder.

### On its own

Any static host that can send part of a file works: put `dist/` online. (Safari won't play a
video it can't ask for in pieces. Vercel does this by itself, Cloudflare needs
`host/worker.js`.) Everything in `js/`, `img/` and `video/` can be cached for good: its address
changes when what is in it does. The addresses (`/privacy`, `/support` …) are the same as today's. The
waitlist, the unsubscribe links and the other pages above would be gone, so don't point
cobble.video at it while emails with those links are still out there.

## Links that carry a cut

Whatever is asked for goes into the address, so any version of the page can be shared:

| Link | Good for |
|---|---|
| `cobble.video/#15s` | A TikTok or Instagram bio: the whole thing on one screen |
| `cobble.video/#price-first` | “How much is it?” |
| `cobble.video/#no-pauses,punchy` | People who scroll fast |
| `cobble.video/#questions-before-price` | Any order you like: `-first`, `-last`, `-before-…`, `-after-…` |
| `cobble.video/#dark` · `#still` | Dark, or without motion |

The names are in `src/js/tokens.js`.

## Changing things

| To change | Edit |
|---|---|
| A price, a link, a question, a plan | `src/content/site.mjs` (the page, the ask bar and the search data follow) |
| The words of a section | `src/pages/home.mjs`. Each headline has a short version, for “make it punchier” |
| What the ask bar understands | `src/js/say.js`, and add the phrase to `tests/say.test.js` |
| What it answers | `src/js/ask.js` |
| The reel | `tools/assets.py` makes the videos and pictures; the cut times are in `src/content/reel.mjs` |
| The clips that play: the wall, the three kinds of video, the teaser | `tools/cut.py` cuts them; how long each clip is, for the page, is in `src/content/kinds.mjs` |
| The other videos' stills, the app's screens | `tools/cast.py` crops and packs them; which is which is in `src/content/cast.mjs` |
| The icon or the share card | `public/icon.svg`, then `node tools/icons.mjs` (and `node tools/icons.mjs card`) |

## What it does when something is missing

- **Without JavaScript**: every word, picture, price, answer and link, and the reel with the
  browser's own controls.
- **Less motion** (the phone's setting, or by asking): the same page, standing still. The
  videos play when you press them.
- **A slow line, a phone that saves data, a machine that can't keep up**: the wall's stones
  show stills, and cut at the same moments.
- **Without WebGL or a graphics chip, or on a phone held sideways**: the plain version of
  “How it works”. If the graphics give out halfway, the page changes over and keeps your place.
  (Test machines have no graphics chip: set `window.drawAnyway = true` before the page loads,
  the way `tests/browser.mjs` does, to see the live version there.)

---

Engineered by [Nerodyn](https://nerodyn.com).
