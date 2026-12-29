# The story film's player: where everything stands

Kept up to date at every stop. Last written: 29 December 2026, 15:25 (NZ), in the middle of the day's work.
The same text is in git as `tools/film/workshop/player.md`.

## What this is

The page `/story/` of the site shows a film of 160 seconds, "The quiet leak".
The pictures are drawn beforehand in Blender by somebody else (the
coordinator's notes: `C:/Nerodyn/story-film/NOTES.md`). This work is
everything that plays them: scroll moves the film forwards and back, the words
lie over it, a light follows the reader's hand, the score is made live. It
replaces the older film that was drawn live with three.js; the new page uses
no three.js at all.

It plays today with a preview of the real film (called m2: 15 pictures a
second, 640 wide). When the real one is there, one command encodes it and
nothing in the page has to change.

## Where everything is

| What | Where |
|---|---|
| The code | `C:/Nerodyn/wt/story`, a git worktree, branch `story/film`. The coordinator pushes it; nobody else does. |
| The page | `app/story/` (page, layout, `story.css`), `components/story/StoryFilm.tsx`, `StoryBar.tsx`, `Transcript.tsx` |
| The words | `content/story.ts`; when each card stands: `components/story/timeline.ts` (`CARDS`, `STOPS`, `LIGHT`; every card has its own `ground`) |
| When things happen in the picture | `components/story/film/script.ts` (`SECONDS`, `COUNTS`, `HOURS`), for the counters and the score |
| The player | `components/story/film/`: `run.ts` (the frame loop), `player.ts` (what is fetched, decoded, shown), `decode.ts`, `shelf.ts` and `line.ts` (fetching), `picture.ts` and `glsl.ts` (drawing), `door.ts` and `sway.ts` (start screen and its lamp), `sharp.ts` (sharp stills), `creep.ts` (the slow drift at rest), `audio.ts` (the score), `clock.ts` (scroll) |
| The encoder | `tools/film/encode.py` (`--help` tells all); test footage: `tools/film/standin.py` |
| The checks | `tools/qa/film-player.mjs`, `film-units.mjs`, `film-sound.mjs`, `story-words.mjs`, `story.mjs`, `axe.mjs`, `twcheck.mjs` |
| The document of the whole thing | `docs/STORY.md` |
| Test films, builds, screenshots | `C:/Nerodyn/story-film/player/` (12 GB, not in git; all of it can be made again) |
| Its scripts, also in git | `tools/film/workshop/` (copied there by `player/save.sh`) |

## Start it and look at it

After the laptop was off no server is running (while the day's work goes on, 3140, 3147 and 3149 are). In Git Bash or PowerShell:

    cd C:/Nerodyn/wt/story
    node tools/qa/serve.mjs C:/Nerodyn/story-film/player/demo5 3140 --over C:/Nerodyn/wt/story/public

Leave it running and open http://127.0.0.1:3140/story/ in Chrome. That is a
finished build (`demo5`) with the film that lies in `public/story/`.
`?at=20.27` lands on a place (screens of scroll, 0 to 29.6), `&freeze=1` holds
it still, `&hud=0` hides the words, `&codec=av1|h264|tape` picks the stream.

The other servers, for the checks: `bash C:/Nerodyn/story-film/player/serve.sh <port>`

| Port | Shows |
|---|---|
| 3140 | what the coordinator looks at: the last build that passed, with m2 |
| 3145 | the newest build (`demo4`) with a test film that has the sharp stills |
| 3146 | the newest build with the numbered stand-in film, 60 a second (for measuring) |
| 3147 | the newest build with m2 |
| 3149 | the newest build with m2 at 30 a second and the newest stretch from the farm in it (g1, later g2) |
| 3144, 3148 | the player alone, straight from its TypeScript, no build needed |

From nothing but the git branch (another machine):

    npm ci
    python tools/film/standin.py --out D:/film/standin
    python tools/film/encode.py --quick --frames D:/film/standin/picture.mkv --depth D:/film/standin/depth.mkv --meta D:/film/standin/meta.json
    npm run build
    node tools/qa/serve.mjs out 3140 --over public

(Python 3.14 with numpy and Pillow; ffmpeg where `FFMPEG_DIR` says, or in
`C:/Nerodyn/tools/ffmpeg`.)

## The commands

A new build for 3145 to 3147 (one to three minutes; a new film needs none):

    bash C:/Nerodyn/story-film/player/rebuild.sh

Give 3140 that build, once it has passed its checks:

    cd C:/Nerodyn/story-film/player && rm -rf demo5 && cp -rl demo4 demo5

A preview from the farm (names as in m2; three to four minutes):

    python -B C:/Nerodyn/story-film/player/m2/link.py
    bash C:/Nerodyn/story-film/player/m2/enc.sh

It lands in `player/m2/site/story` (port 3147). Newer stretches at 30 a second (a folder
with `c/` and `z/`, its pictures hard-linked from the farm) go over it with

    python -B C:/Nerodyn/story-film/player/g1/link30.py <folder first ...>
    bash C:/Nerodyn/story-film/player/g1/enc.sh          (eight minutes; port 3149)

To show a preview on 3140, copy
`film`, `door` and `film.json` from there into `C:/Nerodyn/wt/story/public/story`.

THE REAL FILM (about an hour for all four streams):

    cd C:/Nerodyn/wt/story
    python tools/film/encode.py --fps 60 --frames DIR --depth DIR --way DIR --way-depth DIR --door DIR --rest DIR --meta C:/Nerodyn/story-film/film.meta.json --work DIR

It writes `public/story/`. Then take the three lines for `/public/story/` out
of `.gitignore` and commit the film once (about 280 MB). Which sharp stills are
wanted, and their names: the same command with `--rests` added (it needs `--frames` too), or, without any
pictures, `python -B C:/Nerodyn/story-film/player/restlist.py`: 34 of them, confirmed by the coordinator.

The checks, one at a time (a minute or less each; one browser at a time):

    node tools/qa/film-units.mjs
    node tools/qa/film-player.mjs http://127.0.0.1:3147 rests,door
    node tools/qa/film-player.mjs http://127.0.0.1:3147 scroll          (also: jumps, first, fall, still, alive, black, lean)
    node tools/qa/film-sound.mjs
    FROM=2.7 TO=4.2 node tools/qa/story-words.mjs http://127.0.0.1:3147 1/1 0.1 1440 810
    MSYS_NO_PATHCONV=1 node tools/qa/axe.mjs http://127.0.0.1:3147 "/story/" 1440 810
    node tools/qa/twcheck.mjs ; npx tsc --noEmit ; npx eslint components/story app/story

`still` needs 3145, numbers read off the picture need 3146.

## Finished

- The player with everything the brief asked for: two codecs in two sizes, a
  lighter film for small windows and slow lines, posters that stand in at once,
  cross-fades between two pictures, depth under the pointer, the light in the
  hand, dust, dither, the slow drift at a rest, sharp stills on big screens,
  hover labels, a plain `<video>` where the browser can do no better, the
  transcript where nothing works.
- The start screen with the lamp that hangs from the pointer (65 pictures),
  and the way in of four seconds.
- The words as approved on 29 December (15 changes taken, "Get a quote" on the
  phone), all card times, all rests (34 stills). Every card stands long enough
  to be read when the film plays itself (4.81 minutes in all).
- The film opens by itself: the way in runs on to the first composed frame,
  then a thread of light says "Scroll". Pause stands on that very picture.
- The sound of a year going by, in step with the tree in the picture.
- The click on "Start" does next to nothing now, and nothing is drawn for the
  first time while the film runs: all of it is rehearsed behind the start
  screen, unseen (`run.ts` `rehearse`).
- The score: heard over its own pad now, timed to m2's pictures, made ready
  behind the door so that the click on "Start" doesn't hold the page up.
- The encoder, its document, the checks.
- m2 on 3140, with the build of 29 December, 00:31 (commit c0bda63). The newest build is on 3147.

## Exactly where it stands (29 December, 15:25)

All of the day so far is committed. `farm/g2` came home at 13:56: the bright
half again (90 to 160 s, 30 a second) with the new day grade, louvres that
stand still in the year, and a wave of turning tiles with other customers'
names. It is in the player on port 3149 (`player/g2`, linked by `g1/take.py`,
then `g1/link30.py player/g2` and `g1/enc.sh`).

Done on it:
- Flashes (`m2/flash2.py <folder> 30`: in real seconds, at the page's true
  speeds, from `m2/played.mjs`): no part of the day flashes as a whole, not at
  the fastest wheel either. Point by point the busiest place is the camera's
  swing from 142.3 to 143.6 s, past the wall's bars of sun (6 a second); told
  to the coordinator with the four smaller ones (99.7, 106.8, 118.5, 131.4 s).
- Every card's ground, set new for the day (`ground` in `timeline.ts`: 0.12 to
  0.4, before 0.25 to 0.5); the bar's and the top's by day half as strong as
  before; the last evening has a warm dark of its own (`data-st-dusk`,
  `story.css`). Titles 6.4 to 1 or more, lines 6.9 or more, at 1440 by 810.
- The wave's run of china falls on the tiles as they stand again.

- The night's cards measured without any ground (`harness/ground.mjs`): what
  needed most were two lamps going by behind "Sam's message" (30.1 to 31.1 and
  32.9 to 33.4 s). In the film they now go up out of the picture; that card's
  ground (0.67 in `timeline.ts`) can then be about 0.4: to be measured on the
  next preview. "It only runs while you do." got 0.62; "You reply at 9:13am."
  goes at 42.6 s, before the pile comes in behind it.
- One edge of evening sun climbs over the person from 148.8 (feet) to 150.4 s
  (face), as they press the lamp: a chord goes up with it (`LAST_SUN` in
  `script.ts`, `sunlight` in `audio.ts`, a check in `film-sound.mjs`).
- The encoder takes the folders as the final render leaves them: the way in's
  `n04000` beside the film's `00000`, depth in another folder, JPEG XL too.

The coordinator's next pictures (the whole film, 30 a second) have a calmer
wall, petals over the floor from 151 s, the first sun running down over the
person at 95.6 to 98 s, the lamps and the evening edge above.

Asked for on 29 December at 15:00, being worked on:
1. AV1 with 10 bits straight from the 16-bit plates (`develop(read16(path),
   when(name))` of the farm's `tools/develop.py`, no JPEG between): is it taken
   by Chrome, Edge and Firefox, how fast is it here, does the dark have fewer
   steps for the same bytes?
2. The encoder goes on stretch by stretch as the final frames arrive over five
   days, so that finished stretches can be seen in the player.

## Half done

- The whole run of checks on the newest build. Done on it: units, opens, the
  first five screens of a first visit, rests, first, fall, alive, black, lean,
  `story.mjs` 1 to 3. Door, scroll and jumps too, on a
  quiet machine at 13:55. Still to run: still, axe, the whole score, and all of
  it once more on the last build.
- Not looked at again since the last changes: the reminder's card at small
  windows, the platform card on a phone.

## Still wrong

In the player:
- Under a very full machine (Blender drawing) the browser itself drops frames;
  nothing in the player's hands was found for it.

In the preview m2 (the coordinator knows, or will be told with the list):
two hanging lamps behind the words (16 to 20 s, 35.6 to 36.6 s), the red badge
that flickers from 57 to 58 for one picture each time an email lands (77 to
82 s), a board that shows "A YEAR" cut off for half a second (70 s), the
lamp's picture and the way in's first one in two different grades, the year
going by in hard flickers of light (138 to 140 s).

## The next five steps

1. The coordinator's answer about the swing at 142.3 s; the next pictures.
2. All checks one after another on the newest build, on a quiet machine; then
   that build on 3140.
3. The whole film's preview when it comes: flashes first, then everything
   (words against pictures, the transcript's scenes, the sound against the
   events, the dark band over the sunset at 155.5 s).
4. The final film: the command above, about an hour; the list of stills; then
   `.gitignore`, the commit, 3140.
5. The last report to the coordinator.

## Rules that hold

- Work only in `C:/Nerodyn/wt/story` and `C:/Nerodyn/story-film/player`. Commit
  on `story/film`; never push, never touch `master` or
  `C:/Nerodyn/baybymaybe`, nor the home page's files. The rest of
  `C:/Nerodyn/story-film` belongs to others: look, don't change.
- No em dashes in any words on the page; plain New Zealand English (the build
  fails otherwise). The words themselves are the owner's: not a word changes.
- One browser and one encode at a time: the machine draws the film as well.
- Never send the site's real form in a test. No money is spent.
- Nobody's name or email in any file.

## Traps that cost time

- `python -` with a here-document hangs in this shell, always. Write a file, run it.
- When memory runs out (Blender holds up to 16 GB of the 37 there are) a build fails half way and says so only in `player/build.log`; `demo4` then stays the old one. Look at its time (`stat demo4/story/index.html`).
- Paths that begin with `/` as an argument need `MSYS_NO_PATHCONV=1` in Git Bash.
- `encode.py` writes to `public/story` unless `--out` says otherwise: always say so for a test.
- `tools/meta.py` in the film's own tools writes to whatever its first argument is. Don't try it out.
- Tailwind makes a rule of every word in the repository that happens to be one of its names, comments included: `twcheck.mjs` before every commit.
- Speeds are only worth something on a quiet machine: `node C:/Nerodyn/story-film/player/harness/load.mjs` says how busy it is.

## Numbers so far (this laptop, 1920x1080)

- The wheel at the film's top speed, sixty pictures a second in the film: 144
  pictures a second shown in turn, a frame every 16.7 ms, the worst 17.5, none
  late (machine 7 to 11% busy).
- A leap anywhere: the right picture after 134 ms (95% under 248, worst 255).
- First visit at 20 Mbit/s: words after 1.0 to 1.5 s, ready to start after 1.8 to 2.9 s.
- Drawing a frame costs the graphics chip 2.3 to 3 ms; textures 259 MB at most.
- 60 a second, stand-in: H.264 127 MB, AV1 133 MB, before the target weights
  of the final (112 and 70 MB, and 45 and 30 MB for the lighter ones).

## The workshop's scripts worth knowing

| Script | Does |
|---|---|
| `rebuild.sh`, `serve.sh`, `save.sh` | build, servers, copy into git |
| `m2/link.py`, `m2/enc.sh` | a preview from the farm, encoded |
| `m2/sheet.py`, `m2/strip.py`, `m2/crops.py` | the preview's pictures side by side, with their times |
| `m2/blinks.py`, `m2/flash.py`, `m2/flash2.py` | what shows for one single picture; whether light flashes more than is safe (the second in real seconds, as played and as scrolled) |
| `g1/take.py`, `g1/look.py`, `g1/wavestrip.py`, `g1/strips.py` | a farm folder into the preview; its pictures side by side; something that travels; how light it is behind the bar and the words |
| `g1/link30.py`, `g1/enc.sh`, `g1/slit.py`, `g1/sunmodel.py` | newer stretches into the preview; the year as one picture; the sun's way reckoned |
| `harness/firstpaint.mjs`, `joingpu.mjs`, `layers.mjs`, `painted.mjs` | what a browser has to learn to draw on a first visit, where, and which layer it is |
| `harness/watch.mjs`, `opening.mjs`, `walk.mjs` | the film playing itself; its pace at the start; the page as a stranger sees it |
| `restlist.py` | the 34 stills, to the millisecond |
| `harness/page.mjs` | screenshots of the page at places in the film |
| `harness/ground.mjs` | how dark the soft ground behind a card must be |
| `harness/ceiling.mjs`, `present.mjs`, `longgaps.mjs`, `thin.mjs` | where time goes while scrolling |
| `harness/clicksound.mjs`, `attachprof.mjs`, `audioearly.mjs` | what the sound costs at the click |
| `harness/truth.mjs`, `truth.py` | the page's pictures against the drawn ones |
| `harness/load.mjs` | how busy the machine is |
| `at.mjs`, `cardtimes.py`, `reading.mjs` | scroll to seconds and back; the cards' times; time to read |
| `wavband.py` | how loud a recording is, band by band |
| `mkrest.py`, `door/enc2.sh` | the test film with sharp stills |

The rest were tries, kept for the record. The numbered `edit*.py` are not
copied: each made one change, and the change is in the commits.
