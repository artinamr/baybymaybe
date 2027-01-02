# The story film's player: where everything stands

## STAND 1 January, 14:00 (build of 13:24:47): the reader's eight points (69th message) and the page that nobody sees (72nd), all checked

Everything is written, checked and committed on `story/film`; 3140 shows that build. Nothing of it is open. What waits for others:
the final pictures ("When the pictures are final", below), then the release, then the Macs.

**The page that nobody sees** (72nd). Opened behind another one, or put away while it loads or plays: that ends nothing any more.
- `components/story/seen.ts` knows whether anybody looks (`visibilitychange`, `pagehide`/`pageshow`, `freeze`/`resume`). Patience is
  counted only in seconds in which the page was seen; what came to nothing meanwhile is `Unseen`, asked for anew at once when somebody
  looks (`patient`, and `anew()` in `shelf`, `posters`, `decode`, `door`, `tape`; `line.ts`: a request without a byte for 3 s by then is
  called off and sent again). Time slept through is no measure of the line or the decoder either.
- `components/story/lost.ts`, a few lines in the page itself: a script of the page that was lost while nobody looked is asked for by no
  browser again, so the page is loaded anew once a request gets through. (Turbopack keeps a chunk that failed as failed for ever: a second
  `import()` is no use.)
- `run.ts` `fail`: what breaks while nobody looks, or within 5 s after, makes the whole film anew, once for each time it was put away, at
  the same place, with its sound; what stood there last stands until then (`player.copy`). Only what breaks before the reader's eyes is said.
- `film.json` is asked for over 20 s (it was once); a 404 is said at once.
- Checks: `film-faults.mjs behind,pocket,silent,gap,broke` (a second tab in front; for half of the minute the page is frozen as well), the film
  and the plain video each. On the old build three of the five cases of `pocket` and of `silent` fail (the page's own scripts lost: dead
  buttons; the film's script, or `film.json`: the apology at once); `behind` and `gap` passed there too.
- The iPhone log's `failed: true` (run4, tab `?at=2.0`) was the probe's own word: it waits 25 s by `performance.now()`, which goes on while the
  tab is hidden. The page itself still showed its buttons. The probe should count seconds in which the page is seen.

**The eight points** (69th), each (but the fourth, where there is nothing to run here) with a check that fails on the old build and passes on
the new one: 1. a finger on a control is no
input for the clock (`film-clock`, `film-player touch`); 2. `navigator.audioSession` "playback" while the sound is on (`film-faults
phone`); 3. `awake.ts`, the wake lock while the film goes by itself (`phone`); 4. `deploy.yml` no longer cancels a deploy, "Publishing it" in
docs/STORY.md; 5. every glide of the browser arrives, at 60, 120 and 144 Hz (`film-clock`, `story 1`); 6. "Watch it again" moves the focus to
the film's controls (`story 1`); 7. the plain video asks on, gives up after 20 s, and plays muted once to get a picture on old iPhones
(`film-faults away`); 8. after a call the sound comes back (`phone`). Small ones: a scrollbar while reading (`story 3`), no aria-pressed
(`story 1`), the start screen in small windows (`story 6`; at usual sizes it hasn't moved by a pixel).

**In the next round on the Mac and the iPhone simulator please try:** codec=tape, a tap on the phone's clock (the page glides to its top by
itself), the ring switch, the screen staying on, a call, a tab opened in the background and seen a minute later.

The machine was used by others (27 to 60 %) during the last checks: the player's speeds were therefore taken in turn on the old and the new
build (first visit, start screen): no difference. On a quiet one they are as under "Numbers so far".

Kept up to date at every stop. Last written: 1 January 2027, 14:00 (NZ). The same text is in git as `tools/film/workshop/player.md`.

## Where I am

**The page is ready for the real film.** Everything below is committed on `story/film`; the checks have passed on one build; 3140
shows it with the whole preview.

What is done since the notes of 14:20:
- **The lamp in the hand** (61st, 62nd): felt at once when the hand moves (45 to 47 of 255 at the strongest place), no spark on
  brass, no bright rim behind, no shimmer on lattices as the camera goes by (`glsl.ts` MEET, `lamplit`; checks `quiet`, `shimmer`).
- **The encoder's settings** (`SETTLED` in `encode.py`), found on three real stretches: H.264 27, HEVC 29, AV1 44, the light sizes
  26, 27, 42, HEVC at 2560 28.5, the plain video 26 at thirty pictures a second. Tried on a free machine (run E01: cells 4 and 5,
  5 min 19 s for two of them on four cores): right on the page.
- **A floor of quality** (66th; `faith.py`): each cell is held against its master where least is left of the picture; under 0.89 it
  is made finer, by as much as it seems to need, once more if that wasn't enough. The great tree falls under it. Expected for the
  whole film: 669 MB in all formats (756 with the site's own 87); one viewing 97 MB at 1080 in HEVC, 92 in AV1, 167 at 2560.
- **Publishing** by a release of this repository (66th; `release.py`, `deploy.yml`): five steps in `docs/STORY.md`, "Publishing
  it". Tried here in fifteen ways (`release-try.py`). Never done on GitHub itself. **As long as `tools/film/files.json` isn't
  committed, a deploy with this branch in it fails, on purpose.** The start screen's three stills are the real ones and committed.
- **The sound** is merged (branch `story/sound`): `audio.ts`, `band.ts`, `music.ts`, `room.ts`, `bank.ts`, `public/story/sound`;
  its files always come from the site itself. A 35th rest at 118.3 s; the whole film by itself: 299.80 s (no room for more).
- **One stroke, one frame on** (65th): any real stroke (over 4% of a screen) off a composed frame goes on to the next one that
  way, up as well as down, by wheel and by finger; only the film's end keeps the rule of the fifth.
- **The live page's repairs** (`baa80cd`, `0ef15a1`) are merged, with this branch's `Film.tsx` and `clock.ts` kept: they do the
  same and more (`mark`, `resized`, `taken` in `clock.ts`). His `table.mjs` was run on it.
- **The camera's keys**: `tools/meta.py` writes one for every picture now (the presses knock the camera eight times a second); the
  page's camera is then within 0.008 points of the studio's from any picture to the next.
- **The film at another address** (`NEXT_PUBLIC_FILM_BASE`), from a server that can't send parts of files: right, no request that
  has to be asked for beforehand, no cookie; the plain video too; if that home is gone, the written story after 0.6 s.
- **Firefox 162**: its pictures are Chrome's within 2 of 255, moved moments too. It makes blue 5% too weak out of H.264: measured
  with a picture made by hand, given back (`spread.ts` `weak`). HEVC it doesn't take; ten-bit AV1 it does. It has no clock of the
  card's own: what a frame costs is taken over eight of them, less the time of asking (it said 15 ms before, 2 to 3 now, and drew
  fewer pixels than it could).
- **A page that is only kept** (left, for a browser keeps it in case one goes back) gives the card back; the film is there again
  half a second after a return (`park`; check `film-faults` `back`). A card that is taken away for good: the plain video after 5 s.
- **Every word** at 1024x640, 1440x810, 1920x1080 and 768x1024 on the preview: none hard to read; with the lamp held right on them
  titles at least 4.5 to 1, lines 6.0 to 1.
- The words of Booking, Quote, Invoice stand at the UPPER left again (68th).

**When the pictures are final**
1. `tools/meta.py` once more into `film.meta.json`; its moves (`MOVES` in `farm.py`: a new run goes on top of the list).
2. `python tools/film/farm.py plan E10` (all cells), `send` (the coordinator), `get E10`; then `plan T10 --tape`, `send`, `get`;
   then `encode.py --join ... --out C:/Nerodyn/wt/story/public/story` ("THE REAL FILM", below). About five machine hours on some
   eighteen machines.
3. Look once at: the label under the pointer at 118.0 (card) and 125.55 (button); label, lamp and lean at the turn with its new
   camera (78.8 to 87.6); the glittering sea (150.6 to 160: slow scrolling must not shimmer); P 22.5 on a phone (the quote's
   paper cut at both sides); the scenes as the transcript describes them (words: the coordinator's); contrast of the words
   (`story-words.mjs`); all checks; then the Macs.
4. Publish it as `docs/STORY.md` says.

## What this is

The page `/story/` of the site shows a film of 160 seconds, "The quiet leak".
The pictures are drawn beforehand in Blender by somebody else (the
coordinator's notes: `C:/Nerodyn/story-film/NOTES.md`). This work is
everything that plays them: scroll moves the film forwards and back, the words
lie over it, a light follows the reader's hand, the score is made live. It
replaces the older film that was drawn live with three.js; the new page uses
no three.js at all.

It plays today with a preview of the whole film (called p3: 30 pictures a
second, 640 wide). When the real one is there, one command puts it together and
nothing in the page has to change.

## Where everything is

| What | Where |
|---|---|
| The code | `C:/Nerodyn/wt/story`, a git worktree, branch `story/film`. The coordinator pushes it; nobody else does. |
| The page | `app/story/` (page, layout, `story.css`), `components/story/StoryFilm.tsx`, `StoryBar.tsx`, `Transcript.tsx`; where the film's files live: `where.ts` |
| The words | `content/story.ts`; when each card stands: `components/story/timeline.ts` (`CARDS`, `STOPS`, `LIGHT`; every card has its own `ground`) |
| When things happen in the picture | `components/story/film/script.ts` (`SECONDS`, `COUNTS`, `HOURS`), for the counters and the score |
| The player | `components/story/film/`: `run.ts` (the frame loop), `player.ts` (what is fetched, decoded, shown), `decode.ts`, `shelf.ts` and `line.ts` (fetching), `picture.ts` and `glsl.ts` (drawing), `spread.ts` (what the browser does to colours, undone), `door.ts` and `sway.ts` (start screen and its lamp), `sharp.ts` (sharp stills), `lamp.ts` (the lamp in the hand at the night's rests), `creep.ts` (the slow drift at rest), `clock.ts` (scroll), `ride.ts` (playing by itself), `seek.ts` (the line on the bar), `tape.ts` (the plain video); `audio.ts` (the score) belongs to the branch `story/sound` since 29 December |
| The encoder | `tools/film/encode.py` (`--help` tells all), `strip.py` (depth and moves), `farm.py` (other machines); test footage: `standin.py` |
| The checks | `tools/qa/README.md` says what each does: `film-clock`, `film-units`, `film-faults`, `film-player`, `film-sound`, `story`, `story-words`, `axe`, `twcheck` |
| The document of the whole thing | `docs/STORY.md` |
| Test films, builds, screenshots | `C:/Nerodyn/story-film/player/` (not in git; all of it can be made again; at most about 1.5 GB: `cells/room.py` says how much it is) |
| Its scripts, also in git | `tools/film/workshop/` (copied there by `player/save.sh`) |

## Start it and look at it

After the laptop was off no server is running. In Git Bash:

    bash C:/Nerodyn/story-film/player/serve.sh 3147

Leave it running and open http://127.0.0.1:3147/story/ in Chrome. `?at=20.27` lands on a place (screens of scroll, 0 to 29.6),
`&freeze=1` holds it still, `&hud=0` hides the words, `&codec=av1|hevc|h264|tape` picks the stream, `&set=full|light|large` the size.

| Port | Shows |
|---|---|
| 3140 | what the coordinator looks at: the last build that passed (`demo5`), with the film in `public/story` |
| 3141 | the final film as it comes in, in the build of 3140 |
| 3146 | the newest build with the numbered stand-in film, 60 a second (for measuring) |
| 3147 | the newest build with the whole preview p3, its moves and the lamp's true light |
| 3144, 3148 | the player alone, straight from its TypeScript, no build needed (p3 and the stand-in) |

From nothing but the git branch (another machine):

    npm ci
    python tools/film/standin.py --out D:/film/standin
    python tools/film/encode.py --quick --frames D:/film/standin/picture.mkv --depth D:/film/standin/depth.mkv --meta D:/film/standin/meta.json
    npm run build
    node tools/qa/serve.mjs out 3140 --over public

(Python 3.14 with numpy and Pillow, for plates opencv too; ffmpeg where `FFMPEG_DIR` says, or in `C:/Nerodyn/tools/ffmpeg`.)

## The commands

A new build for 3145 to 3147 (80 seconds; a new film needs none):

    bash C:/Nerodyn/story-film/player/rebuild.sh

Give 3140 that build and a film, once both have passed their checks:

    bash C:/Nerodyn/story-film/player/publish.sh C:/Nerodyn/story-film/player/p3/site/story

The preview p3 with everything (only what changed is made again; from nothing about 15 minutes with two cores):

    bash C:/Nerodyn/story-film/player/p3/full.sh                (lands in `player/p3/site/story`, port 3147)

THE REAL FILM. On the free machines, once the plates of whole cells are at home (the coordinator sends):

    python tools/film/farm.py plan E01                          (all cells whose plates are at home and that aren't finished)
    python tools/film/farm.py send                              (the coordinator's step: pushes `farm/encode`)
    python tools/film/farm.py get E01                           (as often as you like; into `player/shelves/E01`)
    python tools/film/farm.py plan T01 --tape ; send ; get T01  (the plain video, once all cells are there)

Put together, in seconds, from the finished cells (also with the plates gone):

    python tools/film/encode.py --join --shelves C:/Nerodyn/story-film/player/shelves --before 4 --meta C:/Nerodyn/story-film/film.meta.json \
      --lamp C:/Nerodyn/story-film/surfaces/rests --lamp-model C:/Nerodyn/wt/farm/tools/handlamp.py --work DIR --out DIR

Without `--join`, and with `--frames plates:C:/Nerodyn/story-film/final/plates --develop C:/Nerodyn/wt/farm/tools/develop.py --moves
C:/Nerodyn/story-film/final/moves --door plates:C:/Nerodyn/story-film/final/door --door-moves C:/Nerodyn/story-film/final/moves/door
--filler C:/Nerodyn/story-film/farm/p3 --minutes 30 --cores 2`, what is missing is made here, and the preview fills the holes.
(Not for whole passes: the laptop is not to be run hot.)

When `film.json` has no `drafts` any more, the film is whole. The third size (1440) is left out by not copying
`hevc-1440-*` and `door-hevc-1440-*` and taking its entries out of `streams` and `door.streams`. How it is published: `docs/STORY.md`, "Publishing it"
(`release.py pack ... --without hevc-1440` leaves that size out as well).

Which sharp stills are wanted, and their names: `python -B C:/Nerodyn/story-film/player/restlist.py` (35).

The checks, one at a time, one browser at a time (`node C:/Nerodyn/story-film/player/harness/load.mjs`: speeds only count under 30%):

    node tools/qa/film-clock.mjs ; node tools/qa/film-units.mjs ; node tools/qa/film-faults.mjs
    node tools/qa/film-faults.mjs http://127.0.0.1:3152 chunk,door,words,takes,away,phone,behind,pocket,silent,gap,broke,read,end,back   (3152: `serve.mjs demo4 3152 --keep --over p3/site`)
    node tools/qa/film-player.mjs http://127.0.0.1:3147 opens|door|rests|still|scroll|jumps|first|fall|alive|letgo|holds|touch|ends|quiet|shimmer|black|lean
    node tools/qa/film-firefox.mjs http://127.0.0.1:3147
    python tools/film/release-try.py C:/Nerodyn/story-film/player/p3/site/story
    bash C:/Nerodyn/story-film/player/harness/all.sh http://127.0.0.1:3147 checks/a player:rests story:1 axe ...   (one after another; summary.txt)
    node tools/qa/film-sound.mjs
    node tools/qa/story.mjs http://127.0.0.1:3147 1            (parts 1 to 6)
    FROM=2.7 TO=4.2 node tools/qa/story-words.mjs http://127.0.0.1:3147 1/1 0.1 1440 810
    MSYS_NO_PATHCONV=1 node tools/qa/axe.mjs http://127.0.0.1:3147 "/story/" 1440 810
    node tools/qa/twcheck.mjs ; npx tsc --noEmit ; npx eslint components/story app/story

## Where the film's files will live

Decided for now (53rd message): everything in the best quality, on the laptop, nothing on a host yet. Both ways must work: beside the
page (`/story/`), or at `NEXT_PUBLIC_FILM_BASE`. The home that is planned: a static host, free, no limit on requests, at most 20,000
files of 25 MiB each. It answers a `Range` request with 200 and the whole file, so the plain video never relies on seeking over the
net: its pieces are fetched whole and handed over as `blob:` addresses. Its headers come from a file `_headers` beside the film's:

    /*
      Access-Control-Allow-Origin: *
    /film/*
      Cache-Control: public, max-age=31536000, immutable
    /film.json
      Cache-Control: public, max-age=300

## For the sound

(One line for every change in `run.ts`, `tally.ts`, `script.ts` or `clock.ts` that the score would feel. The score itself,
`audio.ts` and `film-sound.mjs`, belongs to the branch `story/sound` since 29 December, cut from 1446a41.)

- 29 December, 20:20. From P 15.38 on ("Let go of the wheel.") the film goes on by itself when the reader lets go:
  `film.playing` turns true there without anybody pressing Play, and `events` says "playing" as it does for Play. A touch of the
  wheel turns it false again. (30 December: 2.4 s after the reader's last touch, at least 0.6 s after it came to rest; at every later
  rest after that rest's own hold.)
- The same day. By night (P under 15.2) a film that stands really stands: the second of film the score is given (`tally.t`,
  the player's `t`) no longer drifts back and forth at a rest there. By day it drifts as before, up to half a second each way.
- The same day, 22:30. The line on the bar can be pulled: then the film runs through at up to a hundred times its pace
  (`clock.racing`, `film.scrub`). While it races `run.ts` calls `score.hush(true)` once and gives the score nothing (no
  `update`, no `land`); when it has slowed down it calls `score.hush(false)` and goes on with `update` at the new place, which
  may be a hundred seconds away from the last one. (A slow pull, up to 1.6 times the film's ceiling, is an ordinary scroll.)
- 30 December. By itself the film plays at exactly one second in a second (`ride.ts`), at most one per cent off to stay on the
  screen's beat. `film.Ps` ends at 29.6 (it could run on to 30.1). One frame counts for 0.1 s at most (it was 0.05), so on a
  machine that draws ten pictures a second the film, and the score with it, still keep the time.
- 30 December, evening. The pointer over the start screen's sound button (or the focus on it) calls `score.early()`, once.
  `__story.jump` ends the way in first. `nFill` is 120.95, 123.7, 127.75; `STOPS` has a 35th entry, `[21.517, 2.4]`.
- 30 December, night (what point 8 needs in `audio.ts`, and nothing else): `heard(true)` resumes whatever the state is; `attach` listens for
  `statechange` and resumes when the score should be heard, the page is seen and it isn't asleep by its own wish (`nap`); `dispose`
  takes the listener away. `store.ts` `audible` tells a phone that the sound is meant to be heard.
- 1 January. `hush` is called when the page is put away and when it is seen again, as before, but now also for a page put to sleep or left
  (`seen.ts`). If all of it broke meanwhile, the score is disposed of and a new one made in the same context, at the same place (looked at
  once with an ear at the loudspeaker: as loud after it as before). Left alone in `band.ts`: a recording whose request died while nobody
  looked is asked for again after its 30 s of silence, and that costs one of its twelve tries.
- Names, meaning and order of the calls are as they were otherwise.

## Rules that hold

- Work only in `C:/Nerodyn/wt/story` and `C:/Nerodyn/story-film/player`. Commit
  on `story/film`; never push, never touch `master` or
  `C:/Nerodyn/baybymaybe`, nor the home page's files. The rest of
  `C:/Nerodyn/story-film` belongs to others: look, don't change.
- The laptop must not be run hot: nothing that keeps all cores busy for more than a minute or two; whole passes go to the free
  machines, which the coordinator starts.
- No em dashes in any words on the page; plain New Zealand English (the build
  fails otherwise). The words themselves are the owner's: not a word changes.
- One browser and one encode at a time.
- Never send the site's real form in a test. No money is spent.
- Nobody's name or email in any file.

## Traps that cost time

- `python -` with a here-document hangs in this shell, always. Write a file, run it.
- When memory runs out a build fails half way and says so only in `player/build.log`; `demo4` then stays the old one. Look at its time (`stat demo4/story/index.html`).
- Paths that begin with `/` as an argument need `MSYS_NO_PATHCONV=1` in Git Bash.
- `encode.py` writes to `public/story` unless `--out` says otherwise: always say so for a test.
- `tools/meta.py` in the film's own tools writes to whatever its first argument is: give it a file in `player/` (`python -B`).
- `release.py pack` writes the list into the repository (`tools/film/files.json`): take it away after a trial (`release-try.py` does).
- A master (`.mkv`) made from a list of plates has uneven time stamps: always `-r 60` before `-i`, and `-fps_mode passthrough`.
- Without a window Firefox draws a frame every 31 ms, an empty one too; Chrome one every 17.6 instead of 16.7 at times, on an empty
  page as well (`harness/raf.mjs` says which it is).
- Two pictures are only alike when drawn at one size (`&scale=1`): left to itself the page draws fewer pixels where the machine is busy.
- Tailwind makes a rule of every word in the repository that happens to be one of its names, comments included: `twcheck.mjs` before every commit.
- SVT-AV1 with `pred-struct=1` and `luminance-qp-bias` together makes about fifty times the bytes.
- ffmpeg's own 8-bit conversions darken by 1.7 of 255: checks go through `zscale` in 16 bits.
- `state().ready` is a number of pictures, not a flag (0 with the plain video). A page opened with `?at=` settles, but never goes on by itself.

## Numbers so far (this laptop, 1920x1080)

- The wheel at the film's top speed, sixty pictures a second in the film: 144
  pictures a second shown in turn, a frame every 16.7 ms, the worst 17.5, none
  late (machine 7 to 11% busy).
- A leap anywhere: the right picture after 111 to 145 ms (the middle one; 95% under 223, worst 317).
- First visit at 20 Mbit/s: words after 1.2 to 1.6 s, ready to start after 2.0 to 2.9 s.
- Drawing a frame costs the graphics chip 2.1 to 2.5 ms, moved moments included; textures 259 MB at most.
- Moved moments through the page's own shader are within 0.3 of 255 of the studio's model at twelve places
  (88.6 s: faded 33.5, moved 15.5, the model 15.5; 43.8 s: 18.1, 5.6, 5.5).
- Decoding, real pictures, ten bits: HEVC 1920 about 360 a second, 2560 about 233 (144 are needed at the ceiling).
- One cell of 96 real pictures, all six streams, four cores at low priority: 4 min 31 s (developing them 2 min 53 s).
- `film-clock.mjs` 22 cases, `film-units.mjs`, `film-faults.mjs` (10 without a browser, 30 in Chrome): no FAIL.

## The workshop's scripts worth knowing

| Script | Does |
|---|---|
| `rebuild.sh`, `serve.sh`, `publish.sh`, `save.sh` | build, servers, 3140, copy into git |
| `cells/room.py`, `cells/tidy.py` | how much my folder weighs; what can go |
| `cells/farmtry.py`, `cells/realmarks.py`, `cells/whichcells.py` | the jobs' script with pretended downloads; the host's files against those at home; which cells have all their plates |
| `cells/fake.py`, `cells/tiny.sh` | a tiny whole film from real plates, made in cells, joined, joined again without the plates |
| `t3/masters.py`, `study.py`, `kept.py`, `crops.py` | real stretches as masters; settings against each other; how much fine detail they keep; to look at |
| `between/shader.mjs` | moved moments through the page's own shader, against the model |
| `critic/*.mjs` | the reviewer's rigs and mine for his faults |
| `m2/flash2.py`, `m2/flash3.py` | whether light flashes more than is safe, as played, as scrolled, pulled along the line |
| `harness/page.mjs`, `sheetn.py` | screenshots of the page at places in the film; pictures side by side |
| `harness/ground.mjs`, `lamp/words.mjs` | how dark the soft ground behind a card must be; the words under the lamp |
| `harness/watch.mjs`, `opening.mjs`, `walk.mjs`, `line.mjs` | the film playing itself; its pace at the start; the page as a stranger sees it; the line pulled by hand |
| `harness/kinds.mjs`, `gaptrace.mjs`, `firstpaint.mjs` | what makes the browser stop to learn; what every thread did in the longest gap |
| `lamp/compare.mjs`, `gpu.mjs`, `same.mjs` | the page's lamp against the studio's model; its cost; that nothing changes without it |
| `ten/patches.*`, `cells/spreadtry.mjs` | do colours arrive as they were; how the browser spreads them |
| `plate.py` | a real plate, developed, as a picture to look at |
| `harness/load.mjs`, `ps.ps1` | how busy the machine is; what runs |
| `at.mjs`, `cardtimes.py`, `reading.mjs`, `restlist.py` | scroll to seconds and back; the cards' times; time to read; the stills |

The rest were tries, kept for the record. The numbered `edit*.py` are not
copied: each made one change, and the change is in the commits.

## Since then (2 January)

- **On Apple's machines** (GitHub's free Macs; `C:/Nerodyn/story-film/safari`, branch `test/safari`, a push starts it): the iPhone in the
  simulator and Safari on the Mac unpack the sharp AVIF stills, play the HEVC and the H.264 versions, and come back after they were left.
- Ports now: 3150 the newest build with the whole preview film (p3), 3157 look5 (the 73 pieces that were final on 2 January, the rest in pieces).
  `film-firefox.mjs` only against 3150, with `h264`; `film-units.mjs` against look5's film.json; `film-faults.mjs` against 3150.
- **A moved stop** needs: timeline.ts (also in wt/enc), `film/rests.txt` (and nightrests, first, stills) in wt/farm, by night its lamp
  surface, and its sharp still: `last.sh missing` names the piece, `last.sh make <piece>` makes only that still, at home, in ten seconds.
- **The sound when the film plays by itself** is checked with `film-sound.mjs --how played`: what plays on while the film stands falls
  differently on what comes after it. So everything that has to be heard must carry of itself (the stars: china over them).
