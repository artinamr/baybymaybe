# The story film: how to come back to it (kept up to date; last change 29 Dec 2026, 15:50 NZDT)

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
| The checkout the final drawing runs from | `C:\Nerodyn\wt\final`, branch `farm/final` (bring up to date with `git merge farm/film` before use, farm/film's side of `farm/job.json`; a push of `farm/job.json` there starts machines) |
| Pictures back from the machines | `C:\Nerodyn\story-film\farm\<job>` |
| Pictures drawn on the laptop | `C:\Nerodyn\story-film\out\<folder>` |
| The person's workshop (body, clothes, movements) | `C:\Nerodyn\story-film\person` (how: `save\person.md`) |
| The player's workshop | `C:\Nerodyn\story-film\player` (how: `save\player.md`) |
| This file, and the full save | `C:\Nerodyn\story-film\NOTES.md`, `C:\Nerodyn\story-film\save` |
| Blender 5.3.1, ffmpeg, Python add-ons | `C:\Nerodyn\tools\blender`, `...\ffmpeg`, `...\pylib` (scipy, OpenCV) |

The live site is published by every push to `master`. Nothing of the new film is on `master` yet.

## To start again after the laptop was off
1. `cd C:\Nerodyn\wt\farm`, `git status`, `git log --oneline -5`. Same in `C:\Nerodyn\wt\story`.
2. Machines: `gh run list --repo artinamr/baybymaybe --limit 5`. A finished job comes back with `python tools/farm.py get <job>` (results are kept online for 10 days). Which jobs are out: `ls C:/Nerodyn/story-film/farm` against the runs online.
3. The player with the newest preview: see `save\player.md` (it used to stand at http://127.0.0.1:3140/story/).
4. The two helpers (player, person) end when the session ends; their files `save\player.md` and `save\person.md` say how to carry on.
5. Start `python tools/save.py --auto 15` again in the background, ask the app to keep the laptop awake. Then "Where it stands" below.
Save again with `python tools/save.py` (laptop and online; it never touches master).

## How a picture is made
- `python tools/bl.py film/shot.py -- out=<absolute folder> times=<seconds,...> w=960 spp=12` (tools/bl.py is the ONLY way to run Blender here: two at once at most). Add `plates=1 z=1` for log plates and depth (then `python tools/develop.py <plates> <out>`), `ss=1.5` to draw larger and shrink, `part=x0,y0,x1,y1` for a piece, `cams=<ms>@ex,ey,ez,ax,ay,az,fov` to try a framing, `try=sky:7000/bg:1.4` to try numbers (`L.K(name, value)` in the code). Times before the start are negative: `-1.7`.
- On the free machines: `python tools/farm.py send <new id> <machines> "<shot.py arguments>"` (commits and pushes farm/film), then `python tools/farm.py get <id>`. Ten machines at a time, to be gentle.
- Final quality: `w=1920 spp=14 ss=1.5 plates=1 z=1` (drawn at 2880, made smaller after the film curve); about 6.5 minutes a picture on a machine. All of it: 9,601 film frames (0..9600, sixty a second) + 240 of the way in (t -4..0) + 65 of the start screen (`door=0:65`) + about 35 resting stills at 2880 = about 1,100 machine-hours, 4.5 to 5 days at ten machines.
- The driver of the final drawing: `tools/rollout.py` (`state | step | again a b`), order in `story-film/final/order.txt`. Rehearsed on 29 Dec. Before the first real run: `film/plan.txt` must become every number 0..9600.
- After it: `tools/steady.py` (halves the flicker) -> `tools/develop.py` (the grade) -> `tools/keep.py` (JPEG XL) -> the player's `tools/film/encode.py` with `film.meta.json` (`python tools/meta.py`, make it again at the end).

## The film
A pure function of film time t, 160 s. P (screens of scroll) to t: 0 0, 2.4 14, 5 29, 7.8 44, 10.6 58, 12.8 68, 15 79, 18 98, 19.8 108, 21.8 120, 23.8 131, 25.8 143, 28 156, 29.6 160. By itself it plays at about 0.57 film seconds a second, with holds: 4.8 minutes.
Night (0 to 88): an old black factory; every tile is a customer's job; one with an amber edge is Sam's. The slow phone (53 of 100 leave), the in-tray all night, three stamps, the belt that ends in mid-air and the heap, one person at the wheel at 11:47pm. The turn (81 to 98): they let go, stillness, every lost tile lifts into one storm round them and lays itself down as the floor and wall of a white hall. Day (98 to 143): the same places answered: phone whose button is a doorway, an answer at 7:41pm and at 3:12am, three sheets that fill themselves in, the bend, a year on. 143 to 160: six o'clock, the lamp, the walk out to the sea.
The words are in the site's `content/story.ts` (unchanged but for one beat: "What it can't answer, it hands to you."). When each stands: `film/cards.py`; the player keeps the same. They stand at the upper left (the 3:12am one at the lower left).
Where things are and when: `film/timeline.py`, `film/newline.py` (`B`), `film/storm.py`, `film/camera.py`.

## Where it stands (29 Dec, 15:50)
- The film is complete from the way in to the sea, in stills and in motion. It has been watched as a moving preview (jobs m2: all of it; g2: 90 to 160 s with the tree and its year).
- DONE since the morning: the violet tree and its year; the person's new set (hands, cloth, letting go; published 13:55); "Get a quote" on the phone (the owner: "free" isn't the best word there); rounder curves everywhere (`fair`, `lathe`, `extrude`, `sweep`, `shade`: straight reflections on flat faces), the drive's posts, the black line over the open door.
- DONE after job r2 was sent (so NOT in r2's pictures), local commits 97a6a78 and 600b0c7: lamps 2 and 3 go up out of the way of the night's words (27 to 45 s); the last evening sun climbs over the person exactly as they press the lamp (150.0); the new line rises as one long bow (`_late`, a soft maximum, no hard corners); large petals pass the one who walks out on the left or right and never at the lens (`past` in sims/breeze.py); develop.py puts a grain of noise into the eight bits (no steps in smooth walls); the ring for the little table opens from its middle; finer rings along the belts' side frames.
- Jump check run again over 26.8 to 30.2, 41.4 to 45 and 92.4 to 97.4 s: the same as before the changes, nothing new.
- The owner's folder for full quality pictures: `C:\Nerodyn\Story film pictures` ("Checking (stills)/Round n ..." with `python tools/gallery.py stills <dir> "Round 2, ..."`; "Final film, every frame" fills itself through tools/rollout.py).
- GOING ON: job r2 (run 52427871981, sent 14:47): 105 moments of the whole film at final quality; comes back to `farm/r2`. Look at 159.5 first (the gold line's ray-cast node had never been drawn on a machine), then every one at full size.
- With the helpers: the person's side step to the table at 148.8 to 149.6 s (two small steps, not one wide one); the player's third stream (HEVC 10-bit beside AV1 10-bit and H.264), no file over 90 MB, all of `public/story` under 400 MB.
- NEXT: (1) judge r2, copy it to the owner's folder as Round 2, mend; (2) a new moving preview of everything (640 wide, 8 samples, depth, 30 a second), watch it, measure flashes, contrast, jumps (`tool=jolts` over all); (3) two or three one-second stretches of real final frames at 60 a second (the first run of `rollout.py`), looked at in motion; (4) then the real drawing: farm/final brought up to date (its own commit "Film: F01" makes it a real merge: farm/film's side), all of `final/order.txt` (the rest of 0 to 9601 and `way` must still be added), `rollout.py step` again and again; the start screen (`door=0:65`) and the 34 rest stills (2880 wide) as jobs of their own.
- The final driver has been REHEARSED (6 pictures, 2 machines, everything arrived, developed, copied to the owner's folder, kept small); its pictures were taken out again. `final/order.txt` is the real order. The first real run may be named F01 again like the rehearsal: check that the new one is fetched.

### Known and left as it is
- Bars of light passing while the camera moves (99.7, 103.6 to 105.3, 106.8, 118.5, 131.4 s): counted point by point 4 to 5 changes a second, but as a whole under 3; they read as one movement.
- Petals on the way out: nearest to the person 7 cm, none through them.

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
