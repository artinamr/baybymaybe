# The story film: how to come back to it (kept up to date; last change 29 Dec 2026, 00:55 NZDT)

Read this first. It is written so that somebody (or a new session) who has seen nothing can carry on.

## What this is
The page `/story/` ("The quiet leak") of the site gets a new film: every picture path-traced in Blender's Cycles, drawn once beforehand, played back by the reader's scroll, with live light and small reactions to the pointer on top. It replaces the older live 3D version. Only the story mode; the home page's files are never touched.

What was asked for: the best picture and the most sensible, smart and impressive animation that can be made; no hurry (days are fine); **no money may be spent** (free machines and the laptop only; the tools for rented cards, tools/pod*, stay unused); never hand over a rough as if it were the film.

What was promised (29 Dec, after midnight): **every single frame is drawn for real** (no worked-out in-betweens), more light in a frame wherever it helps, and the final drawing starts only when every scene has been gone through at full size and nothing can be improved any more.

Never bring back: marbles, roller coasters, wires or rings in the air, the town, the liquid-glass drop, motion blur or blur of any kind, a black frame, jumps between scenes. The person stays a blank white figure without face or hair. No em dashes in any words on the site; plain New Zealand English. Outside material only CC0 or public domain.

## Where everything is
| What | Where |
|---|---|
| The film's source (Blender in Python), its tools | `C:\Nerodyn\wt\farm`, branch `farm/film` (online too) |
| The player and the page | `C:\Nerodyn\wt\story`, branch `story/film` (online too) |
| The checkout the final drawing runs from | `C:\Nerodyn\wt\final`, branch `farm/final` (bring up to date with `git merge --ff-only farm/film` before use; a push of `farm/job.json` there starts machines) |
| Pictures back from the machines | `C:\Nerodyn\story-film\farm\<job>` |
| Pictures drawn on the laptop | `C:\Nerodyn\story-film\out\<folder>` |
| The person's workshop (body, clothes, movements) | `C:\Nerodyn\story-film\person` (how: `save\person.md`) |
| The player's workshop | `C:\Nerodyn\story-film\player` (how: `save\player.md`) |
| This file, and the full save | `C:\Nerodyn\story-film\NOTES.md`, `C:\Nerodyn\story-film\save` |
| Blender 5.3.1, ffmpeg, Python add-ons | `C:\Nerodyn\tools\blender`, `...\ffmpeg`, `...\pylib` (scipy, OpenCV) |

The live site is published by every push to `master`. Nothing of the new film is on `master` yet.

## To start again after the laptop was off
1. `cd C:\Nerodyn\wt\farm`, `git status`, `git log --oneline -5`. Same in `C:\Nerodyn\wt\story`.
2. Machines: `gh run list --repo artinamr/baybymaybe --limit 5`. A finished job comes back with `python tools/farm.py get <job>` (results are kept online for 10 days). Which jobs are out: see "Out now" below.
3. The player with the newest preview: see `save\player.md` (it used to stand at http://127.0.0.1:3140/story/).
4. The two helpers (player, person) end when the session ends; their files `save\player.md` and `save\person.md` say how to carry on.
5. Then "Where it stands" and "Next" below.
Save again with `python tools/save.py` (laptop and online; it never touches master).

## How a picture is made
- `python tools/bl.py film/shot.py -- out=<absolute folder> times=<seconds,...> w=960 spp=12` (tools/bl.py is the ONLY way to run Blender here: two at once at most). Add `plates=1 z=1` for log plates and depth (then `python tools/develop.py <plates> <out>`), `ss=1.5` to draw larger and shrink, `part=x0,y0,x1,y1` for a piece, `cams=<ms>@ex,ey,ez,ax,ay,az,fov` to try a framing, `try=sky:7000/bg:1.4` to try numbers (`L.K(name, value)` in the code). Times before the start are negative: `-1.7`.
- On the free machines: `python tools/farm.py send <new id> <machines> "<shot.py arguments>"` (commits and pushes farm/film), then `python tools/farm.py get <id>`. Ten machines at a time, to be gentle.
- Final quality: `w=1920 spp=14 ss=1.5 plates=1 z=1` (drawn at 2880, made smaller after the film curve); about 6.5 minutes a picture on a machine. All of it: 9,601 film frames (0..9600, sixty a second) + 240 of the way in (t -4..0) + 65 of the start screen (`door=0:65`) + about 35 resting stills at 2880 = about 1,100 machine-hours, 4.5 to 5 days at ten machines.
- The driver of the final drawing: `tools/rollout.py` (`state | step | again a b`), order in `story-film/final/order.txt`. Not used yet. Before the first run: `film/plan.txt` must become every number 0..9600.
- After it: `tools/steady.py` (halves the flicker) -> `tools/develop.py` (the grade) -> `tools/keep.py` (JPEG XL) -> the player's `tools/film/encode.py` with `film.meta.json` (`python tools/meta.py`, make it again at the end).

## The film
A pure function of film time t, 160 s. P (screens of scroll) to t: 0 0, 2.4 14, 5 29, 7.8 44, 10.6 58, 12.8 68, 15 79, 18 98, 19.8 108, 21.8 120, 23.8 131, 25.8 143, 28 156, 29.6 160. By itself it plays at about 0.57 film seconds a second, with holds: 4.8 minutes.
Night (0 to 88): an old black factory; every tile is a customer's job; one with an amber edge is Sam's. The slow phone (53 of 100 leave), the in-tray all night, three stamps, the belt that ends in mid-air and the heap, one person at the wheel at 11:47pm. The turn (81 to 98): they let go, stillness, every lost tile lifts into one storm round them and lays itself down as the floor and wall of a white hall. Day (98 to 143): the same places answered: phone whose button is a doorway, an answer at 7:41pm and at 3:12am, three sheets that fill themselves in, the bend, a year on. 143 to 160: six o'clock, the lamp, the walk out to the sea.
The words are in the site's `content/story.ts` (unchanged but for one beat: "What it can't answer, it hands to you."). When each stands: `film/cards.py`; the player keeps the same. They stand at the upper left (the 3:12am one at the lower left).
Where things are and when: `film/timeline.py`, `film/newline.py` (`B`), `film/storm.py`, `film/camera.py`.

## Where it stands (29 Dec, 00:55)
- Night half: finished in stills and in motion at preview quality, rich.
- The whole film as a moving preview: job m2 (640 wide), in the player.
- Judged at large size: the DAY HALF was too pale and flat beside the night. Being lifted now:
  * done in the code, looks right: handmade glazed tiles (each its own white, each catching the light a little differently: mats._china), a cedar ceiling (mats TIMBER on the louvres), less sky so the shade is deeper. Tried with `try=sky:7000/bg:1.4`; these numbers are to be made the standard ones in look.py; the shade perhaps a little bluer in the grade.
  * next: **the tree**. Where the old line dropped its customers on a heap (x 27.75, y 1.5) the new line bends back; there a big jacaranda stands (Poly Haven, CC0, `assets/models/jacaranda_tree`, 24 x 19 x 19 m, to be made smaller), its blossom near the brand's indigo. While the year goes by it runs through its seasons: blossom, petals falling, green, yellow, bare, blossom again. The chapter 129 to 146 s gets a new camera and new times for it (stars, thanks, year, reminder, booked). Wood from the model with fewer triangles; blossom and leaves as real small shapes on the model's 60,378 leaf places (no see-through cards).
  * then: the sheets and speech bubbles as thicker, finer objects; the tray of stars under the second bubble is clumsy; sun on the person at 146 to 150; look at the band and posts of the new line close up.
- Then every scene once more at full size (job r1), realism and the biggest moments, everything in motion, and only then the final drawing.

## Out now
- r1: 47 moments of the whole film at final quality, log plates (how good, and how long one takes). `python tools/farm.py get r1`.

## Older notes that still hold
- `film/flow.py` knows where every tile of the old line is at any moment; belts are closed loops; the in-tray empties while the page is stuck, then fills all night (127 emails), eleven slide off, Sam's comes out at the bottom at 9:13.
- `film/crowd.py`: exactly 53 of the hundred tip over the platform's edges.
- Wall clock and flap board agree within one flap's stay.
- Sam's fall: number 081 of 160 real falls (tools/falls.py), in film/data/end.npz; `sam.clock(t)` is the simulation's time.
- The storm: `film/sims/jostle.py` makes every tile within 15 m of the lens a body. Run again if the storm, the heaps or the camera between 86 and 97 s change: `python tools/bl.py tools/stormdump.py -- C:/Nerodyn/story-film/out/storm_in.npz`, then `python film/sims/jostle.py`.
- Heaps are poured (sims/heap.py), the last seven come down for real (sims/ends.py), long drifts tools/under.py.
- Grades (film/look.py): night 1.50/1.68/1.14; day cev -0.80, contrast 1.43, sat 1.18, cool shade (0.940,0.982,1.085). Indigo (0.2727,0.1386,1.6199) shows #5B3DF0 with it.
- `sample_clamp_direct` 12 by night, 5 by day (shot.py): no steps on edges before very bright things.
- The evening's picture outside the door is toned by tools/eveningtone.py from out/evening_full.exr.
- The second lamp goes up out of the picture at 13.0 to 15.2 (it hung behind words); the empty board wakes with a ripple of flaps from -1.75 to -0.35.
- Checks: tools/jolts.py (every sixtieth compared with the next; run once more over everything before the final drawing), tools/words.py (every card on its pictures), tools/seen.py, walkcheck.py, flowcheck.py, stormcuts.py, trace.py.
- Resting stills: 2880 wide, one at each resting place of the player, at exactly round(t*60)/60, named in milliseconds.
- At the very end: tell the owner that the live site's fix for a black flash still sits unpublished on the branch `claude/intelligent-archimedes-x09sg0`; it goes when this ships. Publishing: `git fetch` first, ask if origin/master moved, `npm run build` must pass, docs/STORY.md and the round's note in CLAUDE.md.
