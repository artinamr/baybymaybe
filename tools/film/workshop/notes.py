p = "C:/Nerodyn/story-film/save/player.md"
s = open(p, encoding="utf-8").read()
a = s.index("Kept up to date at every stop."); b = s.index("The same text is in git")
s = s[:a] + "Kept up to date at every stop. Last written: 29 December 2026, 01:15 (NZ), stopped for the night: no server is running.\n" + s[b:]
a = s.index("## Half done"); b = s.index("## Still wrong")
s = s[:a] + """## Exactly where it stopped (29 December, 01:15)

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

""" + s[b:]
a = s.index("## The next five steps"); b = s.index("## Rules that hold")
s = s[:a] + """## The next five steps

1. The start's work in small pieces: run `todo-166-echo.py`, Lenis behind the
   door, check (`door`, `film-sound`, `harness/clicksound.mjs` with `CPU=4`).
2. The sound of the year, with its times in one table, and a check that each
   season is heard; then the loudness.
3. A new build (`rebuild.sh`), all checks on it one after another, then 3140.
4. `docs/STORY.md` and `tools/qa/README.md` brought up to date.
5. The next preview as soon as it is there: encode, the words over the new
   pictures (the bright half gets darker: measure every ground there again), the
   sound against the new times, `m2/flash.py` over the year.

""" + s[b:]
open(p, "w", encoding="utf-8", newline="\n").write(s)
