# The story film: how to come back to it (kept up to date; last change 29 Dec 2026, 21:20 NZDT)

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
- Final quality: `w=1920 spp=14 ss=1.5 plates=1 z=1 full=1 pack=1`: drawn at 2880 x 1620 and KEPT that large (`full=1`), packed on the machine itself as JPEG XL (`pack=1`, film/pack.py: made, read back, compared; about 2 MB each); 7 to 8.7 minutes a picture on a machine. All of it: 9,601 film frames (0..9600, sixty a second) + 240 of the way in (t -4..0) + 65 of the start screen (`door=0:65`) = about 1,200 machine-hours, 5 days at ten machines. The 34 resting stills need no drawing of their own any more: they are the same plates.
- The driver of the final drawing: `tools/rollout.py` (`state | step | again a b`), order in `story-film/final/order.txt`. Rehearsed on 29 Dec. Before the first real run: `film/plan.txt` must become every number 0..9600.
- After it: `develop.read16(plate)` gives a plate already held against its three neighbours on either side (tools/steady.py, the flicker filter: nothing is written, no folder between), `develop.develop(...)` the grade; the player's `tools/film/encode.py` asks for both itself and makes the picture smaller after that. With `film.meta.json` (`python tools/meta.py`, make it again at the end).
- Checks on the drawn pictures: `tools/pops.py <dir> fps=.. sheet=..` (anything that comes, goes or flashes in one picture), `tools/verify.py` (every final picture held against the preview of the whole film in farm/p3).
- Disk: plates about 20 GB, the owner's jpgs about 9 GB. The machines' results also stay on GitHub for 30 days.

## The film
A pure function of film time t, 160 s. P (screens of scroll) to t: 0 0, 2.4 14, 5 29, 7.8 44, 10.6 58, 12.8 68, 15 79, 18 98, 19.8 108, 21.8 120, 23.8 131, 25.8 143, 28 156, 29.6 160. By itself it plays at about 0.57 film seconds a second, with holds: 4.8 minutes.
Night (0 to 88): an old black factory; every tile is a customer's job; one with an amber edge is Sam's. The slow phone (53 of 100 leave), the in-tray all night, three stamps, the belt that ends in mid-air and the heap, one person at the wheel at 11:47pm. The turn (81 to 98): they let go, stillness, every lost tile lifts into one storm round them and lays itself down as the floor and wall of a white hall. Day (98 to 143): the same places answered: phone whose button is a doorway, an answer at 7:41pm and at 3:12am, three sheets that fill themselves in, the bend, a year on. 143 to 160: six o'clock, the lamp, the walk out to the sea.
The words are in the site's `content/story.ts` (unchanged but for one beat: "What it can't answer, it hands to you."). When each stands: `film/cards.py`; the player keeps the same. They stand at the upper left (the 3:12am one at the lower left).
Where things are and when: `film/timeline.py`, `film/newline.py` (`B`), `film/storm.py`, `film/camera.py`.

## Where it stands (29 Dec, 21:20): THE REAL DRAWING HAS BEGUN
- Sent at 21:11: run F01 (52479220027: the 34 resting pictures and three stretches of 40, `film/first.txt`, 4 a job, about 2 h) and behind it F02 (52479295916: the other 9,447 pictures, 237 jobs of 40, first every twelfth picture of the whole film, then the stretches of `final/order.txt`). F02 waits in the queue and starts by itself; ten machines at a time; about 4 to 5 days. SEND NO THIRD RUN WHILE ONE WAITS (it would take the waiting one's place).
- `cd C:/Nerodyn/wt/farm && python tools/rollout.py step 12` in the background, again and again: brings back what is finished, checks it, copies every picture into the owner's folder (`C:/Nerodyn/Story film pictures/Final film, every frame`), makes small ones to look at (`final/look`) and holds them against the preview (`verify.py`). `rollout.py state` says how far it is; `stop` stops; `again a b` sets pictures aside; `send` sends what is missing (after F02: the pictures whose machine ran out of time).
- What has to be looked at: F01's 34 rests large (above all 04884); its three stretches (1020..1059, 6384..6423, 7890..7929) in motion, raw and with HELD=1, for shimmer; one picture against the same one drawn on the laptop; then F02's first 801 pictures (every twelfth) with verify.py's list, before the rest is drawn.
- The laptop itself draws the start screen (`home.py door`, 65 pictures, 18 done at 20:55) and after it the way in (`home.py way`, 240 pictures, 15 to 20 h); the way in is therefore taken out of `final/order.txt`.
- **THE PREVIEW (farm/p3) IS COMPLETE AND PASSED**: 4,920 pictures and depths, words, flashes, pops, all sheets looked at. One thing was mended because of it: at "Let go of the wheel" the left hand seemed to grow out of the head. The camera now stands low behind the person (`camera.py`, keys 79.9 to 84.2): both arms fly open under the big gear. Drawn again as p5 and put into p3 (old ones in farm/p3-old); film.meta.json and the surfaces of 4884 and 5139 made again.
- **IT NO LONGER MATTERS WHERE OR WHERE FROM A MACHINE DRAWS** (`tools/starts.py`: 127 to 158 moments, coming from before, beginning there, coming back from later, laptop against free machines: all the same). Mended because of it: which tile of the storm takes which place is written down once (`film/data/storm.npz`, made by `python tools/bl.py tools/stormkeep.py`; to be run again, and `sims/jostle.py` after it, if the heaps or storm.py change); the old phone is always posed and lit (it was left as it was built between 47 and 66 s when a job began there; not visible in the picture, 0.1 of 255); the white bed of the new floor is hidden when a job goes back into the night.
- Jump check: nothing real from -4 to 160 s (year of the tree 135 to 139.5 s: hundreds of leaves and flowers move fast there, meant). The stop at 84.4 to 87.2 s (j3, j5) was the tool's own fault (tools/jolts.py did not write the places of what lay still before it switched to real ones); mended, j6 clean. THE WHOLE FILM IS FREE OF JUMPS.
- LIGHT: 64 samples against the film's 14 (job q2, three pieces of resting pictures, developed the same way): mean difference 1.7 to 2.4 of 255, side by side at full size nobody could tell. So nothing is drawn a second time with more light.
- F01's first 28 pictures are home (21:45): looked at large, all right; `verify.py`'s one remark (02055) is Sam's tile falling, a sixtieth of a second apart from the preview.
- The page was looked at with p3's pictures (door, P 0.4, 5, 11.1, 27.2 to 29.6): right; the player helper takes out the 15 px strip the scrollbar leaves at the right edge (the line of thirteen points becomes the scrollbar).
- Room on the disk made at 21:15 by deleting only my own test folders (38 GB free).
- Ids used on the farm besides: e1 e2 (cameras tried), p4 p5 p6, j3 j4 j5, g3, s1 s2 s3.

## How it stood before that (29 Dec, 19:05)
- The film is complete from the way in to the sea, in stills and in motion. Job r2 (105 moments of the whole film at final quality, `farm/r2`, developed in `out/r2`) is back and EVERY picture has been judged at size: excellent; the owner has them as Round 2 in `C:\Nerodyn\Story film pictures`.
- Mended because of r2 (not in r2's pictures; commits 97a6a78, 600b0c7, 20dc8ff, 4718b2b): lamps 2 and 3 clear of the words; the evening sun timed to the lamp; the line rises as one bow; the table's ring opens from its middle; a new photo on the phone with real hills and a deeper sky; the pale box on the evening floor (the mirror image of the fill light `ev.fill`: `visible_glossy = False`); the picked time "Wed 2pm" shines white (it was 2.8 to 1); **the violet is #5B3DF0 again by day** (`v` in newline.pose: 0.72 of the light by day, all of it by night and in the evening; the day's grade had moved since INDIGO was set).
- The person's last set: published 16:16:39 (small natural steps to the lamp, 147.9 to 149.6). Their files stay as they are from now on.
- Since then: the final plates are kept at 2880 x 1620 (compared at the size of a large screen: small print and gold lines are clearly crisper; same machine time), the player helper is asked to measure a third size of 2560 x 1440 for large screens; the tree lost one low limb whose tip hung like a violet ball behind the second bubble (film/sims/tree/trim.py; `off` in data/tree.npz; not yet in p3); the jump check over the whole film goes on in `out/jw` (compare with farm/j1 and j2: scratch newjolts.py; nothing new to 38 s but the flap board of the way in).
- The person's LAST set: published 18:04:08 (the left hand nearer the wheel, only 81.104 to 84.408 s changed, proven bit for bit; seen and good; commit 1b1aa77). Nothing more is published there; p3 does not have it, the final frames do.
- The packer works on the farm (job k1: three plates of 2880 x 1620 as jxl, 1.4 to 2.5 MB, right).
- NEW, for the page: THE LAMP IN THE READER'S HAND can light a finished picture truly (tools/handlamp.py is the model, its head comment the recipe). It needs the "surfaces" of a picture (matt colour, shine, facing, roughness, nearness: `shot.py -- w=1440 ss=2 spp=2 g=1 plan=film/rests.txt`, 20 s a picture on a quiet laptop); all 34 rests are drawn into `C:/Nerodyn/story-film/surfaces/rests`. About 0.3 MB a rest as AVIF. The player helper has it as a job after the encoder: the night's 21 rests first; by day no lamp (they have let go). If it is worth having in motion, the night's surfaces are a few hours on the farm, at any time: they have no light in them, so they need not be drawn with the plates.
- GOING ON: job p3 (run 52443513680, sent 16:46): the whole film as a moving preview, 640 wide, 8 samples, depth, 30 a second, -4 to 160 s, comes back to `farm/p3` at about 20:00.
- NEXT: (1) watch p3 as strips with words, measure flashes and contrast, give it to the player; (2) jumps over everything (`tool=jolts`); (3) right after p3: three stretches of 40 real final frames at 60 a second (1020, 6384 and 7890 onwards; `film/s1.txt`) as job s1: `python tools/farm.py send s1 10 "w=1920 spp=14 ss=1.5 plates=1 z=1 full=1 pack=1 plan=film/s1.txt"`, looked at in motion for shimmer, given to the player to measure the third size, then kept as the first final plates; (4) then the real drawing: farm/final brought up to date (its own commit "Film: F01" makes it a real merge: farm/film's side), all of `final/order.txt` (complete: first every twelfth picture of the whole film), `rollout.py step` again and again; the start screen (`door=0:65`) as a job of its own.
- The samples: 14 at ss=1.5 is enough (true-size crops of the press, the heap, the tree and the evening floor are clean).
- With the player helper: the encoder that reads the plates, the third stream (HEVC 10-bit beside AV1 10-bit and H.264), no file over 90 MB, all of `public/story` under 400 MB.
- The final driver has been REHEARSED (6 pictures, 2 machines, everything arrived, developed, copied to the owner's folder, kept small); its pictures were taken out again. The first real run may be named F01 again like the rehearsal: check that the new one is fetched.

- DECIDED (29 Dec): **"Let go of the wheel" also for the reader's own wheel.** By night the film moves only while they scroll; from the rest at P 15.38 on, when they let go, it goes on BY ITSELF (after about 2.4 s, then after each rest's own hold); any input takes over at once, letting go gives it back; an explicit Pause stands; back in the night it stands; not with reduced motion or a hidden tab. The player helper has it as its third job (after the encoder and the lamp).
- DECIDED (29 Dec): **the sound mirrors it, with real recorded instruments** (VCSL and VSCO 2 CE, both CC0): by night the scroll turns the music like a crank, by day it plays by itself at one beat = one tile = one second. The composer helper works in `C:/Nerodyn/wt/sound` (branch `story/sound`, from 1446a41), brief in `story-film/sound/BRIEF.md`, results in `story-film/sound/out/`; to be merged into `story/film` with its list "To wire up".
- The evening's lamp has opal glass (bright where one looks past the bulb) and the table's top is real oak (commit 72e60ec; not in p3 or r2).
- Four pictures at the final size are in the owner's folder as Round 3 (Sam close up, Get a quote, the press, the reply, the evening).
- THE LAPTOP HELPS with the real render: `python tools/home.py door` (the start screen, 65 pictures, into `final/door`: running since 19:00), then `home.py way` (the way in, 240 pictures, into `final/plates`), then `home.py end [n]` (from the end of the order). Lowest priority, six pictures at a time, stops with a file `final/home/pause`, goes on where it was. (`C:/Nerodyn/wt/final/assets` is a junction to the farm checkout's assets: never delete that checkout with a recursive delete that follows junctions.)

- IDEAS FOR THE END (cheap once the frames are there): a trailer of 30 to 45 s and the whole film as one file for the owner (social media, awards); the share card from a final picture.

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
- Grades: film/look.py (`_DAY` cev -0.18, contrast 1.34, sat 1.18, cool shade (0.880,0.972,1.150); `_LATE`; night 1.50/1.68/1.14). INDIGO (0.2727,0.1386,1.6199) at 0.6 to 0.72 of its light shows #5B3DF0 with the day's grade: change the grade and this must be looked at again.
- `sample_clamp_direct` 12 by night, 5 by day (shot.py): no steps on edges before very bright things.
- The evening's picture outside the door is toned by tools/eveningtone.py from out/evening_full.exr.
- The second lamp goes up out of the picture at 13.0 to 15.2 (it hung behind words); the empty board wakes with a ripple of flaps from -1.75 to -0.35.
- Checks: tools/jolts.py (every sixtieth compared with the next; run once more over everything before the final drawing), tools/words.py (every card on its pictures), tools/seen.py, walkcheck.py, flowcheck.py, stormcuts.py, trace.py.
- Resting stills: 2880 wide, one at each resting place of the player, at exactly round(t*60)/60, named in milliseconds.
- At the very end: tell the owner that the live site's fix for a black flash still sits unpublished on the branch `claude/intelligent-archimedes-x09sg0`; it goes when this ships. Publishing: `git fetch` first, ask if origin/master moved, `npm run build` must pass, docs/STORY.md and the round's note in CLAUDE.md.
