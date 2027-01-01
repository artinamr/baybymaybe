# tools/qa — headless-Chrome QA and image tools

Dev-only scripts used to verify the site and to make its images. Not site
code: excluded from ESLint (`eslint.config.mjs` → `tools/**`), never imported
by the app, never deployed.

They drive the machine's real Chrome on the real GPU
(`--use-angle=d3d11 --ignore-gpu-blocklist --enable-gpu`) through
`node_modules/puppeteer-core`, imported by absolute path
(`file:///C:/Nerodyn/baybymaybe/...`). Chrome is expected at
`C:/Program Files/Google/Chrome/Application/chrome.exe`.

## Before running anything

1. Build the PLAIN static export: `npm run build` (no base path). A Pages build
   (`NEXT_PUBLIC_BASE_PATH=/baybymaybe`) left in `out/` 404s every asset locally.
2. Serve it: `node tools/qa/serve.mjs out 3100` (run it in the background).
   Base URL: `http://127.0.0.1:3100`. It gzips like GitHub Pages, serves
   `404.html` for unknown paths, sends `no-store` and re-reads files, so a
   rebuild needs no restart. (`serve-out.mjs` and `python -m http.server
   3100 --bind 127.0.0.1 --directory out` also work but don't gzip, so byte
   counts look bigger than live.) To compare two builds, copy the old `out/`
   aside and serve both on different ports.
3. In Git Bash, any argument that starts with `/` (paths like `/work/`) must be
   run with `MSYS_NO_PATHCONV=1` or Git Bash rewrites it into a Windows path.
4. Write outputs to a scratch folder, not the repo (except image tools that
   are meant to write into `public/`).
5. **Never let a script reach the real form endpoint.** The form scripts mock
   `formsubmit.co` with request interception. Request interception makes the
   home page's 3D load very slowly (the intro may never finish in 90 s), so
   only use it on the pages whose form you test; check the home page without it.

## Verification

| Script | What it checks | Usage |
|---|---|---|
| `homecheck.mjs` | Home page loads, intro reaches `done`, `nd:*` marks, console errors and 4xx/5xx | `node homecheck.mjs <url> [width]` (`390` = phone emulation) |
| `pages.mjs` | Full-page screenshots of sub-pages with every reveal forced on; page height in screens; errors. Past 16,384 px (long pages on a phone) Chrome's capture repeats the top of the page: a capture limit, not the page | `node pages.mjs <base> <outDir> <w> <h> "/a/,/b/"` |
| `kbd.mjs` | Keyboard walk: Tabs through a page, flags focus stops that are invisible, off-screen or covered. It waits for `data-intro` to be absent or `done`, which /404.html never reaches (it times out there; walk the 404 with a copy without that wait) | `node kbd.mjs <url> [tabs] [w] [h] [shotDir]` |
| `axe.mjs` | axe-core (WCAG 2.2 A/AA tags) on a list of pages with every `[data-rv]` reveal forced on: each violation's rule, impact, count and first targets, then a TOTAL; exits 1 on any violation. Under 600 px wide it emulates a phone. Round 30's bar: TOTAL 0 on every sub-page at 1440 and 390 | `node axe.mjs <base> "/a/,/b/" [W=1440] [H=900]` |
| `overflow.mjs` | Can any page be dragged sideways at 320 / 375 / 414 / 768? Exits nonzero on overflow | `node overflow.mjs <base> [comma-separated paths]` |
| `work.mjs` | Work filters; all three demo flows on desktop/phone; real touch swipes; reduced motion. Blocks network mutations | `node work.mjs <base> <scratch-output-directory>` |
| `story.mjs` | `/story/`: the door, starting in silence, wheel, settling on a composed frame, arrow keys, a part's label on hover, play/K, the last words waiting for the paper, the film watched again by the keys, back to the top from the foot of the page; a film that can't be had; "Rather read it?"; reduced motion; the transcript and its source in the HTML; the picture at the window's edge, nothing moving sideways, and the line on the bar pulled, pressed and moved by keys (with the browser's real scrollbars); a phone: the line under a finger, words in the picture whole; the start screen from 2560 down to 320 x 200 (400% zoom): all of it seen and pressed. Exits nonzero on a FAIL. Imports `puppeteer-core` by name and picks the browser by platform (`CHROME=` overrides) | `node tools/qa/story.mjs <base> [part 1 to 6]` |
| `film-player.mjs` | The story film's player on the real GPU: the start screen (what comes when, the lamp in the hand, the way in without a seam, also with the processor four times as slow); how the film opens by itself, and says once what moves it; the frame on the screen is the frame wanted at every rest; hard scrolling on and back (share on time, gaps, how old the oldest); leaps; the living rest; that by night it stands when the reader stops, and from "Let go of the wheel." on goes on by itself, and what keeps it; that one stroke of a finger goes on to the next composed frame, up as well as down, on a phone and on a laptop that takes touch, and that a finger on Play, Pause, the sound or a chapter's point does that and nothing else; the sharp stills; how little the page lays over the film (dust, the lean, grain, the lamp in the hand), and that the lamp doesn't shimmer on lattices and spokes as the camera goes by; never an empty picture (window resized, slow line); a first visit at 20 Mbit/s; which of the film's two sizes a window or a line gets; the video alone, a decoder taken back, no WebGL, reduced motion. Says how busy the machine already was. With stand-in footage (`tools/film/standin.py`) it reads the frame's number off the screen | `node tools/qa/film-player.mjs <base> [door,opens,rests,scroll,jumps,alive,letgo,holds,touch,ends,still,quiet,shimmer,black,first,lean,fall]` (`SOUND=1`: with the score playing) |
| `film-units.mjs` | The story film's small sums, no browser: the living rest's curve, the lamp in the hand, one picture when it stands, the scroll-to-seconds road both ways, the footage's map against the score's script, the counters and what is heard with them, the timeline and its length, and the whole film going by itself at five screen rates | `node tools/qa/film-units.mjs [film.json]` |
| `film-clock.mjs` | What a reader can do to `/story/`, on the real clock and the real Lenis but without a browser (`film-page.mjs` pretends the window), in about ten seconds: past the film's end by wheel, finger, Tab, keys and links, and back up into it; the window given another size; keys tapped and held; the picture dragged; the line on the bar pressed, pulled and let go outside; what glides through the page by itself (back to the top, links, a phone's own ways) arrives at 60, 120 and 144 pictures a second; a finger's tap on a control is only that; left anywhere it comes to rest. `STORY=<folder>` runs it on another state of the project | `node tools/qa/film-clock.mjs` |
| `film-firefox.mjs` | The story film in Firefox (Mozilla's own copy, unpacked anywhere: `FIREFOX=<firefox.exe>`): five places held against Chrome's pictures, each stream it takes; no errors; the way in and a scroll (a Firefox without a window draws 32 frames a second at the most, whatever it has to do) | `node tools/qa/film-firefox.mjs <base> [av1,h264]` |
| `film-faults.mjs` | The story film when things go wrong. Without a base, no browser, a few seconds: a file that isn't there or never comes, a decoder that dies or falls silent. With one, in Chrome, on a film that has its plain video: the film's own script missing, no decoder, no card, no video, a decoder or a card lost in the middle, the line gone under the plain video (for a while, for good), a browser that loads nothing of a video before it is told to play (an old iPhone), what only a phone has, pretended (the ring switch, a screen that goes dark, a call), a page that nobody sees (opened behind another one; put away while it loads, or in the middle of the film, and the line with it; all of it broken meanwhile), "Rather read it?" pressed early, sent to the end from far away, off to another page and back (`back`: serve with `--keep`) | `node tools/qa/film-faults.mjs [<base> [chunk,door,words,takes,away,phone,behind,pocket,silent,gap,broke,read,end,back]]` |
| `film-sound.mjs` | The story film's score, played into a file as fast as the machine can (an offline audio context, no loudspeaker): every event is heard over what is there before it, the seasons of the year are where the picture has them, the turn is silent, nothing clips, and how loud it all is | `node tools/qa/film-sound.mjs [--how played\|pace\|fast\|stops\|back\|jumps] [--from s] [--to s] [--wav file] [--film film.json]` |
| `story-words.mjs` | The contrast of every word on `/story/` against the picture behind it, through the whole film (4.5 to 1, large type 3 to 1), and the weakest moment of every line, to set the ground behind a card by | `node tools/qa/story-words.mjs <base> [part/of] [step] [W] [H]` |
| `story-jolts.mjs` | `/story/` played frame by frame: any frame that differs far more from the last than its neighbours do (a cut, a flash, something that snaps), and dark things sweeping past the lens | `node tools/qa/story-jolts.mjs <base> [from] [to]` |
| `heroclash.mjs` | Hero on phones: description × actions × counter collisions at 8 phone sizes | `node heroclash.mjs <base> [WxH,WxH]` |
| `ctafit.mjs` | Hero actions fit on narrow phones; document width equals viewport | `node ctafit.mjs <base>` |
| `menu.mjs` | Home phone menu: inert when closed, focus in, Tab wrap, Escape, focus back | `node menu.mjs <base>/` |
| `qa3.mjs` | Sub-page phone menu; contact form (project needs a description, subjects, success); MOCKED endpoint | `node qa3.mjs <base>` (its third block hits the home page with interception — see note 5; `qa3b.mjs` does that part without it) |
| `qa3b.mjs` | Home phone menu items, "On this page" jump, desktop nav hrefs | `node qa3b.mjs <base>` |
| `submenu.mjs` | The sub-pages' phone menu as a thumb meets it: REAL taps (touch events, so hit-testing counts), the sheet equals the viewport, every link's centre hits it, the current page marked, 44 px Menu and Close targets, aria-expanded/aria-controls, the page behind does not move, Escape and focus back, a tap on a link navigates. 14 pages × 390/375/320/768; exits nonzero on a failure | `node submenu.mjs <base> ["/a/,/b/"] ["390x844,320x568"]` |
| `formpaths.mjs` | The contact form's failure paths with a MOCKED endpoint: validation per field, project description, server 500, `success:false`, 15 s timeout, retry, honeypot | `node formpaths.mjs <base>` |
| `formux.mjs` | The form's round-30 behaviours with a MOCKED endpoint: a missing vs an incomplete email, the message only on leaving for another field, focus after an error (Send), a success (the thank-you) and "Send another" (the name, name and email kept), the address in the thank-you, required flags, phone keyboard hints, a long address at 320 px, the footer form on /faq/. 26 checks; exits 1 on a failure. It expects the form's exact wording: change both together. Last run: 26/26 on u5-contact's head (the merged form is the same file) | `node formux.mjs <base> [shotDir]` |
| `nowebgl.mjs` | The home page with WebGL off, then on the GPU at `/#work` and at `/`: intro done, a canvas or not, the three Work covers loaded (lazy since round 30), errors. One line per case; read them (no exit code) | `node nowebgl.mjs <base>` |
| `qa2.mjs` | Round-16 home QA: audit jumps, validation, success, error + mailto; MOCKED endpoint. Its nav section predates the round-17 nav (page links) — update the labels before relying on it | `node qa2.mjs <base> <outDir>` |
| `reduced.mjs` | `prefers-reduced-motion: reduce`: intro, desktop audit jump and wheel, phone menu chapter jumps, errors; exits nonzero on failure | `node reduced.mjs <base>/ [shotDir]` |
| `footglide.mjs` | Auto-framing near/inside the footer leaves a reader alone | `node footglide.mjs <base>/` |
| `auditland.mjs` | "Free audit" lands `#contact` exactly under the nav (desktop, phone, tablet) | `node auditland.mjs <base>/` |
| `anchor.mjs` | In-page anchor landings (FAQ topics, legal sections) | `node anchor.mjs "<url>|<id>" ...` |
| `hitcheck.mjs` | Footer links actually receive clicks (nothing overlaps them) | `node hitcheck.mjs <base>/` |
| `vitals.mjs` | LCP (+FCP), CLS and INP (longest tap) per page under Lighthouse-like mobile throttling (150 ms, 1.6 Mbps, CPU ×4), cold profile per run; `ONLY=/a/,/b/` limits pages | `node vitals.mjs <base> [runs]` |
| `live.mjs` | The deployed site: every page's status, 404, head tags, home load, markers, errors (read-only) | `node live.mjs` |
| `twcheck.mjs` | Would the files you changed add or drop a rule in the site's global CSS? Tailwind v4 makes a rule for every word in the project that is a utility's name, in comments, Markdown, tools/ and untracked files too (CLAUDE.md gotcha 18). It runs the build's own scanner and compiler on the project as it was at `<rev>` and as it is now (working tree and untracked files) and lists the utilities added or dropped; exit 1 if any. Seconds, no build, no browser. Checked in round 30 against the merged build's CSS: 34 utilities, all agree | `node tools/qa/twcheck.mjs [rev=HEAD] [css=app/globals.css]` (from the repo root) |
| `../../scripts/copy-guard.mjs` | The writing rules on the built site: em dashes and spaced en dashes anywhere visible (fail), stock phrases, US spelling, sources and photo credit in articles (fail), alt text (fail), long titles/descriptions and h1 count (warn). Runs inside `npm run build` | `npm run check:copy` |

## Film, performance and pixel identity

| Script | Purpose | Usage |
|---|---|---|
| `domstills.mjs` | Frozen stills of the film from any build (`?at=F&freeze=1`), for pixel diffs | `node domstills.mjs <base> <outDir> "F,F" [W] [H] [extraQuery] [settleMs]` — settle ≥ 9000 |
| `pixdiff.mjs` | Pixel diff of two still sets (mean, % > 8/255, max) + heat maps | `node pixdiff.mjs <dirA> <dirB> [heatDir]` |
| `film.mjs` | Stills of the home film at any film times in ONE page load (about 2 s a frame); `live` leaves time running. Needs `window.__nd` (a development build, or the `?at=` it passes) | `node film.mjs <base> <outDir> "F,F,a..b:step" [W] [H] [extraQuery] [hold] [live]` |
| `scrollfilm.mjs` | The film IN MOTION: a real wheel scroll recorded frame by frame, with every frame gap over 34 ms and any canvas resize | `node scrollfilm.mjs <base> <outDir> <fromF> <toF> [screens/s] [W] [H] [nth]` |
| `filmgpu.mjs` | GPU time per pass along the film, one page load, about 2 s a point | `node filmgpu.mjs <base> "F,F,..." [dpr] [W] [H]` |
| `scrollhitch.mjs` | A real wheel scroll through the shatter on a fresh profile; counts long frames | `node scrollhitch.mjs <url> <fast\|warm> [steps] [dy] [stepMs]` |
| `perfab.mjs` | In-page A/B of GPU ms/frame per pass (`?perf=1` timer queries). Its `dpr` sets only the device scale factor: StageCanvas still caps the canvas at 1.3 (the first quality tier), so a "1.5" run renders at 1.3 unless the URL also carries `&dpr=` | `node perfab.mjs <base> "F,F" <flagA\|base> <flagB> [rounds] [dpr]` |
| `homestills.mjs` | Frozen stills of the WHOLE home page: the film at 15 film times (domstills' names), the Work and Process sheets (`p_work_*`, `p_process_03`), Let's talk (`p_audit_05`) and the footer's top and end; the live clock hidden; three tries per shot. ~5 min per size | `node homestills.mjs <base> <outDir> [d1440,m390] [settleMs=9000]` → `<outDir>/d1440/*.png`, `<outDir>/m390/*.png` |
| `homeload.mjs` | Home page load A/B on the real GPU: rounds interleaved, a fresh Chrome profile each, loaded cold (a first visit: HTTP and shader caches empty) then warm (a return visit). Medians of FCP, LCP, loader gone (`data-intro` = `run`), intro done, every `nd:*` mark, DCL and load, TBT and the longest task up to intro done, CLS, heap, requests and bytes by type. `fast` = 1440×900 unthrottled; `mobile` = 412×823 @1.75, 150 ms RTT, 1.6 Mbps, CPU ×4. `OUT=runs.json` keeps every run | `node homeload.mjs <baseA> <baseB> [rounds=3] [fast\|mobile] [path=/]` |
| `homecls.mjs` | Where the home page's layout shift comes from: every `layout-shift` entry with its time, value and source elements, on `homeload.mjs`'s phone profile, cold then warm, two builds alternating. In round 30 every shift was `#stage-frame`'s intro animation | `node homecls.mjs <baseA> <baseB> [rounds=2]` |

"Nothing visual changed" is proven with `domstills` + `pixdiff` between the
previous build (copy `out/` aside first) and the new one: max ≤ 2/255. For
the whole home page (round 30's bar), `homestills.mjs` on both builds at
both sizes, then `pixdiff.mjs` per size: every shot max ≤ 2/255 and 0% of
pixels over 8/255. On `m390` the footer signature's timed glint may differ
in a thin sliver at the bottom left of `p_footer_end` (master against
itself does the same): check its heat map. Speed claims come only from
interleaved `homeload.mjs` runs (3 or more rounds), reported as medians
with every run's spread; on a shared machine the desktop numbers move by
a few hundred ms from round to round.

## Images

| Script | Makes | Usage |
|---|---|---|
| `still.mjs` | Film stills: the film alone (`render=1`), frozen at film time F, settled | `node still.mjs <base> <outDir> "3.72,4.9" [W] [H] [dpr] [settleMs]` — 1440×900 @1.667 → 2400×1500; 1680×770 @1.4286 → 2400×1100 (24:11 banners) |
| `svcimg.py` | The service images: wide banners + 4:5 crops centred on the subject | `python svcimg.py <stillsDir> [outDir]` (expects `stillsDir/stills_wide/F*.png` and `stillsDir/stills_svc/F*.png`) |
| `covers.mjs` | Work covers: each case study's live demo in its browser frame at exactly 16:10 (the enquiry desk advanced one step) | `node covers.mjs <base> <outDir>` |
| `coverwebp.py` | Converts every PNG in a folder to a 2400×1500 WebP — **only keep the three cover PNGs in that folder** (it converts everything it finds) | `python coverwebp.py <pngDir> public/work` |
| `tallcover.mjs` + `tallwebp.py` | The 4:5 phone-frame cover for the home page's tall work card | `node tallcover.mjs <base> operations-portal <out.png>` then `python tallwebp.py <out.png> public/work/operations-portal-tall.webp` |
| `sheet.py`, `crop.py` | Contact sheets and crops of screenshots, for reviewing at a readable size | `python sheet.py out.png <cols> <thumbW> a.png b.png ...` / `python crop.py in.png out.png <y0> <y1>` |
| `ogcards.mjs` | The share cards `public/og/<name>.jpg` (1200×630): kicker, title, the page's photo or the mark, in the site's own Inter. Keep its list in step with the pages' `ogCard(...)` calls. `ONLY=name,name` redraws just those | `node ogcards.mjs <base> [outDir]` (plain build served) |
| `blog.mjs` | The blog's interactions: search (and glossary hits), topics, the "What are you deciding?" panel, a term's hover definition, time left, the phone's contents bar, the glossary filter. Exits nonzero on a failure | `node blog.mjs <base> [shotDir]` |

Order for covers: build → serve → `covers.mjs` → `coverwebp.py` → `tallcover.mjs`
→ `tallwebp.py` → rebuild (the images are copied into `out/` at build time).

## Several sessions on one machine (round 30)

| Script | Purpose | Usage |
|---|---|---|
| `slot.mjs` | Runs a heavy command (a build, `tsc`, `eslint`, any script here that opens Chrome, the python image tools) only when one of two machine-wide slots is free and about 700 MB of RAM is (after two minutes of waiting for memory it goes anyway). Locks in `C:/Nerodyn/wt/locks`; a lock whose process is gone, or older than 45 min, frees itself. `SLOT_LANE` names the holder, `SLOT_WAIT_MIN` (default 8) the wait; exit 75 = no slot came free: run it again | `SLOT_LANE=<name> node tools/qa/slot.mjs <command and args>` |

In Git Bash an argument that starts with `/` still needs `MSYS_NO_PATHCONV=1`
in front of the whole line (`MSYS_NO_PATHCONV=1 node tools/qa/slot.mjs node
tools/qa/pages.mjs ... "/work/"`). Some scripts drop screenshots into the
current folder: run them from a scratch folder, not the repo.

## Shell gotchas on this machine

- Never run `python -` (reading a script from stdin hangs). Write the script to
  a file and run `python file.py`.
- Heredocs in Git Bash break on apostrophes inside the content: write files
  with the editor tool instead of `cat <<EOF`.
- The browser pane in the desktop app pauses `requestAnimationFrame` while it
  is hidden — the intro stays at `wait` there. Time things in headless Chrome.

## The concept websites (tools/showcase/, round 21)

| Script | Purpose | Usage |
|---|---|---|
| `../showcase/import.py` | Copy the three concept websites from the client's folders into `public/sites/<slug>/`: trimmed, photos recompressed, every page `noindex`, visible em dashes rewritten. Never hand-edit `public/sites` | `python tools/showcase/import.py [slug ...]` |
| `../showcase/shots.mjs` | Screenshots of the hosted sites for their case studies (first screens, every page, phones, features in use) | `node tools/showcase/shots.mjs http://127.0.0.1:3100 <scratch> [slug,slug]` |
| `../showcase/webp.py` | Those PNGs into the WebPs and covers in `public/work/` | `python tools/showcase/webp.py <scratch> [slug ...]` |
