# The story film's player: where everything stands

Kept up to date at every stop. Last written: 29 December 2026, 01:15 (NZ), stopped for the night: no server is running.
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

After the laptop was off, no server is running. In Git Bash or PowerShell:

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

It lands in `player/m2/site/story` (port 3147). To show it on 3140, copy
`film`, `door` and `film.json` from there into `C:/Nerodyn/wt/story/public/story`.

THE REAL FILM (about an hour for all four streams):

    cd C:/Nerodyn/wt/story
    python tools/film/encode.py --fps 60 --frames DIR --depth DIR --way DIR --way-depth DIR --door DIR --rest DIR --meta C:/Nerodyn/story-film/film.meta.json --work DIR

It writes `public/story/`. Then take the three lines for `/public/story/` out
of `.gitignore` and commit the film once (about 280 MB). Which sharp stills are
wanted, and their names: the same command with `--rests` added.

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
- All card times the coordinator gave, up to his message about "Let go of the
  wheel." and "What it can't answer" at the lower left. Every card stands long
  enough to be read when the film plays itself (4.79 minutes in all).
- The score: heard over its own pad now, timed to m2's pictures, made ready
  behind the door so that the click on "Start" doesn't hold the page up.
- The encoder, its document, the checks.
- m2 on 3140, with the newest build (29 December, 00:31).

## Exactly where it stopped (29 December, 01:15)

The code on `story/film` is whole: it builds, the units pass, nothing is half
changed. Build `demo4`/`demo5` is commit c0bda63 (one card stands 0.02 screens
later in the code since: 88430a9). Two things were begun and are not in the code:

1. **The work at the start, cut into small pieces.** To give the browser the
   room's echo takes 42 ms at one go (170 to 290 ms on a processor four times
   slower), and the start screen's lamp stands for that long. The change is
   written but NOT RUN: `player/todo-166-echo.py` (in git: `workshop/`). It cuts
   the echo to the 3.1 s that are heard, in two pieces of 13 ms, and does them,
   and the making of the sound's context, at the moments the lamp turns, when
   nothing moves. Run it once, then tsc, `film-units`, `film-sound`, `door`.
   Also found (`harness/clicktrace.mjs`): the click on "Start" is 104 ms of work
   at a fourth of the speed (26 here), a third of it the scroll library being
   made (`clock.start`, `new Lenis`) and two forced layouts. Make Lenis behind
   the door, stopped; read before writing; set `data-st-in` last.
2. **The sound of the year** (only thought out): one table in `script.ts` with
   the second each season begins. Summer: cicadas (noise round 4.8 and 7.4 kHz,
   pulsing 29 times a second). Autumn: a gust, and leaves as dry small clicks
   going left to right. Winter: low wind, thin rain, the pad's filter nearly
   shut. Spring: a few bird calls (short gliding tones). Under them four chords
   that come home (F, D minor, B flat minor, C, F), and twelve bells, one a
   month, falling in autumn, rising in spring, the last where the year is round.
   Everything follows the film's own seconds, so it runs back too; no random
   bells of the kept customers during it.

The score as it is: 30 and more events 4 to 42 dB clear of what they come out
of, -24.9 LUFS on average, peak -1.8 dB (`film-sound.mjs`, all pass). It could
be 3 to 5 dB louder (`master`, 0.9 in `heard` and `update`).

What the coordinator decided on the list: he mends in the film the badge (57
until 83.0), the chosen time (goes as one piece), the board at 69.3 (whole or
blank), 3% more room at 42 s (the two lines stay), the year without flashes (at
most one slow dark and light a second of film), the plate at 49.4 s; the start
screen and the way in get one grade when both are drawn for good.

## Half done

- **The whole run of checks on the newest build.** Done on it: units, rests,
  door, sound, words where cards moved, axe (0 violations at 1440 and 390).
  Passed on the build before it, still to run again: scroll, jumps, first,
  fall, alive, black, lean, still.
- `docs/STORY.md` does not yet say: how the sound is made ready, the new mix,
  `film-sound.mjs`, the card at the lower left, the board's wave.

## Still wrong

In the player:
- On a processor four times slower than this one, 9 to 17 frames are lost in
  the second after "Start" (none to 7 on this laptop).
- Under a very full machine (Blender drawing) the browser itself drops frames;
  nothing in the player's hands was found for it.

In the preview m2 (the coordinator knows, or will be told with the list):
two hanging lamps behind the words (16 to 20 s, 35.6 to 36.6 s), the red badge
that flickers from 57 to 58 for one picture each time an email lands (77 to
82 s), a board that shows "A YEAR" cut off for half a second (70 s), the
lamp's picture and the way in's first one in two different grades, the year
going by in hard flickers of light (138 to 140 s).

## The next five steps

1. The start's work in small pieces: run `todo-166-echo.py`, Lenis behind the
   door, check (`door`, `film-sound`, `harness/clicksound.mjs` with `CPU=4`).
2. The sound of the year, with its times in one table, and a check that each
   season is heard; then the loudness.
3. A new build (`rebuild.sh`), all checks on it one after another, then 3140.
4. `docs/STORY.md` and `tools/qa/README.md` brought up to date.
5. The next preview as soon as it is there: encode, the words over the new
   pictures (the bright half gets darker: measure every ground there again), the
   sound against the new times, `m2/flash.py` over the year.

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

- `python -` with a here-document hangs in this shell. Write a file, run it.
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
| `m2/blinks.py`, `m2/flash.py` | what shows for one single picture; whether light flashes more than is safe |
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
