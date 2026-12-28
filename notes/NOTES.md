# The story film: how to come back to it (kept up to date; last change 29 Dec 2026, 01:00 NZDT)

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

## Where it stands (29 Dec, 01:05)
- Night half: finished in stills and in motion at preview quality, rich.
- The whole film as a moving preview: job m2 (640 wide), in the player.
- Judged at large size: the DAY HALF was too pale and flat beside the night. Being lifted now:
  * done in the code, looks right: handmade glazed tiles (each its own white, each catching the light a little differently: mats._china), a cedar ceiling (mats TIMBER on the louvres), less sky so the shade is deeper. Tried with `try=sky:7000/bg:1.4`; these numbers are to be made the standard ones in look.py; the shade perhaps a little bluer in the grade.
  * then: the sheets and speech bubbles as thicker, finer objects; the tray of stars under the second bubble is clumsy; sun on the person at 146 to 150; look at the band and posts of the new line close up.
- Then every scene once more at full size (job r1), realism and the biggest moments, everything in motion, and only then the final drawing.

### The tree (being built, 29 Dec)
Meaning: where the old line dropped its customers on a heap (x 27.75, y 1.5) the new line bends back, and inside that bend a big jacaranda stands. Sam's tile is carried towards it all through the day half (it is in the picture, far away, from 100 s on, in full blossom, in the middle at 104.5 to 106). Its blossom is deep violet, near the brand's indigo, NEVER pale lavender. While Sam gives the stars it is in full blossom; then the year goes by in one great wide shot: petals fall, green, gold, bare, blossom again; then back in to the bubble.
- Model: `assets/models/jacaranda_tree` (Poly Haven, CC0; z up after a turn; 24 x 19 x 19.3 m; trunk 230,112 triangles, branches 1,231,286 in 30,337 pieces, 60,378 leaves 0.15 to 0.75 m long, median 0.31). `film/sims/tree/parts.py` takes it apart into `C:/Nerodyn/story-film/tree/parts.npz` (every leaf's foot, way and flat side; the wood by pieces).
- Place: scale 0.62 (12 m tall), trunk at about (28.2, 3.35), turned 105 degrees (then no stem is in the line's way, and the crown's left end is at x 22.6, right 33, front y -3.7, back 9.5; `turn.py`, `turnlook.py`). The line's bend moves out with it: newline.py X1 26.0 -> 27.5. What still crosses the jobs' way (z 2.85 to 4.15 along the loop) and the space before the second bubble (x 22 to 26, z 3.6 to 7.5, y below 3.9) is pruned, and whatever hangs on nothing afterwards goes too.
- It stands in a low round bed with a kerb (that hides the floor's tiles under it: the storm and its physics stay as they are); it is there from t = 98.5 on (first seen at 99.6).
- Blossom and leaves: real small shapes on the leaf places, three kinds of blossom, one fern-like leaf; no see-through cards. Petals fall as a pure function of t, and lie on the white floor.
- The great wide shot: eye about (18, -20, 3.5), looking at (22, 3, 6.5), 55 to 58 degrees wide. Words at the upper left: nothing busy left of x = 22.
- New times, to be tried: stars 132.9 to 134.7, thanks 135.1, the year 135.6 to about 139.2, reminder 139.3, booked 140.7, away by 142. Then `B` in newline.py, look.sun_at, the board's "ONE YEAR ON", cards.py, meta and the player's table all follow.
- NO FLASHES: the light of the whole picture may go dark and light at most about once a second of film (the player's helper measured four to seven a second in m2 while the year goes by: over the safety limit for photosensitive people). The seasons do the counting, the sun moves smoothly.

### Faults found by the player's helper in m2, to be mended in the film
1. The year going by flashes (above).
2. 113.4 to 113.7: when the reply is wiped, the chosen "Wed 2pm" loses its middle first and looks crossed out: it must go as one piece with the rest (newline.py `sink`, `on`, `left`).
3. 77.27, 78.33, 79.47, 80.53, 81.67: the red badge says 58 for one single picture, then 57 again.
4. 35.6 to 36.6: a lit lamp passes right behind the inbox title: move it for that stretch.
5. 69.3 to 70.2: the board says "A YEAR..." cut by the top edge of the picture: all of it in the picture, or a blank board.
6. 42 s: "Eleven others have gone." ends at the tray's left brass rod: about 3% more room on the left (camera).
7. Start screen and way in must get the same grade (the way in was 1.6 times as light).
8. 49.4: the last letter of the first press's plate still stands at the left edge (small).

## Out now
- r1: 47 moments of the whole film at final quality, log plates (how good, and how long one takes: about 7 minutes each). `python tools/farm.py get r1`.

## STOPPED ON PURPOSE on 29 Dec 2026, about 01:00 NZDT (the owner switched the laptop off for the night). Going on:
1. In the same conversation; the owner writes "continue". Read this file, then `save/player.md` and `save/person.md`.
2. `git fetch` in C:/Nerodyn/wt/farm and C:/Nerodyn/wt/story: farm/film and story/film are the newest state (save/film and save/story are automatic copies of the folders, possibly half finished).
3. Start again in the background: `python tools/save.py --auto 15` (from C:/Nerodyn/wt/farm) and `python tools/farm.py get r1` (the 47 full-quality moments: drawn online while the laptop was off, kept there 10 days, until about 7 January).
4. Ask the owner once to keep the laptop plugged in, and ask the app to keep it awake.
5. The two helpers (player, person) go on where their notes stop. If they can't be woken, start new ones with their notes as the brief.
6. Then the next step: write `film/sims/tree/prune.py` (parts.npz -> film/data/tree.npz: turn 105 degrees, scale 0.62, cut what is in the jobs' way and before the bubble, drop what hangs on nothing, close the cuts, fewer triangles in trunk and limbs), then `film/tree.py`, then stills at 101, 105, 133.6, 137, 141 s.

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
