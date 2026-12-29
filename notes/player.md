# The story film's player: where everything stands

Kept up to date at every stop. Last written: 29 December 2026, 19:55 (NZ), in the middle of the day's work.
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
| The player | `components/story/film/`: `run.ts` (the frame loop), `player.ts` (what is fetched, decoded, shown), `decode.ts`, `shelf.ts` and `line.ts` (fetching), `picture.ts` and `glsl.ts` (drawing), `door.ts` and `sway.ts` (start screen and its lamp), `sharp.ts` (sharp stills), `lamp.ts` (what the lamp in the hand lights at the night's rests), `creep.ts` (the slow drift at rest), `clock.ts` (scroll); `audio.ts` (the score) belongs to the branch `story/sound` since 29 December |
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
| 3141 | the FINAL film as it comes in, the preview in its holes (`final/arrive.sh`), in the build of 3140 |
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

THE REAL FILM, AS IT COMES IN (five days; run it after every arrival, as often as you like, it only works on what is new):

    bash C:/Nerodyn/story-film/player/final/arrive.sh 60        (begins no new cell after 60 minutes)

It takes the plates from `story-film/final/plates` (`00600.jxl` and `n04000.jxl`, sixteen bits, with the depth beside), the
grade from the farm's `tools/develop.py`, and stands the newest preview (`FILL=<folder>`, now `farm/m2`) in the holes. A cell
is 96 pictures (1.6 s); a cell whose plates are all there is developed once and encoded in every stream. Everything else keeps
its files. What is made lies in `player/final/work` (keep it: it is days of work), the film in `player/final/site/story`:

    bash C:/Nerodyn/story-film/player/serve.sh 3141             then http://127.0.0.1:3141/story/

When it says 100% and `film.json` has no `drafts` any more, copy `film`, `door` and `film.json` from there into
`C:/Nerodyn/wt/story/public/story`, take the three lines for `/public/story/` out of `.gitignore`, and commit the film once.
Limits (the coordinator's, 29 December): no file over 25 MB (so that any free host takes it), all of `public/story` under
about 400 MB (600 with a third size, 2560 by 1440, should that be worth it); if it is more, the H.264 is made smaller first.
The encoder says both at the end.

The same from finished pictures instead of plates (about an hour for all five streams):

    cd C:/Nerodyn/wt/story
    python tools/film/encode.py --fps 60 --frames DIR --depth DIR --way DIR --way-depth DIR --door DIR --rest DIR --meta C:/Nerodyn/story-film/film.meta.json --work DIR

Which sharp stills are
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

- The player with everything the brief asked for: three codecs (AV1 and HEVC with
  ten bits, H.264 with eight), two sizes, a lighter film for small windows and slow lines, posters that stand in at once,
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

## Exactly where it stands (29 December, 19:55)

The lamp in the reader's hand is a true light now at the 21 rests by night
(`lamp.ts`, `glsl.ts` `SURFACE`, `CAST`, `EASE`, `LAMP`; `encode.py --lamp`).
Held against the studio's model (`farm/tools/handlamp.py`) at every one of them,
two or three places each: 1 to 4 of 255 apart on average where the light adds 4
to 48, its strength within a few hundredths (the last rest is darker on purpose:
the film's own `lamp` track is at 0.7 there). Its shadows are softer than the
model's: the lamp has a size. It costs this laptop's chip 1.1 to 2.2 ms a frame
at 1440 by 900 (limit 2.5); with nobody's hand on the picture nothing changes, to
the last bit (`player/lamp/same.mjs`); fetching and laying a rest's surfaces (0.3
MB each, 6 MB for all) costs no frame that is not late without it too
(`lamp/change.mjs`, turn about). The words keep at least 6.7 to 1 with the lamp
held right on them (`lamp/words.mjs`), but for the label at P 11.6 that lies over
them (mended with the next change: no label opens on the words).
Two small things more are rehearsed behind the start screen: a mark on the bar
changing its colour (0.3 to 0.7 s of standing still on a first visit!) and a label
with words in it. `harness/kinds.mjs` finds such things: one small change after
the other, and which of them makes the browser learn a new way to draw.

p3, the whole new preview, came at 19:41 and is being encoded (`p3/enc.sh`).

### Earlier today

Ten bits (the coordinator's question of 15:00): yes. Straight from the
sixteen-bit plates the dark slopes keep a step of 0.20 of 255 in AV1 and 0.23
in HEVC, against 0.43 to 0.48 with eight bits, for the same bytes. This laptop's
chip decodes HEVC with ten bits at 430 pictures a second, AV1 not at all (the
processor does 240); so three streams: AV1 where the card decodes it, HEVC on
the others, H.264 for everything else. On this laptop the page now plays HEVC.
- Chrome and Edge take a 256th off every ten-bit picture that comes from the
  card (white arrives as 253, 254, 253). The player measures it on the grey
  depth picture and puts it back (`picture.ts` `mend`; `harness/mend.mjs`,
  `ten/patches.mjs` show it).
- What the processor decodes comes over as planes, all ten bits (`decode.ts`).

The encoder goes on stretch by stretch (`final/arrive.sh`, above). Tried on
made-up plates (`player/p1`, `p1/enc.sh`) and on plates that carry their own
number (`player/p2`): picture and depth stay together.

The plain video for old browsers is made of the finished stream now, in two
passes, to a weight of 23.5 MB; nothing else was over 2.

The line under a title breaks where a sentence ends (`Sentences` in
`StoryFilm.tsx`, `.st-s`), and in a window wider than the film the titles go by
its height (`--title` in `story.css`).

The plates of the final film are kept as large as they are drawn, 2880 by 1620
(`.jxl`, about 2 MB each), and the encoder takes them in (18:10): developed at
their own size, twelve rows at a time (1.4 s a plate, 0.73 with three threads,
420 MB in all), made smaller after with the coordinator's kernel (bicubic, B 0.2
and C 0.4: 0.001 of 255 from his own `comp.smaller`), and a cell is only done
when the three plates on either side of it are there too, because `read16` of
the farm's `develop.py` holds a plate's light still against those (tried:
`player/p2/near.py`; picture and depth in step in 96 of 96: `p2/enc.sh`). The
34 sharp stills are the plates themselves and come with their cell; the start
screen's 65 pictures come from `final/door` once all of them are there.

Still open, a question of the coordinator's to measure on the first real
stretches (17.0, 106.4 and 131.5 s, 40 pictures each): is a third size of 2560
by 1440 worth its weight, for canvases wider than about 2100 pixels? (HEVC
alone would do at that size: every card that decodes AV1 decodes HEVC as well.)

The words in other windows: a window near the film's own shape now loses its
margin evenly as long as it is small, and only goes over to the focus as more
is lost (`picture.ts` `frameUp`): before, at 1024 by 640, the picture went all
the way to one side and the speech bubble touched the words.

The day before that: `farm/g2` (90 to 160 s at 30 a second, port 3149) judged:
- Flashes (`m2/flash2.py <folder> 30`, in real seconds, at the page's true
  speeds from `m2/played.mjs`): no part of the day flashes as a whole. What
  flickered point by point at 142.3 and 148 s has been changed in the film.
- Every card's ground set for the day (`ground` in `timeline.ts`); titles 6.4 to
  1 or more, lines 6.9 or more, at 1440 by 810. The night's were measured
  without any ground (`harness/ground.mjs`): once the lamps 2 and 3 are up (in
  the next preview) "Sam's message" can go from 0.67 to about 0.4, "Your
  website" perhaps lower too.
- One edge of evening sun climbs over the person from 148.8 (feet) to 150.4 s
  (face), as they press the lamp: a chord goes up with it (`LAST_SUN` in
  `script.ts`, `sunlight` in `audio.ts`, a check in `film-sound.mjs`).

Coming from the coordinator at about 20:00: `farm/p3`, a new preview of the
whole film (30 a second, 640 wide, depth; `player/p3/link.py`, `p3/enc.sh`) with the lamps up, the sun's new times and the new
line rising as one long bow (92.9 to 97.2 s; the thread of light and its sound
stay as they are). Then: flashes, all grounds, the sounds against the events,
the scene descriptions, the sunset at 155.5 s; and it becomes the filler.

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

## The next steps

1. The new preview when it comes: the list above; then `FILL=` for `arrive.sh`.
2. The quality of the three streams (`SETTLED` in `encode.py`) chosen by eye on
   the first real pictures in a row, against the weights (AV1 70, HEVC 90,
   H.264 about 100 MB for the whole film).
3. All checks one after another on the newest build, on a quiet machine; then
   that build on 3140 and 3141.
4. `arrive.sh` after every arrival (the lamp's 65 pictures from `final/door`, or
   wherever `DOOR=` says, with `plates:` in front if they are plates).
5. The film into `public/story`, `.gitignore`, the commit, the last checks, the
   last report to the coordinator.

## For the sound

(One line for every change in `run.ts`, `tally.ts`, `script.ts` or `clock.ts` that the score would feel. The score itself,
`audio.ts` and `film-sound.mjs`, belongs to the branch `story/sound` since 29 December, cut from 1446a41.)

- 29 December, 20:20. From P 15.38 on ("Let go of the wheel.") the film goes on by itself when the reader lets go:
  `film.playing` turns true there without anybody pressing Play, after 2.4 s at the first rest and after the rest's own hold
  at every later one, and `events` says "playing" as it does for Play. A touch of the wheel turns it false again.
- The same day. By night (P under 15.2) a film that stands really stands: the second of film the score is given (`tally.t`,
  the player's `t`) no longer drifts back and forth at a rest there. By day it drifts as before, up to half a second each way.
- Names, meaning and order of the calls are as they were.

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
| `lamp/compare.mjs`, `compare.py` | the page's lamp against the studio's model |
| `lamp/gpu.mjs`, `laycost.mjs`, `change.mjs`, `same.mjs`, `words.mjs` | what it costs, whether it holds a frame up, that nothing changes without it, the words under it |
| `harness/kinds.mjs`, `gaptrace.mjs` | which small change makes the browser stop to learn; what every thread did in the longest gap |
| `final/arrive.sh` | the final film as it comes in |
| `ten/patches.*`, `ten/upload.mjs`, `ten/hold.mjs`, `ten/plates.py` | ten bits: do colours arrive as they were, how fast; made-up plates |
| `harness/streams.py`, `codecs.*`, `mend.mjs` | the three streams against each other and their source, in files and on the page |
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
