# The story film: how to come back to it (kept up to date; last change 1 Jan 2027, 15:55 NZDT)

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
1. `cd C:\Nerodyn\wt\farm`, `git status`, `git log --oneline -5`. Same in `C:\Nerodyn\wt\story` and `C:\Nerodyn\wt\sound`.
2. The film goes on being drawn while the laptop is off (runs F02 and B01, eighteen free machines). Bring it home: `cd C:/Nerodyn/wt/farm && python tools/rollout.py step 12` in the background, again and again (`state` says how far it is). Results are kept online for 30 days.
3. The moves of the whole film (run v1): `python tools/farm.py get v1` in the background, then `python tools/movescheck.py C:/Nerodyn/story-film/farm/v1` and `python tools/moveshome.py`; send missing ones again.
4. (The laptop draws nothing any more: the owner's rule. `home.py` stays unused.)
5. The Mac and iPhone test: `gh run list --repo artinamr/baybymaybe --branch test/safari`, `gh run download <run> -n safari-mac-macos-26` and so on into `C:/Nerodyn/story-film/safari/run3/<name>` (kept 5 days); read `log.txt` with `safari/firefox/read.py`.
6. The two helpers go on where they were as soon as they get a message: the player (`tools/film/workshop/player.md` in `wt/story`, "Where I am"), the composer (`C:/Nerodyn/story-film/sound/WHERE.md`). If they cannot be woken, those files are the brief for new ones.
7. Start `python tools/save.py --auto 15` again in the background, ask the app to keep the laptop awake. Then "Where it stands" below.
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

## The moments BETWEEN two film pictures (29 Dec, late evening)
What was promised stays: every one of the film's 9,600 pictures is drawn. But a reader scrolls at any pace, and screens of 90, 120 or 144 pictures a second ask for moments the film has no picture of. Until now the page faded one picture into the next, which shows everything twice where the camera is quick. From now on both pictures are MOVED to that moment.
- The brief and the numbers: `wt/farm/notes/between.md`. The sum as a model: `tools/between.py`. The player helper builds it into the page.
- The camera's part is worked out on the page (depth picture and camera keys, now one every 0.05 s from -4.05 s in `film.meta.json`; read turn and lens as cubics too). What things do by themselves is asked of the film: `tools/moves.py` (`shot.py -- tool=moves frames=-240:9600`): run v1 on the farm (40 jobs, four machines at once: `MOST=4 python tools/farm.py send ...`), home in `farm/v1`, to be put into `story-film/final/moves/`; the start screen's 65 in `final/moves/door`. It travels in the two colour planes of the depth strip (next to nothing in weight, +5 KB a picture in the storm).
- Against the truly drawn picture between two others (job y2, twelve places): faded 15.6 of 255 off and 20 % of the picture plainly wrong; moved 5.7 and 3.8 %. Looked at twice enlarged: Sam's tile, columns, floor and heaps as drawn.
- Traps found: `plan=` rounds to sixtieths (use `times=`); a paint without light (Emission strength 0) is no surface in Cycles: the camera saw two surfaces and added their numbers.
- The first two finished stretches (1020..1059, 6384..6423) do not shimmer (`notes/shimmer.py`): PASS.
- `verify.py` works its limit out for each batch: look at `final/verified.json` for anything over about 30 yourself. Its remarks on pictures with the tree (08087, 08490, 07890) are the clump of blossom that was taken away after the preview was made.
- A third size of the film, 2560 x 1440 (HEVC only, about 125 MB), is decided: `public/story` then about 550 MB (650 at the very most; GitHub Pages publishes 1 GB).
- Lamp in the reader's hand at 3:12 am: none (`tools/meta.py`).

## THE OWNER'S RULE FOR THE LIGHT HALF (30 Dec, 13:47), and what came of it: the newest first
- They saw old and new side by side and said: "honestly the old one is much much better in some", then: **"something in the middle is best. so we have a bit more detail like the new one but not everything is trying to get attention and not everything is oiled up and it mostly subtle like last one. that would be perfection"**, then: "my judgement was only for the light part the dark part is up to you".
- So the glossy white hall of the morning of 30 Dec (coat 1.0, lights in the glaze, brown cedar door, thick rims, green-grey shade) is GONE. **The middle look** (farm/film from aa00deb, "Film: mid2"): satin tiles (coat 0.50, rough 0.12, tilt 0.034, tones 0.728/0.776/0.814), joints 0.84, no lights in the glaze (`panes` 0), sky fill 5400, sun 0.75 degrees, the great door in pale limewashed boards (`door.wood` 2, `door.lime` 0.82), glass rims say 0.085 / say2 0.053 / sheet 0.036 (sheet 0.062 thick, roll 0.026), boards' own light 0.24, linen threads on the clothes (default of cl1), the evening outside quiet (gulf.py `calm` 0.80, `haze` 0.75, `thick` 1.15, `mist` 1.6, wind 2.2; made by tools/gulfmake.py into tex/gulf.exr), grades `_DAY` and `_LATE` near the old ones (soft lavender shade, creamy sun). Trials: jobs mid1 (m1 chosen over m2) and mid2 (final size, for the owner).
- In every picture of the light half ONE thing draws the eye; nothing looks wet; every rest is a composed still. The helpers know it.
- The dark half is mine to judge: it stays as rich as it is. The MORNING stays in the old hall from 38.6 to 61.4, but cool and clear (grade: tint 0.900/1.0/1.185, sat 1.07, contrast 1.67, ev 1.67). The three presses come nearer one by one: 1 whole and square from the front (plate SPREADSHEET, the first blow seen whole), 2 low along the belt, 3 nearest with PAID, then out.
- PACE: with six helpers at work the account's five-hour allowance went from 24 % to 88 % in 105 minutes (14:11; it refills at 16:20). So at most three helpers think at the same time; the others wait for pictures. All six were asked at 14:12 to commit and stop until 16:25; wake them one after another, the critical ones first (presses, person, line), then the player, then the repair, then the sound.
- The big clock stays at 6:00 PM to the end; the evening's reply says 6:00pm. farm/line a2106c7 is merged (fab8513): 72 to 107 s are cleared by the line helper.
- NEXT for the machines: jobs lg2 (78.6 to 99.0 in motion), jo1 (jumps), pf1 (seven proof pictures of the dark half). If they are right: `python tools/rollout.py again 2316 2628`, `again 3498 3690`, `again 3942 4098`, `again 4230 5334`, then `python tools/rollout.py extra 8 10 2316:2580 3516:4320 4320:5334` (72 to 88.9 s and what is left of the dark half beside F03). The light part 5334 to 6420 waits for the owner's yes to the middle look.
- **15:15.** The owner has the sheet BEFORE | IN THE MIDDLE (full size; folder `C:/Nerodyn/Story film pictures/Light half, before and in the middle`) and the question "Shall I draw the light half in this middle look?" (asked 14:15, not answered yet: do not draw 5334 to 9601 before their yes).
- Seen and judged by me while the helpers rest: **lg2** (letting go, storm, new hall 78.6 to 99) PASS, no jump in the new camera (jo1); **pf1** PASS (62.0, 70.0, 73.2, 76.8: only the linen on the clothes is new; morning 41.0 and 43.2 good with words); **pr3** (the three presses) PASS as a sequence, one wish: the round sign "1" must stand clear of the words (at least 4 % of the width to the right of "three times."); **da2** (the person by day, finishing at six) PASS as a sequence, very good; open there: the checks (walk to the card, speeds, jolts, words, head coming in from below at 116.8 and 122.9), the sheets' words may go back to the upper left.
- **B02** is drawing 72.0 to 88.9 and 58.3 to 72 for real (1,803 pictures, 8 machines, run 52656276408), beside F03 (10 machines). `tools/rollout.py extra` is new. redo.txt says what is still to come: 1116 to 1650, 2316 to 2628, 2628 to 3498, 5334 to 9601. (2316 to 3498 goes out together when the presses are final.)
- MINE TO DO: the sun's stripes over floor and wall at 128.5 to 130.3 (rest 129.78 "Paid online"): look.roof_at turns all louvres at once (k = s5(t, 127.5, 131.0)), so for a second every gap lets light through. Let them turn one after another, those over the picture only after 130.0 (check with a light-only preview made from look.gate, no drawing).
- The player's reader's lamp by night was brought down from 84..140 to 12..25 of 255: look at it; by night it should be felt (about 40 to 60), only by day nothing.
- **16:25.** Allowance refilled at 16:20 (next refill 21:20). Woken with written tasks: presses (sign "1" clear of the words, little wheel not behind "Again", jolts, rests, final commit of A; then C), person (head from the side, walk, jolts, words to the upper left, final commit), line (D, E, evening in li4/li5, slimmer button post, final commit), repair of the live page (last open checks, push the branch only), player (lamp by night 40 to 60 of 255, checks, encoder settings, first real cell). The composer still sleeps (8d89e2a: last balance, new WAV and MP3, docs/STORY-SOUND.md).
- DONE by me: look.py WANDER (129.85, 132.0): the bands of sun go over to the tree louvre by louvre (farm/film 1d3b8a3, pushed); checked with a light-only preview (scratchpad sunlight.py, sunscan.py: 30 edges a row before, at most 8 now). Not yet drawn; it is in the person helper's next trial.
- `rollout.py step 70` runs in the background and brings F03 and B02 home; at 16:01: 633 there, 6.5 minutes a picture, nothing failed.
- **16:57.** li6 seen (130.4 to 143.4, the button, the evening): PASS; the line helper lets the stars go with their words (by 135.4) and dresses the sawn limb beside the bubble with blossom (li7), then its final commit. pr4 (rests) and pr5 (presses) are on the machines. The button on the phone's page is mended (9265bbd in farm/film: white until 99.60; no finished picture is touched by it).
- The player: lamp by night 39 to 53 of 255, right; it mends a hard ghost beside the tiles and streaks on the lattice (crops come). First real encoding E00 (cell 4, pictures 93 to 194) went out and failed on the machine: relative path to the depth pictures; the player helper mends it in tools/film/encode.py and says when to send again (`python tools/film/farm.py send` in wt/story; it goes to branch farm/encode).
- `rollout.py extra` takes the word `way` now (the way in, 196 pictures still to be drawn). NEXT ORDER when the presses are final: `python tools/rollout.py again 2316 3498`, then `extra 10 10 way 2316:3498` (about 14 h on ten machines, when F03 has ended at about 1 at night), and redo.txt without 2316 to 3498.
- Checked by me on the finished pictures: no flicker on wall and floor (0 to 194, 4320 to 4399), nothing pops (tools/pops.py on final/look, fps=60) but the flap board spinning at 0.6 to 0.9 s, which is meant.
- The composer is awake again: last balance, then the new recording for the owner.
- **17:50. THE LIVE PAGE'S REPAIR IS READY** (branch fix/story-end, pushed: baa80cd and 0ef15a1 on top of master b494a91, a fast-forward; only components/story/film/clock.ts and Film.tsx). Read by me: good. Table of 30 tests against master's build: all pass but a 16 px slide when a phone at the form is turned upright (known, left). ASKED THE OWNER at 17:50 whether to publish it; to publish: fetch, see that origin/master is still b494a91, `git push origin fix/story-end:master`, watch the deploy, test live. Not touched, on master too: a single swipe UP on a touch screen is pulled back to the rest it left (the clock learns the direction only from wheel and drag; one line in update() would mend it: `if (this.touching && this.P !== film.P) this.dir = Math.sign(this.P - film.P);`). CHECK THAT THE NEW FILM'S PLAYER HAS NOT GOT THIS FAULT. Chapter dots after scrolling up may rest one chapter before.
- The presses: f190ddf on farm/press, PASS but for a star-shaped patch of lamp light on Sam's tile at 51.0 (54.2, 56.25): the helper makes it a soft round pool, then: merge farm/press into farm/film, `again 2316 3498`, `extra 10 10 way 2316:3498` when machines are free (F03 ends about 5 in the morning, B02 about 15:30 on 31 December). The camera differs from the old one up to 58.6 and dust until 58.9: when B02 has brought 3498 to 3540, `again 3498 3540` and draw these 42 once more. Player: meta and moves once more for 43.0 to 59.0; camera keys for every picture from each strike to 0.7 s after it.
- The player: lamp mended (PASS, a0e34c8), sound merged and wired (d393b66: 35th rest at P 21.517 = 118.300 s; the film by itself takes 299.8 s), E01 (cells 4 and 5) is being encoded. Asked for: sizes of the whole film in each choice of formats, under GitHub Pages' 1 GB for the whole site.
- The sound: new recording (6c37f2f, 5:16, -22.6 LUFS, 55 checks) sent to the owner at 17:15, copy in the pictures folder. No word yet.
- **17:42. THE OWNER SAID "Publish it"** (the live page's repair). Fresh build clean (47 pages, copy-guard), origin/master was still b494a91, local master fast-forwarded and pushed: master is now 0ef15a1 (run 52681270383; its deploy job waits for a free machine behind my own drawing). THEN: test live with `node table.mjs https://artinamr.github.io/baybymaybe/story/ live wheel,keys,button` (scratchpad) and tell the owner. The page's branch for the new film (story/film) must take these two commits in or replace them: its own clock.ts has no such fault, but the merge will touch the same files.
- E01 (cells 4 and 5) is home: HEVC 0.72 to 0.77 MB for 1.6 s, AV1 1.05 to 1.20, H.264 0.85 to 0.97, HEVC 1440 1.03 to 1.13, the 720s 0.5 to 0.57. The player looks at them on the page and gives sizes for the whole film.
- li8 (133.4, 141.75 with words): PASS; the loose sprig at the crown's far left still has to keep clear of "again." and "arrives." (line helper, then its final commit). da3 (person by day, 116.4 to 132.2, 142.2 to 145.8): PASS; the sheets' words go back to the UPPER LEFT (5.2 to 1 at least): tell the player when the person's final commit is there (its page has them at the lower left now).
- NEXT FOR THE OWNER: when da4's rests are home, show four or five of the light half's new scenes in the middle look, with words (118.3, 125.62, 133.4, 148.2, 154.58), and ask once more whether the light half may be drawn like that. (The question of 14:14 was not taken up; the machines have dark work until about 21:00 on 31 December.)
- **18:08. THE REPAIR IS LIVE** (0ef15a1; tested on the live page: wheel, button, keys: pass; told the owner).
- **THE WHOLE FILM'S WEIGHT** (player helper, real cells E01, new settings 66b9067: HEVC 29, HEVC-1440 28.5, AV1 44, H.264 27, the 720s 26 and 42): HEVC 87 MB, AV1 88, HEVC-1440 157, H.264 125, H.264-720 72, AV1-720 50, plain video 38, the rest 16: about 630, with the site's own 87 about 720 MB. DECIDED: all of it is published (GitHub Pages allows 1 GB). Weak spot: the violet tree in motion at HEVC 1080: a floor of quality for each cell (measure, and where it is under it encode again 3 finer), up to about 100 MB more in all. The files need not go into git: a release of the same repository, unpacked into out/story by the deploy job (idea of the player helper; to be set up and tried before the publishing; a Pages deploy has 10 minutes). Time: 104 cells about 4.5 machine hours, 20 minutes on 18 machines.
- The player's clock had the swipe-up fault too: mended (one stroke goes on to the next rest, both ways, by night and by day).
- **18:40. farm/line IS FINAL (357f310) and merged into farm/film.** May be drawn from its side: 107.0 to 143.6 and 150 to 160 (and 88.9 to 107.0 since a2106c7 with the button's mend 9265bbd): after the owner's yes to the middle look. Open there: jolts over 130 to 143.6 with the new camera (send `tool=jolts from=130 to=160` with the person's final commit); the evening reply's contrast at full size (wants 7 to 1). The stars go with their words 134.90 to 135.24 and no longer turn white (no sound for that at 135.0 to 135.7: ask the composer whether one is there).
- The player merges the two repair commits of master into story/film with its own files kept (allowed), then: camera keys sixty a second (tools/meta.py on farm/film is mine: it sends me the lines), the floor of quality, publishing by a release, the remaining checks.
- Still at work: presses (the star of lamp light, pr9 and pr10; then merge and draw 2316 to 3540), person (dj1, da4, da5; then the final commit: tell the player that the sheets' words go to the upper left).
- **18:55. THE LIST OF LIGHTS** (press helper's find): Blender keeps every glowing surface in a list it aims rays at; Sam's amber edge stands in it for his own face (which it can't light): the star at 51.0 and a face 25 to 44 % too dark; and all other tiles stand in it with a glow of zero. Off the list: no star, and about 30 % LESS TIME with the same light (single pictures of C). It makes ONE switch with a try number (`list=1` or the like). TO DO when its commit is there: seven pictures of the light half (101, 110, 125.4, 133.4, 148.2, 154.6, 159.93; w=1920 ss=1.5 spp=14 plates=1 z=1 full=1) with and without: time, and the same light (mean under 1 of 255)? Then on for everything still to be drawn. HOLD 38.6 to 59.0 until its commit (pr14, pr15).
- C (the 53): first strip of the new route is home (farm/pr10, 18.25 to 27.75, eight a second): large, one or two at a time; the light is being worked on.
- **19:15.** farm/press 605397c is merged into farm/film (cede355): `try=list:1` = nothing whose glow is zero stands in the list of lights (film/lamplist.py); default off. TEST **ls1** is on two machines (film/list1.txt: 101, 125.4, 133.4, 159.93, 110, 148.2, 154.6 at full quality, tag _l0 = as now, _l1 = switched): compare the time (the logs, shard*.log) and the light (develop both; mean difference, 24 px patches, the indigo beside bubbles and sheets). The press helper tests the indigo against a slow reference (pr16) and the seams at 38.6 and 59.0 (pr15), the star's cure (pr14): wait for its word before the switch goes on for good (HOW in tools/rollout.py gets `try=list:1`, or the default in film/lamplist.py).
- **19:50. farm/day IS FINAL (3408359) and merged into farm/film (48f8a98).** So the light half's scenes are complete: nothing of it is waiting for a scene, only for the OWNER'S YES TO THE MIDDLE LOOK (sheet of six new scenes sent at 19:45: `C:/Nerodyn/Story film pictures/Light half, new scenes in the middle look`) and for the test of the list of lights (ls1, waits for a machine). Least contrast of the sheets' words 4.8 to 1. The player was told: the platform's words at the upper left; camera keys sixty a second (tools/meta.py c8f5a2c).
- (The seven rests with words of the person's scenes were deleted to make room; they can be laid again from farm/da3 to da7 with `person/dev/day/rests.py`.)
- **20:15. The question "Shall I draw the light half of the film like these six pictures?" was put to the owner at 20:12** (sheet sent). No answer yet.
- **The star is gone: farm/press 1646ebc merged (90a7053)**, seen at full size at 47.4 and 51.0: PASS. The cure (Sam's tile is no lamp for itself, and the tiles beside him on the line are not aimed at from it) holds from 38.5 to 59.05; from 57.4 on it gives the gained light back softly (pr20 proves it): DRAW 2280 (!) to 3444 now, 3444 to 3540 after pr20. NOTE: 2280 to 2316 (38.0 to 38.6) is in no order yet: take it along (`extra 10 10 way 2280:3444`).
- On the machines: ls1 (list of lights, seven light pictures), ck1 (89 to 160 every half second, small, of the merged film: look at all of it before the light half is drawn), ck2 (jolts 88 to 160), ck3 (`film/ck3.txt`: eight dark moments of the merged film against the finished pictures; the joint at 88.9 with list 0 and 1).
- **list:1 for the light half from 88.9 on** (27 to 34 % less time, nearer to the truth); must stay OFF for 38.6 to 59.0; if the joint at 88.9 shows: draw 5334 to 5364 both ways and blend in linear light.
- The press helper looks whether Sam's tile in the light half (101.1, 110.8, 125.6, 140.3) has the same star: NOTHING of the light half goes out before its word.
- **20:20. LIST:1 IS PROVED FOR THE LIGHT HALF** (ls1: 101, 125.4, 133.4, 159.93 at full quality): the same four pictures took 34.3 min without and 19.6 min with it (43 % less, 4.9 min a picture); mean difference under 0.2 of 255, worst 36 px patch 3.2 to 4.5, over 3 in 0.05 % of the picture. So the light half is ordered with `try=list:1` (rollout's HOW for that order). Sheet: scratchpad light/ls1.jpg. Joint at 88.9: ck3 tells.
- farm/press 07706a2 merged (e360569): the cure of the star begins at 37.6. No machine's list may go over 59.05 (jobs of neighbouring pictures: border at 3543).
- **20:22. F04 IS IN LINE** (run 52702403124 on farm/final; starts by itself when F03 ends, about 5:00 on 31 Dec): the way in (196) and 2280 to 3444 (38.0 to 57.4, the new presses), 1,360 pictures, 136 jobs of 10, ten machines, about 16 h. `rollout.py extra ... later` puts an order in line like that (only one can wait there). If ck3 shows that the merged film differs from the finished pictures: `stop F04`, mend, `again`, send once more.
- STILL TO ORDER: 3444 to 3543 (after pr20; the pictures 3498 to 3540 that B02 brings are the old presses': `again 3444 3543` first), 1116 to 1650 (C, the 53), 5334 to 9601 (the light half, `try=list:1`, after the owner's yes AND the press helper's word about the star in the light half; more than 250 jobs of 10: two orders, 5334:7700 and 7700:9601).
- After F04 has started: start `rollout.py step 70` again so that it fetches F04 too.
- **20:48. ls1 whole:** by day list:1 gives the same light; in the EVENING it changes it: 148.2 (a warm strip of lamplight on the thigh that is missing without it; the table's top darker), 154.6 (the clock board's lower rows brighter). The press helper compares with a slow reference which is right: until then no order for 142 to 160.
- Seen at full size at 148.2: the person helper mends three things for 144.5 to 151.4: a black hollow at the right elbow, the deep hollow in the seat of the trousers, the left hand's fingertips showing between the legs. Its commit comes on farm/day.
- jolts 88 to 136 (ck2): two things to be settled by ck4 (94.883, 94.9, 95.967, 95.983, 96.0): the lamp's dome and stem come at 94.90 at (1080, 830), 22 px; the island's drum goes at 95.98 (`works.pit` hidden from 96.0). If they show: hide the table's things until the round has opened over them / hide the pit later.
- **20:52. THE OWNER HAS ANSWERED about the light half ("Shall I draw the light half of the film like these six pictures?"): "i dont kow up to you". So the decision is mine, and it is made: THE MIDDLE LOOK, as in the six pictures. The light half MAY BE DRAWN** as soon as it is right: the press helper's commit (Sam's tile, button, sheets, bubbles, the cut-off for direct light: pr23, pr25), the person helper's three folds (144.5 to 151.4), ck1 (every half second looked at), ck3 (joint at 88.9), ck4 (lamp at 94.90, drum at 95.98). Order: 5334:8640 first (88.9 to 144), then 8640:9601.
- **21:00. ck1 LOOKED AT WHOLE (89 to 159.5, two a second, the merged film): PASS**, nothing lost in the merges; the year, the deck (brown, grey, oiled brown again), the evening read well. ck2 (jolts 88 to 160): only petals, leaves, storm and handovers of equal parts; open: the two things of ck4.
- **21:20. THE WHOLE FILM IS DRAWN ANEW, WITH THE SHORT LIST OF LAMPS (`list:1`, now the default; `try=list:0` is as it was).** Why: held side by side (ck3 at 88.4, 88.9, 89.4; the press helper's pr15; ck5 at seventeen dark moments) the short list is right and better everywhere: the lamps' warm light lies on heaps, floor and storm, no smudges on the stack, no star on Sam's tile, less grain, and a picture takes a third less time. Against slow references without any cut-off: the dark half within 1 to 3 %, the light half within 1 to 2 % (pr23). Cut-off for direct light stays: 12 in the old hall, 5 in the clean one (without it the sun burns a white stripe into the floor at 154: the oiled look nobody wants).
  So: no joints anywhere. One rule: Sam's tile is no lamp for itself, all through the film (World.__init__, NewLine.jobs). F03, B02 and F04 were stopped; all older plates lie in `final/old` (may be deleted when the new ones are home); the owner's folder keeps an old picture until the new one takes its place (quick.py: by the time of the plate).
  **Sent: B03 (run 52710166203: way in, 0:1040, 1650:3450; 10 machines), B04 (run 52710218624: 3450:5334; 7 machines).** Next: 5334:8520 (88.9 to 142) when ck4 is home; 8520:9601 when the desk lamp at 148.2 (pr26) and the person's three folds are settled; C = **1040:1650** (the new route camc:1 leaves the old one from picture 1060 to 1650, not 1116!).
  Names: nobody's name stands twice in a picture any more on the belts, old and new (scratchpad belts.py, newnames.py; flow.face_first / face_second, newline.jobs); the prop under Sam's tile is Nikau's; seats.json dealt for camc:1. If C's camera changes: `python tools/names.py try=camc:1`.
  Words by day on ck1: least contrast 7.7 to 1.
- **21:28. Sent as well: B05 (run 52710926953: 5334:5680, 5780:8520; 14 machines) and d3 (run 52711048639: the start screen's 65 pictures, new light too: into `final/door` in place of the old ones, else the light jumps at the film's first moment).**
## 1 JANUARY, 17:20: THE HEAP'S NAMES DEALT ANEW TOO (B20, G2 IN PLACE OF B18, G1)
Where Sam's card comes to rest (64 to 69 s) Priya, Zoe, Ollie and Ravi could each be read two or three times, side by side and large. `python tools/deal.py heap`
deals them from all 64 prints (`film/data/dealt_heap.npz`, read by `lost.py` `dealt`/`names`): from picture 3465 to 4163 58 tiles of the drifts and 51 of the heap have
another name; of names 20 points or taller none is read twice, where it was up to 3 times. Who shows a letter at 3465, at 4163|4164 or anywhere in 3666 to 3807 keeps
theirs, so those finished pictures stay. 3853 to 4163 were set aside (`rollout.py again`) and are drawn again in B20, with all that B18 was to draw (B18 was stopped
before it had begun). The lamp's surfaces hold the prints too, so G1 was stopped as well: G2 draws the night's 21 with the new names.

## 1 JANUARY, 17:00: THE STORM'S NAMES DEALT ANEW (B19 draws 5288 to 5779; B14 stopped; nothing else to draw again in the storm)
At 89.6 s "Noah" stood in the picture six times. The heaps have 32 prints among 55,527 tiles; where 160 names can be read at once one came up to eleven
times. There are 64 prints. `tools/deal.py` (one minute, no Blender) deals them so that none is read twice at once as far as 64 names can do it (most: 4 in one
picture with 161 names; letters taller than 13 points: twice in 8 pictures, never more); `film/data/dealt.npz`; `storm.py` `names(t)`, from picture 5288 on,
when only the belt's own can be read (these keep theirs: nobody sees a name change: stamps 5287 and 5288 held side by side). The paint's own unevenness goes by
the old number (attribute "shift" in `mats.py`), so the floor is the same tile for tile at 5779|5780. `tools/namesakes.py` counts (`python tools/deal.py check`).
Run deal.py again if the storm's ways or its camera ever change.
- In the same go: the round of old deck under the person came clean only from 91.2 to 96.8 s and lay like a black hole among the white tiles at 92.0. Now
  mostly from 90.5 to 92.2 (`oak.from`, `oak.to`), and as before from 96.3 on.
- The light on the person (entry of 16:15) comes with these pictures. So that entry is DONE with B19: no `again` any more.
- When B19 is home: `changes.py` and `blinks.py` over 5280 to 5790, seams 5287|5288 and 5779|5780; then `deal.py check`.

## 1 JANUARY, 16:40: THE LAMP'S SURFACES FITTED THE PICTURES OF LAST WEEK, NOT THESE (G1)
What the lamp in the reader's hand goes by at a rest (`surfaces/rests/*.g.jxl`, drawn on 29 December) is older than the cards' mended ways, the
clothes and some cameras: at 850 one card stands 12 points beside the finished picture, at 2364 one 12, at 2540 two about 20 (the light would have had a
second edge beside them). Drawn anew on one free machine: run G1 (`w=1440 ss=2 spp=2 g=1 plan=film/nightrests.txt`, the night's 21). When home:
`farm.py get G1`, then `python tools/restfit.py C:/Nerodyn/story-film/farm/G1` (edges of the two laid over each other, piece by piece; runs for the
pictures that are home); if all is under 2 points, copy them over `surfaces/rests`. The four rests 2844, 3060, 3252, 3375 come from B11, which has the
OLD code (5b0c78f): if they do not fit, draw these four with that commit's code. By day there is no lamp: the day's surfaces are never used.

## 1 JANUARY, 16:20: THE TREE'S SHADE AT 98.6 s (K1)
The tree is in the hall from 98.6 s on, outside the picture; the shaded wall turned up to 6 of 255 darker from one picture to the
next (5915 | 5916). Found by the new `tools/blinks.py` (light that jumps on a surface; the whole film as far as it was home has been
read with it: nothing else). Mended by K1: 5916 to 5975 drawn once more without the tree (`try=tree.on:99.7`), then
`farm.py get K1` and `python tools/fadein.py C:/Nerodyn/story-film/farm/K1 5916 5975` (lays the two over each other, more and more of the
one with the tree; the old plates go to final/old/fadein: keep them until the film is packed). Afterwards `blinks.py 5890 6000`.

## 1 JANUARY, 16:15: ONE LIGHT IN THE STORM (to be drawn again: 5328 to 5382, WHEN B14 HAS ENDED)
The light that finds the person in the eye of the storm (look.py `eye.key`) was hidden behind the lamp that is drawn up
right through it: it came from one picture to the next at 89.717 s (5382 | 5383). Mended (the lamp neither shades it nor
shows it). The pictures 5328 to 5382 that are home or come home with B14 are still the old ones. So, when `rollout.py
state` says that B14 has ended:   `rollout.py again 5328 5383` (two numbers, nothing else; the second is not included)   then
`rollout.py extra 4 14 5328:5383`.

### 1 JANUARY, 15:55 (newest; where it stands)
- **MENDED IN THE FILM (bc5e2f0), everything that hung on the old belts:** the cards on the climb and the ramp trembled thirty times a second (a path of forty straight bits a piece; now two thousand, direction from the curve itself); 53 cards at the phone's platform, four at the broken end and the eleven off the pile jumped up to 16 mm and spun at once where a simulation took them over; Sam's fall was kicked at 63.55 s; a step of 5 mm onto the climb at 28.55 s. `lib.Taken` / `fade` / `fade_v`: a thing handed from a rule to a simulation keeps its place, speed and turning, and the difference dies away. Checked in numbers (scratch tools), `flowcheck.py` 0, the camera is the same to 0.3 mm (so `film.meta.json` stays).
- **Drawn again because of it: B18** (run 53076067285, 84 jobs, 12 machines): 1701:2001, 3808:3853, 3465:3666, 2402:2430, 1034:1650 (the last had not been drawn yet). B10, B16 stopped; their rest is in B18. Everything that trembled by less than half a point of the 2880 was left as it is.
- **The record of movements v5** (run 53076098475, 18 jobs) is ONE record for everything mended: storm, blossoms, belts, falls and single pictures; v3 and v4 were cancelled, v5 takes their place in `wt/enc` `tools/film/farm.py` `MOVES`. Home with `farm.py get v5`, `moveshome.py C:/Nerodyn/story-film/farm/v5 over`; then `leaps.py` (nothing in 87 to 97 s), `halts.py`, `tremble.py` over all of it.
- **Packing:** E05 stopped (its cells 0 to 12 and 22 to 30 are home, good for looking only). **The whole film is packed in one go when the last picture is home** (all 104 cells on twenty machines: an hour and a half to two), not piece by piece. New: `tools/film/reading.py`, the print on the cards is measured by itself and made finer where it goes soft (ROI for x264/x265; AV1 up to three steps finer). Cell 9, HEVC: print left 0.891 -> 0.934, 1.41 -> 1.65 MB. **E06** (run 53078213155) is a sample of twelve scenes (5, 25, 45, 49, 66, 71, 79, 83, 93, 95, 100, 102) to learn the final weight (all of it with the site must stay well under 1 GB) and to look at the tree, the evening and the line.
- **Mac and iPhone (safari/run5):** everything right by the page's own numbers, 0 errors; only leaving and coming back on the phone was not reached (the job ended at 39 minutes): once more with the final film.
- Tools new today: `changes.py` (everything that comes or goes between two finished pictures; `skip=` the board and the badge), `halts.py` and `tremble.py` (over the record of movements).

### 1 JANUARY, 14:45

- **THE PULSE, cured** (the packed film lost a little of its faint lines through every 24 pictures and had them all back at the key picture, two and a
  half times a second; worst in HEVC, which the owner's own laptop plays). Measured on the joints of the white wall (strip `wall`, 6288 to 6359) with
  `truth.py` and `wallonly.py` (scratchpad): 52% of the lines left just before a key picture and 68 at it. Now every eighth picture is finer
  (`finer()` in `tools/film/encode.py`: zones, x1.89), the others lean on it; no SAO, deblock -2; the key picture itself less far above the rest in
  H.264 (ipratio 1.4). AV1 builds its pictures like that by itself; `qp-scale-compress-strength=2` gives the same lines with a sixth fewer bytes.
  Left now: HEVC 82 to 83% of the lines (was 75), swing at the key pictures 0 to 3% (was 9), H.264 2% (was 12). What did not help: averaging
  neighbours before packing, SAO off alone, x265's own mcstf (does nothing in this build); strong psy settings look dirty.
  Qualities now: HEVC 28, HEVC 1440 29.5, AV1 41, H.264 27, h264-720 26, av1-720 40. Weight of one viewing: HEVC about 110 to 120 MB (was 97).
  **So E02, E03 and E04 are void; E05 (run 53069438809) makes 61 cells: 0-12, 22-30, 39-49, 64-72, 75, 77-84, 92-96, 99-103.** Commits a48c997 and the
  one after it in `C:/Nerodyn/wt/enc` (branch enc-film) go into `story/film` with the MOVES commit; those called "Film, encoded" do not.
- **The evening (8520 to 9600, B13) is all home and looked through in motion**: no flashes, every word right, one fault: at 151.0 seven blossoms lay on
  the floor from one picture to the next (`film/breeze.py`, ON). Now they come in over the floor from the left with the first draught of the opening door
  (`FIRST`), one after another, and lie where the wind takes them from. Ordered as **B17 (9051:9142, run 53068909880)**, their movements as
  **v4 (9048:9143, run 53069056321)**: `farm.py get v4`, `moveshome.py farm/v4 over`.
- The player's helper has finished (`save/player.md`, branch story/film d766cce): nothing that happens in a hidden tab ends anything any more.
  A fourth round on a Mac and an iPhone with that build and the preview film is under way (branch test/safari; `probe.js` counts seen time now, the
  phone goes away and comes back).
- Words on 57.6 to 76 and 145.8 to 150.5: all right (the least 5.2; 4.4 for the last pictures of a title of 55 points, where 3 is needed).

### 1 JANUARY, 13:40

- **The doorway (28.34 to 29.46 s, pictures 1701 to 1767), mended and ordered as B16** (run 53062406385, 5 jobs). A tile's soft mirror image in
  the gate's steel jamb went from pale to brown in ONE picture, tile after tile (28.67, 29.0 s). Why: the old page's light is one sheet 3 cm in front
  of the glass; a tile comes through the doorway and passes the sheet's plane with its whole face at once. Now, while only the doorway is in the
  picture, the light comes from the four pieces of the page round the opening (`film/phone.py`, DOORWAY, `phone.glow.*`, the same power in all): the
  tile dims little by little. Tried on the laptop (a corner only, five moments): right. The seam at 28.34 lies where the queue's side is behind the wall.
- **The packed pictures look paler than their source in ffmpeg: that is the lift** (`--lift 1.0`: y = x(1 + (1-x)^3), undone by the page). With it taken
  back (scratchpad `encnum.py`) the tint is within 0.3 of 255 in HEVC and AV1, 0.8 in H.264. Right.
- Words, all finished pictures, with the page's own ground: the least is 5.0 (40.4 s), most 7 to 10; needed 4.5. Still to measure: 16.2 to 27.0,
  45 to 82, 94.9 to 98.7, 132 to 150.5 (their pictures are on the way).
- Packed and home: cells 0 to 11, 64 to 69 (E02). Under way: 70-72, 75, 77-83 (E03), 12, 22-30 (E04). Next: 39 to 49 once looked through; 21 after B16.
- Looked through in motion: 3450 to 4131 (Sam's fall, the landing, back to the machines): right.

- **1 JANUARY, 13:20. THE SUN JUMPED AT 118.0 s: mended (B15). THE BADGE STAYS RED. THE PACKING HAS BEGUN (E02, E03).**
  **The sun:** `look.py` had another sun before 118.0 than after it, and it was already bright when they changed: a whole hall's light moved in one picture (`finals.py`: 118.0 s). Now it sinks and reddens while the hall darkens for 3:12 am and climbs again with the light (`FALL`, `RISE`, `low_at`, `day_sun`; tries `low.*`). Only 113.6 to 114.7 and 116.9 to 118.0 s differ: **B15** (6817:6882 and 7015:7080, run 53058340568).
  **`tools/lightsteps.py`** (new): every light, the air and the grade through all 9,841 pictures in ten seconds; says what moves further in one picture than twice what it does before and after. It finds the old fault and nothing else in today's film (two lines about `fog` are the shade in the pit, which is under a closed floor by then). The evening's own lights (`evening.py`) were read by eye: all eased. p3 as a whole was searched too (light of 16 x 9 patches, the change against its neighbours): nothing but the camera passing things.
  **The badge of the inbox** (33.35 to 40.9 s) came up to its lamp and film bleached it to salmon. `comp.py` `_red()`: a strong, pure red is held when the picture is DEVELOPED (nothing drawn again); `look.grade_at` switches it on for 33.0 to 41.4 s only. Cells 23 to 28 therefore need farm/film 36ee9bd or later (they were not packed before it).
  **The packing** is done from `C:/Nerodyn/wt/enc` (branch `enc-film`, from story/film): `PYTHONIOENCODING=utf8 python tools/film/farm.py plan E04 --cells ... --per 2 --machines 4`, `send`, `get E02`. Its first commit (the moves v2 and v3 in `MOVES`) must come into story/film; the commits "Film, encoded" must not. E02 = cells 0 to 11, 64 to 69 (run 53056222407), E03 = 70 to 72, 75, 77 to 83. Cells 73, 74, 76 wait for B15, 57 to 63 for B14 and the moves v3. First cells looked at beside their source: right.
  `film.meta.json` is the final one now (a camera key for every picture; the one before: `save/film.meta.v1.json`); `final/moves` = v1 with v2 over it, v3 still to come over it (`moveshome.py farm/v3 over`).
  Words on finished pictures measured: 9.9 to 15.4, 99.9 to 101.6, 108.0 to 113.2, 114.8 to 117.0: all between 9 and 11 to 1. Still to be measured: everything from 120.4 on, and the night from 16 s on.
- **1 JANUARY, 12:35. THE STORM'S TILES TURNED OVER IN AN INSTANT: mended, 5234 to 5779 are drawn anew (B14, run 53055533423).** (The laptop slept from 31 Dec 15:41 to 1 Jan 12:10; the machines went on.) Seen by `tools/finals.py` at 90.2 s and followed up: a tile that turns into the wind, or out of it into its place, takes the shorter way round, asked anew for every picture, and that way swaps sides when the two stand half a turn apart. 4,218 such leaps in view between 87.6 and 93.0 s; more than half of all tiles did it once.
  Mended in `film/storm.py` (`when()`): each turns in a time in which the two are never half a turn apart (worked out once: `tools/turnkeep.py` -> `film/data/turns.npz`); how they make way (`film/sims/jostle.py`) worked out anew for it: fewer cut into one another than before (67 pairs instead of 79, 16 instead of 23 deeper than 3 cm, at most 7.9 cm instead of 18). `tools/stormturns.py`: no leap left; quickest turn 8 degrees a picture. Seams: up to 5233 and from 5780 on nothing differs in view (scratchpad stormdiff2.py).
  Everything else that moves in the film was searched for the same fault with `tools/leaps.py` (over the moves v1 + v2, all 9,840): nothing but flaps of the clock, falling cards, the belt's rollers and the leaves of the year. The moves for the storm: v3 (5232:5782), on top of v2.
  B12 still has 5234 to 5333 in its last eight jobs with the old storm: they are not taken in (state.json: its names end at 5233); `rollout.py stop B12` when only those are left.
  Home: way in to 921, 5780 to 6495; v2 (moves) in `farm/v2`.
- **31 DEC, 15:45. BACK AT WORK (since 13:14; the laptop slept from 13:24 to 15:30).** The machines drew all night: about 190 jobs done at 13:14, 220 at 15:32; the rest until about the morning of 2 January. `rollout.py step` gives a download two and a half minutes now (one that died while the laptop slept would have waited for ever) and brings three at once.
  Done: d4 home and in `final/door` (the old ones: `final/oldair/door`); pr32 looked at: PASS; the first pictures from 88.9 s on: collar clean by day, PASS; mt1 against the finished picture's depth at 100.0: nothing off (0.00 %); **the moves v2 are ordered (run 52869744818)**; **`C:/Nerodyn/story-film/film.meta.final.json` is made with all scenes merged: at the joining it becomes `film.meta.json`** (the old one is kept as `save/film.meta.v1.json`).
  New: `tools/finals.py` looks every unbroken stretch in `final/look` through (pops, light, jerks) and keeps a book, `final/finals.json`, of what it has seen.
  The iPhone round of last night (run 52714305008, `safari/run4`): every picture right, one real fault: a tab loaded in the background gives up on the film. The player's helper mends it, then its last checks, then the round with the new build.
- **23:15, 30 Dec. THE LAPTOP GOES OFF FOR THE NIGHT; THE WHOLE FILM IS IN LINE ON THE MACHINES (nothing is left to order).** Running or waiting: **B09** (light half 5334:8520, run 52722828022), **B10** (way in + 0:1650, run 52727897411), **B11** (1650:3450, run 52727938641), **B12** (3450:5334 less 48 at home, run 52727983467), **B13** (the evening 8520:9601, run 52728051750), **d4** (start screen, 65 pictures). About 700 jobs, some 50 hours of 20 machines. B03, B04, B07, B08 and d3 were stopped on purpose.
  **Why once more:** the light standing in the air under a lamp throbbed when the camera moved (72 slices that stood still; up to 90 of 255 off right under the lamp, another in every picture). Mended in `film/comp.py` (`_by`: the light close to a lamp gets its own fine window that goes with the lamp), checked with `tools/airdump.py` + `tools/aircheck.py`. By day there was nothing wrong, so B09 went on. The 139 pictures of the way in with the old light lie in `final/oldair` (delete); 03450 to 03538 (no lamp near) stay.
  **TO GO ON, in this order:** (1) `cd C:/Nerodyn/wt/farm`, `PYTHONIOENCODING=utf8 python tools/rollout.py step 60` in the background, again whenever it ends; `python tools/save.py --auto 15` in the background; keep-awake. (2) `python tools/farm.py get d4` -> `final/door`; look at the first pictures from 88.9 on (the collar by day), at the way in (`tools/pops.py C:/Nerodyn/story-film/final/plates fps=60 from=-4 to=-1.7`: nothing may throb under the lamp), at pr32 (`farm.py get pr32` in wt/farm-press: 146.4, 148.2, 149.7: hand, thigh, table top). (3) Moves: mt1 is home (`farm/mt1`), hold it against the depth of the new pictures (scratchpad mt.py or `tools/movescheck.py`), then `MOST=4 python tools/farm.py send v2 40 "tool=moves frames=1040:1700,2560:3560,4680:9600 most=300"`. (4) Wake the player's helper: "go on"; its first command stands at the top of `save/player.md` (story/film 39aef05: all eight faults mended, some checks still to run). (5) With its finished build: the round on a Mac and an iPhone again (branch test/safari, `mkzip.py`; add codec=tape on the phone; the last round's Mac never started). (6) Then "The last steps, in order".
  The three helpers of the drawing (presses, person, line) are finished. The person's folder is down to 1 GB; 3.55 GB of its old tries lie in the Recycle Bin (the owner may empty it).
  Then the moves anew (`tool=moves`, eighteen seconds a picture, no light in them) for what changed since v1: 1040:1650, 2580:3540, 5334:9600; and `tools/meta.py`.
  How long: about 9,900 pictures, five minutes each with everything, twenty machines: until about the evening of 1 January.
  GitHub answers 5,000 questions an hour: farm.py now asks every 50 seconds (it was 8), rollout takes no answer for no answer.
  Room on the laptop: everything of the film 24 GB now; the whole film as plates 16, as jpgs 6.4: before the evening of 31 December `final/old` (3.9 GB) goes, then `out`, `dl`, `person` work, tests in `farm/`.
  Seen: the evening reply at full size has a contrast of 9.9; 154.6 is beautiful.
- **21:50. WHERE THE DRAWING STANDS.** Under way: B03 (n04000 to 03449 without C), B04 (3450 to 5333), B07 (C, 1040:1650, run 52715264671), d3 (start screen). B05 stopped at once ("storm.npz does not fit": the storm's check compared the names too; mended in 2abc121, checked here without drawing) and B06 was pulled back by me before it had begun (the person's sleeve at the card gets the same cure as at the lamp).
  STILL TO ORDER: **the light half 5334:8520** after the person's next commit on farm/day (card, 117.6 to 118.5; 16051f0, the three folds at the lamp, is merged) and **the evening 8520:9601** after the press helper's commit (the desk's table asks its own lamp oftener, 142 to 150.1). Best in one run: `extra 14 14 8520:9601`.
  Then the moves: `tool=moves frames=1040:1700,2560:3560,4680:9600` (moves.py takes several stretches now; test mt1 is out), 40 jobs, four at once; home with `farm.py get v2`, `moveshome.py farm/v2 over`, `movescheck.py` (now against the finished pictures); in `wt/story/tools/film/farm.py` a line on top of `MOVES`: run, "v2", of [[1040,1700],[2560,3560],[4680,9600]], parts 40. The camera's keys: `C:/Nerodyn/story-film/film.meta.new.json` is made (18.25 to 27.3, 43.15 to 58.35, 78.65 to 88.75, 112.35 to 160 are other than in film.meta.json); make it once more when the last scene is merged.
  THE PLAYER IS FINISHED (story/film 554148e; report in save/player.md; server 3140 shows it with the old preview). Third round on the Mac and the iPhone: run 52714305008 (branch test/safari, page and film in the draft release story-test). A fresh reader goes through its code (his findings to be mended before the merge).
  Freed on the laptop: old trial pictures, 5 GB; everything of the film about 18 GB now. `final/old` (3.9 GB) goes when the new ones are home; `person/work/final` (2.5 GB) is to be thinned when the person is finished.
- `fast` (a quicker surface after the first bounce, job ab1): the same picture, no time saved; switched off.
- Merged into farm/film: farm/line up to 107.0 s (19546d5), farm/press as far as it is harmless after 58.6 s (20b0969). So 72 to 107 s may be drawn for real as soon as the strip lg2 (78.6 to 99.0 in motion) and the owner's answer to the middle look are in.
- Times that are new: rest 118.300; hand on the card 118.0; button 125.55; lid of the laptop about 146 to 147; pulse in the bubble 152.90, its evening reply 153.20 to 154.60; the line all but stands from 153.0 to 155.6.

## Where it stands (30 Dec, 13:10): the newest first
- **THE WHITE HALF IS BEING MADE NEW, because the owner found some finished pictures "not nice at all", and they are right.** The plan everybody works from: `wt/farm/notes/rework.md`. The drawing of everything from 18.6 to 27.5, 43.8 to 58.3 and 72 to 160 s starts again when it stands.
- **More light samples are NOT the cure** (tested: 64 against 14 is nearly the same picture, path guiding gains nothing). The fault was the look: flat light, one even white everywhere, a yellow and blue grade.
- **THE NEW LOOK (commit ef60d1b, "Film: h6"), the defaults now:** glazed tiles (`tile.coat` 1, `tile.crough` 0.04, `tile.cior` 1.6), each a little askew (`tile.tilt` 0.09) and with its own white (`tile.lo/md/hi`); darker joints (`bed.k` 0.68); soft tall lights in the wall behind the lens that ONLY the tiles see (`panes` 7, light linking: on the boards they lay over the words); half the fill (`sky` 3500), crisp sun (`sunang` 0.5); the great door of cedar (`door.wood`); thick clear glass round bubbles and sheets (`say.rim`, `say2.rim`, `sheet.*`); the boards glow a little (`own` 0.40). Tried and dropped: the sun from over the wall or along it (all dull shade), hard windows for the glaze (ragged patches, and they lay over the words), `skygl`, more shafts.
- **SETTLED at 13:12 (commits f34276b, 2e26649):** exposure of the day `cev 0.16, contrast 1.42, knee 0.43`, late day as in look.py; calmer wall (`panes` 5, `tile.tilt` 0.08); blossoms in three violets with sun-bleached heads (`petal.*` in tree.py); the boards' own light goes out with the lamp (149.98 to 151.5). Judged on h6 and h7, all good; grades sit in look.py and need no new drawing.
- **THE EVENING OUTSIDE THE GREAT DOOR IS NEW:** a photographed sky (Poly Haven `flamingo_pan`, CC0, 16k, cut on a free machine by `film/gulfsky.py`, its birds taken out), the island, our own sun, and a SEA THAT MOVES, worked out for every picture (`film/gulf.py`: 110 waves, a function of t only, 3 s a picture). Put together once by `tools/gulfmake.py <folder of ev1>` into `film/tex/gulf.exr`. The terrace is laid with the floor's own tiles and ends at y 18.99. First drawn check: ev2 (13:27): GOOD, sky, sea, terrace and the last picture (159.95) are as wanted; nothing left to tune.
- **Samples decided: 14 for the white half too** (148.5 at 14 against 28, side by side at full size: the same). But the new look takes longer: 9 to 15 minutes a picture by day (night 7), so the whole film is about 75 hours of 18 machines. Being tried to win some of it back: `Mat.fast` (lib.py): light that has been scattered once sees plain colours instead of the full finish (job ab1, `film/ab.py` draws two ways on one machine and times them). `try=fast:0` turns it off.
- **The person's clothes get threads** (person.py `_cloth`: slubs, streaks; `cloth.*`): from six metres off they looked like clay. Job cl1 compares two strengths with the old finish.
- New beat, being built by farm/line: from 153.2 the speech bubble answers a late enquiry by itself ("6:02pm / Hi ..."), because it hung there empty in the widest picture while the words say "New enquiries still get a reply tonight".
- **A MORNING in the old hall** (`look.morning(t)`, 38.6 to 61.4): from "9:13 AM" until the invoice is paid the thin blades are pale day, then it is night again.
- The roof's sun is gone by 152.9, before the low one stands in the door (never two suns).
- **The letting go (78.8 to 87.6) has a new camera**: a round swoop to the person's right side, the hands come off in close-up, then slowly round behind. Sam's tile no longer stands on nothing at 65.7 to 68.3: it tips back against one that stands there (`sam.tips`, `lost.PROP`).
- Three helpers build the weak scenes on their own branches: `farm/press` (the three presses, the 53), `farm/day` (the person in the new way, six o'clock), `farm/line` (the tray that comes down, the Send button, Sam's finished deck round the tree). New resting place at 118.3; the Quote prints from 123.6; words of 120.4 to 130.2 go to the lower left.
- **Macs are no use**: Cycles hangs for ever on GitHub's Mac chip. Stay with the 18 Windows machines.
- F02 and B01 were stopped. F03 (order.txt: only 0 to 18.6 and 27.5 to 38 s, which nothing changes any more) draws on some of the machines. The whole order is kept in `final/order.all.txt`: put it back when the rework stands, then `rollout.py again a b` for the stretches above.
- `final/redo.txt`: stretches whose pictures must not go into the owner's folder (quick.py reads it). The 658 pictures taken out of it are in `checks/`.
- **THE LIVE STORY PAGE HAS A FAULT (published version):** nobody can scroll past the film's end to the form, and the closing "Get your free audit" does nothing. The repair is prepared on the branch `fix/story-end`; it goes out only on the owner's yes.
- The owner said: everything in the highest quality on the laptop, under 30 GB in all; nothing on Cloudflare; the laptop draws nothing.

## How it stood at midday (30 Dec, 12:15)
- **THE OWNER'S RULE (30 Dec, morning): THE LAPTOP DRAWS NOTHING ANY MORE** and is not run hot: no Blender here, no `home.py`, no encoding of the whole film, one browser at a time; whole passes go to the free machines ("stick to that 20").
- **18 free machines** (the account may have 20 at once; two stay free so that the site can still be published): F02 (52479295916, ten, from the front of its list) and **B01** (52627955342, eight, branch `farm/film`, 3,735 pictures, 34 a job: the way in, then F02's list from its END backwards). `rollout.py step` fetches from both. When F02 reaches what B01 has drawn (about its job 148): `python tools/rollout.py stop F02`, then `send` for the few that are missing (jobs run into their time limit and leave three or four pictures undrawn).
- A picture takes 7.2 to 8.1 minutes: at 18 machines the last one comes about Friday 1 January, late evening; then about a day of putting together and testing. (The owner was told "around Monday 4 January, then about a day".)
- **THE WHOLE FILM HAS BEEN JUDGED IN FINAL QUALITY** (902 pictures, two or more a second, from the first second to the last, `tools/look.py` for the sheets): no weak shot. Still to look at when they come: 15.6 to 16.8, 97.2 to 98.4, 105.6 to 106.0, 107.2, 113.6 to 115.2, 122.0 to 123.2, 129.6 to 131.2, 138.0 to 139.6, 154.8 to 156.0 s. A fresh juror (a helper that has seen nothing before) was asked for its five weakest moments at 12:05; its folder is `story-film/critic` (sheets in order, `motion.py` for how something moves).
- `rollout.py step` now develops the owner's pictures with `tools/quick.py` (a colour table for ffmpeg, half a second a picture instead of five): the film itself is still developed by `develop.py`'s own sums.
- The start screen's last eleven pictures: job d2 (runs since 11:31). Moves of the whole film: 9,840 of 9,840 home, checked, in `final/moves`.
- **SAFARI AND iPHONE: PASS.** The black area on GitHub's Macs is the machine, not the page: there no canvas at all reaches the screen (a plain test square, webgl.org and three.js examples are black too). Read back from the canvas everything is right: HEVC unpacked by the hardware, no errors, 17 ms a picture while scrolling, the three encodes the same colours within 0.7 of 255 as a whole. A last round with the finished film before publishing.
- **Can the Macs draw?** On 28 Dec a test on a Mac's graphics chip (Metal) hung for 40 minutes without a word. Being asked again properly: branch `test/metal`, run 52632026896, `story-film/metal`. If it works, five of the twenty machines may be Macs and each may be worth several.
- The moved in-between moments work in the page's own shader, at all twelve places within 0.11 of the model's numbers; 1.4 to 1.6 ms on the laptop's card.
- The share card (`public/og/story.jpg`) is the film's own picture at 8.4 s, signed: `node tools/qa/storycard.mjs <picture> <base>`. The site's CLAUDE.md on `story/film` has the round notes (37) with {{DATE}} and {{VERDICT}} to fill in; the old story rounds are condensed there. `tools/film/workshop/` (trial scripts) should not go to master: take it out in a commit of its own before the merge.
- **WHERE THE FILM'S FILES LIVE. The owner, 30 Dec, 12:05, asked about Cloudflare: "I don't know, bro. For now, I have the highest quality things. Maybe on my laptop or anything. If the total is less than 30 gigabytes, it's fine."** So: everything in the best quality, ON THE LAPTOP, nothing uploaded; everything of the film together under 30 GB (plates 18, their folder 6, the encoded film 1; the rest is ours to clear: `python tools/clear.py <folder> ...`, with `go` it does it). Encode the best set (about 900 MB). Ask again only when it is ready to be published, with both ways working. What was found out for that day: their Cloudflare account is connected to this app and has the zone nerodyn.com (active, free plan); static files there cost nothing and have no traffic limit, 25 MB a file, 20,000 files, headers from a `_headers` file, NO byte ranges (the plain video must be fetched whole and handed to the page as a blob); uploading needs one sign-in of the owner's in the browser. Without it: the site's own repository, without the third size.

## The last steps, in order (nothing may be forgotten)
1. **Every picture home**: `rollout.py state` says 0 left (after `stop F02` and `send` for the missing ones); `final/verified.json` looked through; `tools/pops.py` over `final/look` stretch by stretch as they become whole; every scene watched in motion at sixty a second in final quality; the gaps named above looked at.
2. `python tools/meta.py` once more (camera, spots, counts), so that `film.meta.json` belongs to the film as drawn.
3. **Encode on the free machines** (the player helper's `encode.py --make`, one stretch a job; I read the workflow first), bring home, `--join`. No file over 25 MB. Look at 43.8, 88.6, 99.2, the night's slopes and the evening sky, compressed against their sources.
4. **Where the files live** (ask when it is ready): on the owner's Cloudflare account if they say yes (they sign in once; `_headers`: any origin may read, versioned names kept for a year, `film.json` for a minute), else `public/story/` in the repository (then take the three lines out of `.gitignore`).
5. **Sound**: merge `story/sound` into `story/film` with its "To wire up" list; the MP3 to the owner before publishing (nobody has listened to it yet).
6. **Tests**: `film-units`, `film-player`, `film-sound`, `story`, `story-words`, `story-jolts`, flashes, never black, phones, reduced motion, no WebCodecs, no WebGL, Firefox, a last round on Safari and the iPhone, axe at 1440 and 390, `twcheck`, overflow, the home page's stills against master (nothing there may change). How long from the click to the film moving; how smooth a scroll is, on a quiet laptop.
7. **Tidy the branch**: `tools/film/workshop/` out (it stays in the branch's history), CLAUDE.md's {{DATE}} and {{VERDICT}}, the figures in docs/STORY.md and docs/STORY-SOUND.md, `app/sitemap.ts` date of the story, a `VideoObject` for search engines if the plain video has an address that stays. `npm run build` (copy-guard). A review of the code by fresh eyes.
8. **Ask the owner** whether to publish. `git fetch`; if `origin/master` has moved, ask before merging. Merge into master, build, push, watch the deploy, open the live page.
9. **Clear up what is mine and temporary**: branches `test/safari`, `test/metal`, the private draft release `story-test`; keep `farm/film` (the film's source), `story/film`, `story/sound`; `save/*` when nothing needs them.
10. **Tell the owner**: the folder with every picture (`C:\Nerodyn\Story film pictures`); what a full viewing fetches; that a black-frame fix for the OLD live version was never published (`origin/claude/intelligent-archimedes-x09sg0`, no longer needed). Extras if there is time: a 30 to 45 second trailer and the whole film as one file.

## How it stood the night before (30 Dec, 00:35)
- **F01 is whole and passed**: all 34 resting pictures (looked at together, nothing to change) and three stretches of 40 at sixty a second (17.0, 106.4 and 131.5 s): none shimmers (`notes/shimmer.py`). **F02 (52479295916, 9,447 pictures, 237 jobs of 40) has been drawing since 23:43** on ten machines, first every twelfth picture of the whole film (801), then the stretches of `final/order.txt`: about 4.5 to 6 days in all. SEND NO OTHER RUN on `farm/final` while one waits there.
- When the 801 are home: look at `final/look` over the whole film and at `final/verified.json`'s high numbers before much more is drawn.
- The laptop's and the free machines' pictures are the same (picture 0: 0.055 of 255 apart). The way in begins exactly where the start screen stands with its lamp straight (0.003 apart).
- The start screen: 65 moves done (`final/moves/door`), pictures nearly done (`final/door`). The way in: 240 pictures, just begun (`final/home/way`, then `final/plates`).
- The moves of the film: 984 of 9,840 home and right (`final/moves`), the rest comes with v1 (40 jobs, four machines at once, whole about 06:30 on the 30th).
- **DECIDED: by itself the film runs at exactly the speed it was drawn for** (one film second a second, one drawn picture per refresh at 60 Hz), the turn too; getting going and coming to rest 0.6 s; a small table of a pace for each leg. With its holds 4.95 minutes: still "a five-minute film".
- **PROPOSED, NEEDS THE OWNER'S YES WHEN IT IS PUBLISHED: the film's files in a second repository of the owner's with a GitHub Pages of its own**, so that the site stays light. The player takes `NEXT_PUBLIC_FILM_BASE` (default `/story/`); both ways must work. With it: about 900 MB in all, one whole viewing at most about 90 MB (1080) or 160 MB (1440), files of at most 25 MB. Without it: `public/story` about 600 MB.
- Firefox (162, Windows): right, no errors. Safari and iPhone: being tested on free Macs (branch `test/safari`, a private draft release `story-test` holds the page; delete both at the end). GitHub was short of Macs at midnight; a run that is not taken within 15 minutes fails: push again.
- The phone's button reads "Get a quote" (the owner's wish, 29 Dec). The owner's pictures are in `C:\Nerodyn\Story film pictures` (say so at the end).
- At most about ten machines for the film at a time; `MOST=4 python tools/farm.py send ...` limits any other job.
- STILL TO DO on a quiet machine: how long it takes from the click on Start to the film moving; scroll smoothness (the numbers of the 29th say nothing, the laptop was full of Blender).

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

## 1 JANUARY, 18:20: THE REVIEWERS' TWELVE FINDINGS MENDED, THE START SCREEN ANEW (story/film 8622a60)

- All twelve findings of the two reviews are mended and proved gone in a real browser. The list is in docs/STORY.md where it
  changes what the page does: an address may name a place (#contact, #transcript, #st-...), Back after a link within the page,
  low windows (words left, bar right), a line that goes away (`SPARSE`, `PARCHED`, "Waiting for your connection"), no gliding by
  itself with reduced motion, the wheel over a long message, dissolves from black after the window grew, the green flash on very
  large canvases, a rest staying soft, the lamp's true light on a 30 Hz screen.
- **The start screen shows all of its picture**: in windows wider than it the picture stands at the right at its full height, its
  dark left edge comes out of the black (`uEdge`, `frameUp`); on a phone it stands above the words (`--box`, `--said` in
  story.css), and goes straight to the height the film begins with (`reel.tall`). The still before it is cut by CSS with the same
  sum: it was 0.66 per cent too large (numbers of an older `QUIET.give`), now to half a pixel; film-units.mjs holds both together.
- The deploy has time limits (build 40 minutes, deploy 20), each download of a pack five minutes, four tries.
- Run on that build: film-units, film-clock, film-faults (37 with the browser), story.mjs 1-6 (108), film-player all parts
  (`lean` only makes sense at the full window, W=1920: at 1536 two of its checks fail for the window's sake), Firefox, axe at 1440
  and 390: all pass.
- Left for the last round: Mac and iPhone once more.

## 1 JANUARY, 18:50: WHAT A PHONE SEES, THE WORDS ON THE FINAL PICTURES

* **The phone's view** (a phone held upright sees 42 to 50 % of the picture's width): looked at over the whole film (`phoneview.py` in the scratchpad: final pictures, else ck1, else p3) and re-aimed in seven places: "Still loading" (21.8 s), the badge (34), the board's time (37 to 40.5), the whole SPREADSHEET sign (46 to 48), the owner with the answer (117.5 to 118.6), the paid invoice (128 to 130), the deck while the year goes by (135.5 to 139). It is in `tools/meta.py` (`FOCUS` and its lists, farm/film 2a43ca1) and `WHOLE` in script.ts (two entries more, story/film 8f62cfc). `film.meta.json` is the new one. WHOEVER MOVES THE CAMERA OR A SIGN looks at the whole film once more as a phone sees it. Still to do with the final pictures: the year (135 to 140) and 118.3.
* **All seven counted:** since Sam's own fall was taken out of `Ends.when`, the export counted six instead of seven after the job; `SM.DROP` is added in meta.py.
* **The page's words on the final pictures** (1536 x 730, `story-words.mjs`, port 3152 = look2): P 0.4 to 2.7, 5.3 to 7.9, 13.3 to 14.5, 18.5 to 20.7, 21.5 to 24.1, 25.7 to 27.1 measured, nothing hard to read. Three small changes came of it: the first card comes at P 1.72 (a lamp passes behind it before), the bar's brand and title keep a soft paper-white edge by day (a phone's dark edge passes behind them at P 19.0), "You finish at six" has a little more light behind it (ground 0.36). story/film 0b38d45.
* **Labels under the pointer** at nine places with final pictures: right words, right things.
* **The 32 moments for the 4K stills:** `film/stills.txt` (farm/film be96a72); to be sent when the film's pictures leave machines free: `<scratchpad>/send_stills.sh` (`MOST=20 farm.py send S1 32 "plan=film/stills.txt w=1920 ss=2 spp=48 plates=1 z=1 full=1 pack=1"`, then S2 with `door=32:33`).
* The smudge behind the logo at 157.9 s was a stand-in picture (a neighbour's); to be looked at once more with cells 99, 101, 103.

## 1 JANUARY, 20:00: WHAT THE FRESH PAIR OF EYES FOUND, AND WHAT WAS DONE ABOUT EACH

A reviewer who had never seen the film looked at every finished second. Twelve findings; each was looked at in full size.

| what | true? | what was done |
|---|---|---|
| The disc and the table top vanish in the sunset floor (152.5 to 157.5 s) | yes | `mats.isle`, `ev.oak`: value "dry" (0.975 from 150.2 to 152.2 s): bare oak, no shine. Brown again. |
| The reply bubble is empty at 3:12 am (113.7 to 117 s) | yes, its answer stood above the picture | `camera.py`: new keys 113.5, 114.75, 115.98 (pins keep the film outside 113.27 to 117.42 to the last digit); `say-night.png` is two lines, low in the bubble; three thinking lights before it (113.92 to 114.9); the glow 1.35 (`say.night`) so that her card is the brightest; the tray moves 116.08 to 117.20 |
| Trousers cut off in the very last picture | lies under the page's paper by then | nothing |
| The second bubble's point ends on the tree's bough: the tree speaks | yes | `newline.bubble2`: `near` (the point 0.42 m further in) |
| The same bubble is empty at 135.2 to 136.3 s | yes | its words and stars stay until it is out of the picture (`gone` = y0 + 1.90) |
| A bare end wall (100 to 106.5, 132.2 to 142 s) | yes | `world.start_end`: tiles in their bed on it, and the two last rows on floor and long wall |
| Cream on cream at 126.5 to 131 s | a little; four grades tried, none better | nothing |
| Two suns at 151 to 152.4 s | yes | the hall's own sun goes with the lamp (150.0 to 151.5) |
| A black disc at 91.3 to 92.5 s | an old picture; mended in the code since 164b94c | check when B22 is home |
| Sam's edge is gold by night, orange by day | yes | `comp._amber` (a colourist's curve at developing time, 96 to 149 s): gold in both |
| 7:38 PM and sunshine, 6:00 PM and sunset; other tiles not printed; a shaft over the clock | a story's licence | nothing |

**Drawn again for this (order B23):** 5984 to 6397, 6794 to 7094, 7832 to 8573, 8998 to 9504. Everything else stays. At the borders old and new are 0.1 to 0.5 of 255 apart (measured, `same2.sh`).

**The queue was put in another order:** B22 (run 53100401819) draws the storm first and everything still missing but the year (8162 to 8519), which waits for the mended hall in B23. B21 was taken back after seven minutes.

**Proof that old and new code give the same pictures** where nothing was changed: twelve moments drawn small by both, light apart 0.01 to 0.18 of 255 (`same.sh`, `samecmp.py`).

**The page:** the last shot's sky is clean (the veil's edges are open there: `--st-wide`), story/film fd8ecee. E07 complete; `player/look2` has 57 real cells with both halves and the ending.

**The new night shot on the page (done, 20:08, story/film d5a7a5d, farm/film 0cb7297):** the rest 6973 is now 6955 (P 21.12, t 115.917), `WHOLE` shows two thirds of the picture's width on a phone from 114.7 to 116.1 s, `FOCUS` has the list NIGHT, `film.meta.json` made again. Moves for it: run v6 (53104441026). Still to do: the card at the lower left over the final frame.

## 1 JANUARY, 20:15: K1 WAS WRONG, K2 INSTEAD

**`frames=` in shot.py counts THIRTY a second** (only `tool=moves` counts sixty). K1 was ordered with `frames=5916:5976` and so drew the film's last moment sixty times; blended into 98.6 to 99.6 s it put the sunset into the white hall. Found by `blinks.py 5890 5983`, put back at once (the wrong sixty: `final/old/k1_wrong`, can go). **K2** (run 53105055946, 5 jobs) draws the right ones: `plan=film/k2.txt try=tree.on:99.7` (a plan has the time beside each name: always use one for final pictures). When home: `farm.py get K2`, then move `final/old/fadein/059*.jxl` aside (else fadein.py says "was done before"), then `python tools/fadein.py C:/Nerodyn/story-film/farm/K2 5916 5975`, then `blinks.py 5890 5983`. fadein.py now refuses pictures that are not alike.

**The lamp's surfaces (G2)** fit the final pictures (looked at side by side where `restfit.py` said "apart": only repeating things, tiles in a stack, lattice posts, shadows). They are in `surfaces/rests` as `.g.jxl` (76 MB, packed 0.3 to 0.7 of 255 apart); the old ones in `surfaces/rests_1230` (can go).

## 1 JANUARY, 21:05: CLEANER PACKING, STILLS EVERYWHERE, HOME PICTURES

- **Seen on the page at the owner's window (P 7.49): ragged rims and brush strokes on the tiles.** Plate and still are clean;
  it was the packed film. Two things changed in `wt/story` and `wt/enc`:
  1. `tools/film/encode.py`: what an encoder leaves along an edge is now cleaned up (HEVC: SAO with `limit-sao`, deblock -1,
     psy-rd 0.7, psy-rdoq 0.3, ipratio 1.3, every eighth picture 3.2 steps finer and not 5.5; AV1: `enable-cdef=1`;
     H.264: deblock 0, psy-rd 0.4) and everything is two steps finer: `SETTLED = h264 26, hevc 25.5, av1 39.5, h264-720 25,
     hevc-720 25, av1-720 38.5, hevc-1440 27.5`. Measured on cells 29 and 68 (`scratchpad/crf_try.py`, `crf_any.py`, `beatm.py`,
     `crf_see.py`): error beside edges 5.2 -> 4.4, elsewhere 1.70 -> 1.50, no more beat at the key pictures; about a quarter
     heavier. ALL SHELVES E01 to E07 ARE OLD NOW (the names of the files change with the settings): the whole film is packed
     anew in one go anyway.
  2. `player.ts`, `sharp.ts`: the sharp stills come wherever the picture is drawn more than 1,200 pixels wide (was 2,000, and
     never on phones), unpacked in the film's own size up to 2,200 and always on phones, in full size beyond.
- **Pictures finished at home** (the blended 5916 to 5975) are in no run on GitHub: `python tools/film/farm.py home story-test
  fade.zip 5916 5975` (wt/enc) puts them on the private draft release `story-test` and notes them in `final/home.json`; the plan
  then names them with "asset". AFTER K2 IS BLENDED IN: run it again, the zip there holds the unblended ones.
- **Joining needs the start screen first**: `encode.py --make door ...` in the same work folder, then `--join` (the trial
  `player/look3` was made like that: start screen, stills, lamp, served at 3153).

## 1 JANUARY, 21:35: TWO SIZES OF STILL, A PHONE'S NIGHT VIEW WITHOUT A JERK

- **Each sharp still now comes in two sizes** (encode.py `smaller()`, `how("own")`, `--own-crf 12`; the large one `--rest-crf 15`): 2880 x 1620 for
  canvases wider than 2,200 px, and the film's own 1920 x 1080 for laptops and phones. Before, the browser made the large one smaller itself, on the
  page's main thread (53 ms of it, seen in a trace). film.json `rest.items` = [picture, file, bytes, drift, small file, its bytes]; release.py packs both;
  sharp.ts takes the small one where that is enough and falls back to the large. Pushed on story/film as 7fc07af, brought over to wt/enc.
- **The phone's view of the night** (`WHOLE` in script.ts, `width()` in reel.ts): between the reply (to 113.5 s) and the night's answer (from 114.85 s)
  there is no time to come back to the usual crop, so it goes straight from one width to the next. film-units checks for jerks now as well.
- **The pause of 0.1 to 0.2 s at the first card** is only there when the page is opened with `?at=` (the dress rehearsal behind the start screen is
  skipped then). Not a fault of the real way in: `mended/doorpipes.mjs` finds no gap over 40 ms.
- **The storm's heart is home** (5234 to 5557, 87.2 to 92.6 s): looked at in order and close up, flash.py 2.5 a second at most at 2.6 times the pace
  (limit 3), pops.py only tiles passing close.
- **X2** = one packing job (cell 64) on a free machine: proves the way for pictures that exist only at home (release asset `fade.zip`) with the new
  settings. Run 53113123622.
- **Fast scenes are packed finer** (encode.py `FLOOR` 0.94 instead of 0.89, `FINER` steps measured anew on the storm; the print asks for less where the
  whole picture gets finer). Cell 58, the wildest of the storm: HEVC 3.84 -> 5.11 MB, left 0.918 -> 0.950, print 0.924 -> 0.945; H.264 6.20 MB, 0.949.
  Over the 57 cells packed with the old settings the new floor would have added 3%. Whole film reckoned: about 730 MB and some 50 for the storm,
  with the plain video, the stills and the site about 930 MB. TO WEIGH when it is packed (`save/last.sh weigh`): over 950, leave `hevc-1440` at 28.5 or out.
- **`C:/Nerodyn/story-film/save/last.sh <step>`** has the last steps in one place: need, plan, send, get, tapeplan, tapeget, door, join, weigh, serve, pack.

## 1 JANUARY, 22:30: THE START SCREEN SHOWS SOONER AND HOLDS NOTHING UP; THE WAY FOR HOME-MADE PICTURES PROVED

- Three things found with a trace of all of the browser's processes (`mended/loadtrace.mjs`, `mended/lampab.mjs` = old and new in turns in a fresh
  browser each time), all mended on story/film:
  1. `picture.ts` `learn`: pixels were read back from the first of the lamp's pictures just when the card had most to do (half a second of waiting). The
     start screen's stream is coded like the film's, and comes the same way: what the film's first picture has told holds for it too (`ways`, by codec,
     size and format).
  2. `run.ts` `shown`: the page is on the screen once before the card is woken for the film (at most 0.4 s). In a freshly opened browser the longest
     block fell from 0.6 to 0.3 s; the lamp answers as soon as before.
  3. `story.css` `.st-ghost`: the copy of the large last words that is rehearsed behind the start screen was counted as the page's largest thing (LCP 1.5
     to 3.7 s instead of 0.3 to 0.9). It is painted at opacity 0 now and lifted to 0.004 by an animation, which the browser doesn't count.
  Together, cold: blocking 1.07 -> 0.39 s, the title counted at 0.9 s. Lighthouse desktop before: 72 points.
- **film-faults has to be run on a film with the plain video** (3150, the preview), or seven of its parts fail for want of it. film-clock needs no browser.
- **X2 is home and right**: cell 64 came out of `fade.zip` on the private release, all six streams and both stills; drawn and packed looked at side by side.
- v6 (moves of the night shot, 6790 to 7099) is home and laid over the old ones (v5's other stretches are still being reckoned; v6 need not be laid over
  again, v5 holds none of its pictures).


## 1 JANUARY, 22:45: FLASHING READ OFF THE PICTURES THEMSELVES

- `tools/flashpix.py <from s> <to s> [all=1]` (wt/farm): every finished picture, each field of a third by a third, counted the way EA's IRIS does (its
  source is open: the mean light of the picture, a tenth up and a tenth down again), only stricter: per field, and no little turn back resets it. Limit:
  not more than 3 a second. By itself the film plays ONE second of film in a second (flash.py had 0.57, an older pace: corrected), and a reader
  can have it at 2.6 at most (1.5 in the storm's heart).
- All that is home passes: 0 to 86.9 s at most 3.0 (1.1 to 1.9 s, the lamps coming on), the storm 86.5 to 92.8 s at most 2.0 by itself and 3.0 at the
  ceiling, 92.9 to 160 s at most 2.5. AGAIN over the whole film when the last picture is home.
- `all=1` shows two stricter counts (things that fly past flicker in them: about 11 a second in the storm). No standard asks for them. Slow motion
  there was thought about and left: at 1.0 every picture drawn is shown once, slower the in-betweens would carry the storm.

## 1 JANUARY, 22:55: PACKING IN TWO GOES

- **E08** is under way: the 34 pieces (cells 0, 1, 4-9, 11, 24-26, 29-32, 47-51, 70-72, 77-83, 93-95) whose pictures AND moves are final now. Why early: the
  real quality can be seen on the page tonight, and the film's weight is known instead of guessed. It costs the drawing about ten minutes.
- `last.sh early` brings it home, `last.sh missing` says which of the 104 pieces are still to be packed (it holds every piece against the pictures as they
  are then), `last.sh plan <those>` makes E09 of them. The old trial packings (E01 to E07, X2) are deleted: the plain video's job takes all that lies in
  player/shelves, so only E08 and E09 may be there.
- The owner's copies that were developed before the last colour mends have been developed once more (2440-2460, 2490-2930, 3666-3808, 4164-4604, 5300-5330,
  5618-5630, 5780-5935, 6398-6794, 7095-7832, 8574-9008, 9505-9584): `<scratchpad>/redev.py`, looked up with `stale.py`. So that step of the end is done.
- `tools/film/release.py` tried with the trial film (packed, unpacked into a copy of the site, a damaged file found): works with stills in two sizes.
  `last.sh weigh` no longer counts the preview film that lies in this computer's `public/story/film` (384 MB).
- GitHub takes 12 s to hand over today's site (88 MB): ten times that stays far under its ten minutes.

## 2 JANUARY, 01:00: K2 AND V5 HOME, E08 PACKED, A PROPER OPENING FOR THE EVENING TABLE

- **K2** blended into 5916 to 5975 (nothing jumps there any more but the phone's page opening at 99.6), on the release again (`farm.py home`). **v5** home and laid over: 9,840 moves, all final.
- **E08** (34 cells, packing settings as they stay): all home, 1.26 / 1.46 / 0.97 / 1.65 / 0.84 / 0.58 MB a cell (hevc, h264, av1, hevc-1440, h264-720, av1-720): about 740 MB for 104 such cells, the storm comes on top. Trial film `player/look4` (34 final cells, the others from look3), served at 3156: looked at on the page at 1536 x 730, crisp.
- **The evening table came up through solid floor** (96.2 s: the wood was there from one picture to the next). Now the floor opens like a shutter, porcelain well under it, and draws in round the foot: `evening.py` `open_floor`, `cut_floor` (the tiles' and their bed's finish is transparent inside the circle, only from 94.9 to 97.4 s; called from `look.py` after `M.shed`). 5694 to 5843 are drawn again: **B24** (run 53134677691, 11 jobs). The moves were left: in the opening they say "floor", and nobody can see that.
- Cells 62 and 63 are therefore among those still to be packed (they were not in E08 anyway).

## 2 JANUARY, 03:40: THE FETCHING HUNG, SAFARI SHOWS THE SHARP STILLS, A REHEARSAL OF PUBLISHING

- `rollout.py step` stood still from 01:30 to 03:20 (waiting on a pipe nobody closed; nothing lost, the results lie on GitHub). Now all it starts has a
  time limit and writes into files, and it prints a line every three minutes ("nothing else is ready"): a log that is silent for ten minutes means it is stuck.
- **Safari, round 7** (run 53134936180, `safari/run7`): the newest page with look4. Mac: no errors, 2.0 to 2.6 s to the start screen (the first time 7.8),
  hevc and h264-720, the lamp lit, **the sharp stills come over the picture** (on a canvas wide enough). iPhone: all places and the rests, **stills there too**
  (6 to 9 MB of memory). The iPhone's way in by the button, and leaving and coming back, had no time: run 53151369534 (two jobs of their own, `go` and `away`).
  The free Mac decodes hevc at only 115 pictures a second: in a scroll at the ceiling half its frames are a picture or more behind. That is that machine, the
  page's own rule (a card that is behind for 8 s in all gets the lighter film) stays.
- `<scratchpad>/chk.py <from> <to> [name]` runs all checks of a stretch side by side (about half a minute for 200 pictures).
- Checked and right: **4826 to 5168** (letting go of the wheel: one of the best moments), **9130 to 9319** (the door, the light on the floor).
- **Rehearsal of publishing**: `player/full` is a stand-in of the final film's weight (818 MB, noise where pieces are missing), packed with release.py, on a
  private draft release `film-rehearsal01`, branch `test/deploy` (worktree `C:/Nerodyn/wt/deploytest`, local branch `test-deploy`). It builds, fetches, checks
  and makes the site's package, without the last step. All of it to be deleted afterwards (release, branch, worktree, player/full, player/fullpacks).

## 2 JANUARY, 12:20: AFTER THE NIGHT (the laptop slept 03:40 to 12:06, the machines went on)

- **The rehearsal of publishing PASSED** (run 53152938770, a stand-in of 818 MB, 1,340 files): the whole job 2 min 21 s; fetching and checking the film 33 s;
  the site's package (905 MB) 25 s. All of it is deleted again (release, branch, worktree, stand-in). What differs on the day: a published pre-release instead
  of a draft, and the last step, deploy-pages.
- **iPhone, round 8** (run 53151369534, `safari/run8`): in by the start screen and scrolled; left in the middle of the film and come back; no errors, the film
  stands where it was. A single pause of 11 s in both logs is the probe's own (readPixels on a software card, once in 25 frames), not the page's: the film
  went on at its real pace. So nothing is left to ask of Safari until the final film.
- **A plain video to watch**: `C:/Nerodyn/story-film/watch` (copy in `tools/watch`): `watch.py <from> <to> <out.mp4>` lays the page's own words (words.mjs,
  ends.mjs: taken from the page as pictures) on the finished pictures, at the pace at which the film plays by itself (sound.json), with the sound
  (film-sound.mjs --how played, recorded afresh today on the page's clock: 55 of 55 checks). 16 pictures a second here: the whole film (320 s) is ten minutes.
  For: a clip to the owner's phone when the film is shown. `watch.py stills <out.jpg> <s> ...` for single moments.
- `<scratchpad>/dev.py a:b` develops what is home before the fetching is through (three at a time, two pictures a second).
- B22 139 of 215 jobs done, B23 61 of 141, B24 all (12:06). At 20 machines the last picture is home at about half past eleven tonight.
- Looked at and right: 2900 to 3060 (the second press: stamp, sheet, words at least 5.5 to 1).
- **TO DO WHEN ALL PICTURES ARE HOME: `python tools/cardlight.py 6`** holds every card's words against the finished pictures and says how strong the page's own
  ground has to be (rule: title 5 to 1, small line 6 to 1). So far: admin main 0.34, admin third 0.43 (3.2 to 1 now: "invoice." crosses a bright steel arm),
  admin beat 0.35, followup main 0.31, you beat 0.46. Then into `components/story/timeline.ts` (wt/story AND wt/enc: last.sh compares the two), build, look.
- **12:38. THE LINE'S NINE TILES LOST THEIR TREMBLING IN ONE PICTURE** as they let go (3 to 7 px of 2880, straight from the top of a hop; found by `blinks.py`
  at 5241 and 5248): `storm.py` `way()` lets it die away in the air now (the nine with |x| < 4.9; the heap's may end as they did). Pictures 5231 to 5278 drawn
  anew (**B25**, run 53217143437), their moves as **v7** (`python tools/farm.py get v7`, then `moveshome.py farm/v7 over`). Proved with the scene's own numbers
  (`hops.py`, `hopsame.py` in the scratchpad): no other tile and no other picture changes.

13:00 (2 January)
- CHECKED, PASS: 6948-7100 (the end of the 3:12 am moment, the hand on Aroha's card), 9318-9510 (the walk out into the evening), 7820-7864 (seam 7831|7832), 5690-5850 (the evening table through its round opening: B24, at full size perfect; seams 5693|5694 and 5843|5844).
- E09 (run 53217885885) packs the 39 pieces that are final now: 2-3, 10, 12, 33-36, 39-46, 52-56, 59-64, 73-76, 96-103, on 7 machines. The rest is E10 (`last.sh plan E10 <pieces> [machines]`, `send`, `get E10`): `last.sh missing` names them. `last.sh join` takes E08, E09, E10, T10.
- The watching copy: colours exact now (bt709, accurate rounding: 0.15 of 255 away from the pictures in the folder), the last screen mended, all special moments looked at: PASS. Whole film: `python watch.py 0 999 film.mp4 fps=30 h=1080 crf=19 threads=4` (about ten minutes; the words again with `words.mjs 3156` after the grounds in timeline.ts change).


13:45 (2 January): THE FRESH-EYED REVIEWER'S FINDINGS, AND WHAT WAS DONE ABOUT EACH
- The reviewer looked through 49.0-54.9, 57.6-69.3, 69.3-87.1, 88.0-98.0, 113.0-119.5, 142.9-159.9 s: "nothing is glaring, nothing breaks or pops".
- **The stamp's back** (seen as it swings over, four times): eight glossy brown squares, a bar of chocolate. Now a braced casting, flatted black, its ribs'
  edges bare iron, a gold line in each field (`presses.py`: `braces2`, `panel2`, `rocker_f`, `FLATTED`; `film/data/presses.npz` belongs to it). At rest nothing
  but five pin-head bumps behind the brass changes.
- **3:12 am**: the tiles in front of the bubble went black with their black print. Now the answer's own light falls on them (`newline.py` `nightlit`,
  `night.jobs` 0.24): Sam's name can be read, Aroha's warm card stays the brightest. Her "3:12am" is as dark as her question (`prints_new.py`, hour=245).
- **Her answer** is written from its first word to its last ("✓ Answered 8:05am"; it ran the other way).
- Drawn anew for these: 2790-2845, 3000-3056, 3210-3253, 3301-3359, 6816-7097 = **B26**, run 53224430056 (498 pictures, 36 jobs). No new moves are needed.
- **LESSON**: a part of the scene that cannot be built was only reported ("not ready") and the picture drawn WITHOUT it. `shot.py` stops now wherever a final
  picture is drawn (`full` given; FILM_STRICT=1 for stamps).
- Left as they are: "Nikau" beside Sam in the heap and again on the belt (4122-4140); the invoice plate carries its red PAID before it prints it; the table's
  foot in the low sun; the spot goes out a second before the sun comes.
- **The page** (story/film 49069f9): "The deck is built, and Sam has paid." goes at 56.9 s instead of 57.7 (the last press's white dial came by behind its end:
  2.2 to 1); stronger grounds for admin main 0.34, third 0.43, beat 0.35, followup main 0.31, you beat 0.46; the scroll's ceiling a little lower from P 10 to
  10.8 (3.5 flashes in a second there, now 3.0 at most). The watching copy has the new words.
- **FLASHES AT THE PAGE'S OWN CEILING**: `node tools/qa/film-ceiling.mjs C:/Nerodyn/story-film/final/ceiling.json` (wt/story), then
  `python tools/flashpix.py <from> <to> ceiling=C:/Nerodyn/story-film/final/ceiling.json` (wt/farm). All that is home: at most 3.0. AGAIN over the whole film
  when the last picture is home.
- The last picture of all is now expected at about 3 in the morning of 3 January.

14:45 (2 January): THE PAGE LOADS WITHOUT A STANDSTILL, A SLIP IN THE THANK-YOU, ROOM FOR THE SITE

- **The page (story/film fec9968, pushed):** the sound system is woken 0.35 s after the silent sound says that it can play
  (`store.ts` `openAudio`): 160 ms of standstill became 15 to 60. What the page must know of the card's colours it now has
  fetched beside itself (`picture.ts` `unsure`, `decode.ts` `Intake.take`): 139 ms gone. Worst standstill behind the start
  screen 186 -> 65 ms; phone Lighthouse 75 -> 80 to 84. Tests after it: film-player 96 PASS (its `quiet` check measured the
  lean as light and failed by chance: it measures points now), film-faults 94 PASS and `away` alone PASS (it fails while
  this machine is busy with something else: run the browser checks ALONE), Firefox 4 PASS (run it on 3150 with `h264`; look4
  on 3156 has no plain video, so codec=hevc can't play in Firefox there), film-sound 21 PASS, units 73 PASS.
- **The thank-you (131.6 s):** while "Thanks, Sam." was written the tops of the next line's letters showed already: the cut
  between the two lines lay inside them (`newline.py` say-review `lines=(1.26, 0.786)`, was 0.66). All other bubbles' cuts
  measured against their prints: right. 7906 to 7947 set aside and ordered as **B27 = run 53228954637** (3 jobs).
- **Room for the site:** E09's 31 pieces weigh more than E08's (the storm, the dark scenes): all versions together about
  830 MB, with the plain video, stills and the site about **975 MB**. So `release.py fetch` now leaves out the version missed
  least (`SPARE`: h264 in 1080, then hevc-1440, then av1-720) as soon as site and film come over 980 MB, with a warning, instead of
  failing the site's deploy. Tried (`release-try.py C:/Nerodyn/story-film/player/p3/site/story`): all well. release.py copied to wt/enc.
  If it weighs over 950 when packed: nothing to do any more, only say so in docs/STORY.md.
- Cleared: what in final/old has its new picture at home, checks/* (but the two folders of old films), farm/G2, K2, v5.
- Looked at and good: 1794-1877, 7884-7905, the reply 108.8-110.2, the evening's reply 153.2-155.2, the booking sheet 120.8-122.2.

15:10 (2 January): EVERY STOP LOOKED AT IN FULL SIZE; TWO MOVED; NO DUST HANGS BEFORE THE LENS
- All stops that are home were judged at 1600 to 2880 points (25 of 35). Still to be judged when home: 1117, 1307, 1518, 2844, 3252,
  6030, 6217, 6955, 8087, 8490.
- **The stop at the wheel is now 74.15 s (P 14.03, picture 4449; was 73.5, P 13.9):** both hands on the wheel, the arms wide; before, one hand
  hung in the air between two grips. Its card goes at 14.12 (the wall clock comes into that corner after that). Lamp's map drawn
  (`surfaces/rests/04449.g.jxl`; 04410 is gone). `film/rests.txt`, `nightrests.txt`, `first.txt`, `stills.txt` go with it.
- **The stop from above is now P 17.237 (picture 5590, 93.167 s; was 5580):** there every name on the rising line stands whole; at 5580
  the next tile was caught half out of the floor. By day there is no lamp: no map.
- Cells 49 and 61 (packed already) lack only these two stills: `last.sh missing` lists them, the packing makes only the stills.
- **Dust at a stop (`tools/spots.py <picture>`):** what the stamps shake loose stays in the film; of the ONE picture a stop stands on it
  is taken out with pixels of the pictures beside it (film/data/spots/<picture>.npz; develop.read16 puts them in, so the packing
  machines do it too: they take farm/film's HEAD). Done: 3375 (44 grains), 3060. **When B26 is home: `python tools/spots.py 2844
  least=1.5` and `3252 least=1.5`**, commit, before their cells (32, 36) are packed.
  The lamp's maps of those four have no dust either (`try=press.dust:0`).
- film-units against look4 now says FAIL for one still (the moved stop): right, until the last film is put together.
- After the last change of a card the watching copy's times have to be taken again (`watch/words.mjs`, `times.mjs`): "you main" changed.

15:35 (2 January): THE STORM'S MENDED MOMENT IS HOME, THE STARS ARE HEARD, TWO HIDDEN TRAPS SHUT
- **5231 to 5278 (B25) and their moves (v7) are home and right:** no blink at 5241 and 5248 any more, seams clean. The lift-off (87.3 to 88.3 s)
  looked at in order: three tiles of the line float up, then the drifts surge. 1920 to 1975 good too (Sam's ride up and over the edge).
- **The packer called a piece finished although its stop's sharp still was missing** (a stop moved after it was packed): `encode.py` `owed()` now
  counts it as not finished; `last.sh missing` names it, `last.sh make <piece>` makes only the still, at home. Done for 49 and 61.
- **The five stars** (132.60 to 134.12 s): with the moved stops a long note of the strings hid the second and third when the film plays by itself.
  Now china rings over each, climbing (A6 D7 F#7 A7 D8): `music.ts` `ringing(notes, over)`. The whole sound suite passes (pace, stops, fast, back,
  jumps, played).
- **The watching copy** has its sound, its clock, its words and its times again (`watch/sound.wav`, `sound.json`, `words/`, `times.json`): of 2 January, 15:20.
  They hold as long as STOPS, CARDS and the music stay as they are.
- **Apple round 9** (run 53234898028, sent 15:19, jobs mac, phone, go) with the TRIAL film look4 and the newest page: for `unsure()`, how the page
  learns the browser's colours without standing still. Results into `safari/run9`. The LAST round needs: new site.zip with the final film
  (`<scratchpad>/mkzip2.py <site folder>`), the line `away` in safari.yml again (commented out now), then a push.
- **`last.sh door` has been run** (the start screen's own film, final). Trial film look5 = the 73 finished pieces + look4's for the rest:
  `<scratchpad>/lookshelf5.py`, `join5.sh` (player/look5). look3 may go, then look4.
- Last picture expected about 3 am on 3 January (queue at 15:30: about 150 drawing jobs on 20 machines).

16:20 (2 January): THE OWNER WROTE: "no rush at all. Take your time and make perfection ... when do you estimate the whole thing to be fully ready?"
- Told: all pictures about 3 am on Sunday; Sunday morning put together and the 4K stills; Sunday afternoon tests (laptop, Mac, iPhone simulator);
  SUNDAY EVENING (3 January) they watch it: a video on the phone and the real page on the laptop; live about 15 minutes after their yes, never before.
  If a scene has to be drawn again: Monday, and say so. Asked to leave the laptop plugged in, lid open, tonight if they can.
- **Apple round 9, Mac and iPhone "go": all in order.** The new way to learn the browser's colours (`unsure`) works in Safari: colours the same as in
  round 7 to the last digit, smoother (the slowest 1% of the gaps 44 ms instead of 98). One decoder failure at the very first opening on the slow
  machine, mended by the player itself at once; the player now keeps the reason (`why` in `__story.state()`, sent by probe.js) for the last round.
- **Trial film look5 on 3157, page tests:** opens, door, rests, still, scroll, jumps, first, alive, holds, quiet, letgo, touch, ends, black, lean, shimmer: all PASS.
  A visitor's first 45 seconds (`save/tools/gaps.mjs`): one frame dropped.
- **Does the packed film breathe?** (`save/tools/pulse.py <stream> <cells>`): no: at key pictures and where one piece meets the next a point changes by about
  1 of 255, as anywhere else, in all five versions.
- New pictures 1034 to 1106, 1976 to 2000, 8004 to 8017 and their seams: right.

## 2 JANUARY, 16:40: THE LOADING WHEEL RAN BACKWARDS; THE BROWSER'S OWN BARS

- **The loading wheel turned against the clock, into its own tail, in both phones** (the sign of its angle; `tex/spinner.png` has its
  tail on the anticlockwise side). Nobody had seen it: a still doesn't show which way a thing goes. Found by looking at ten moments in
  order. Mended in `film/phone.py` (line 230) and `film/newline.py` (line 1900, less four ticks), so that the stop 1117 and the
  pictures before 5958 keep the wheel they have. Trials looked at: 2, 3, 4, 6 o'clock with the tail behind.
  - Slow phone: seen from 912 to 1277. B22 was stopped (run 53100401819), 912 to 1277 set aside (`rollout.py again 912 1278`),
    **B28 = run 53242679847** draws 912:1650 and 2402:2430.
  - New phone: seen from 5958 to 5975. **W1 = run 53242698845** draws those 18 once (`film/w1.txt`). They are blended pictures
    (fadein.py), but the tree does nothing to that place (0.03 of 255): `tools/wheelin.py <dir of W1>` lays only the wheel's box in,
    keeps the old ones in `final/old/wheel`. AFTER IT: `gallery.py film`, `blinks.py 5950 5980`, then `fade.zip` and `home.json`
    again (wt/enc: `python tools/film/farm.py home story-test fade.zip 5916 5975`) BEFORE cell 65 is packed.
  - To pack again because of it: cells 12 to 16 and 65.
- Everything else that turns or runs was gone over (sums and pictures): helm, gears, shafts, pulleys, rollers, drums, presses, clock
  hands, flaps, thinking lights, the belt's leather (17 points a twentieth of a second with the tiles; the machine 70). All right.
  Only the drive's last small bevel turns slower than its shaft: at most 150 points, black on black. It stays.
- **The phone's own bars** (round 9 on an iPhone: by day the strips behind the browser's status bar and toolbar stay black round a white
  page). `components/story/bars.ts` sets `theme-color` by the states on <html> (night, day, evening, paper). Whether Safari 26
  listens to that at all, or to the page's ground, or to a fixed element, is what **run 53241668683** (jobs "tint") finds out.
- The bar's small title: looked at on the page at four window sizes and eight places; readable everywhere. Settled.

## 2 JANUARY, 18:30: WHAT TWO REVIEWERS SAW IN MOTION, AND WHAT WAS DONE

Two fresh pairs of eyes went through the finished pictures as strips (tools/strip.py), the light half and the dark half.
Mended after them, each tried in stamps first:

- **Writing goes from the left to the right** wherever it is seen being written (newline.py `sam_mat` `hand`, `words(t)`);
  her question at 3:12 comes when the thinking stops; "Paid" when the die has lifted; the reminder's button after its bell.
- **The sun at six** goes out on both sides of the door's post at once (look.py `sun_at`, `sun.out` 150.78).
- **Sam on the lip** (62 s): stops, leans out, comes back, settles, and only then goes (sam.py `edge(t)`).
- **The three presses work in the wide shots** (4.0 to 9.7, 68.0 to 71.6, 75.6 to 79.9 s): a blow every 1.1 s, for every job
  (presses.py `BEATS`, `SPELLS`). They are heard, far off (wt/story music.ts). joints' test: 0.43 mm at worst.
- **The last tile out of the tray** ("Daniel", slot 90) falls into its clip by its own weight when the wheel is let go
  (flow.py `last_out`). The storm starts from there: one of its tiles stands 7.5 cm further (tools/stormone.py wrote that down).
- **"Still loading" is gone from the slow phone's page** once its door goes up (phone.py `OPENS` 25.9).
- **The storm goes round what stands in its eye** (film/sims/round.py, tools/stormworks.py; checks: tools/stormhits.py from the
  camera's side, tools/stormcuts.py tile against tile). `STORM: ... worked out for other heaps` in any log means that it has
  fallen back on its unsimulated way: never draw like that (FILM_STRICT stops it).
- Looked at and left: the line stands while Nina is answered; the hop of the tiles at the tray; the night's bundles.

**The iPhone's own bars** (Safari 26): tried on the simulator in every way. They ignore theme-color and the page's ground; they
take the background-COLOUR of what is fixed at the window's edge, on top, when it comes to stand there. So: strips, one pair for
each tone, masked away, shown by the page's state (wt/story app/story/story.css `.st-edge`). To be looked at in the last round.

## 2 JANUARY, 18:50: THE REDRAWS ARE ORDERED; WHAT RUNS

- The storm's elbow room: `film/data/jostle.npz` is its last pass (a copy: `out/jostle_final.npz`; the one before all this:
  `final/old/jostle_before_room.npz`). Simulation 0 tiles in anything; from the camera's side 0 (tools/stormhits.py 5250 5430);
  tile against tile 108 cuts, 38 of them deeper than 3 cm (before: 315 and 61). It changes pictures 5252 to 5426 only.
  The last passes' words: `thin=post.002,post.003,pillow.002,pillow.003,badge,badgering,mid.leg...` (posts, gone round on either
  side), `also=belt.001,pulley.002,pulley.003,counter.001`, `was=<the file of before>` (who overlapped then, may; nobody else).
  **Always run with the stamp of turns.npz in the file that goes in** (round.py passes it on; an old one makes the storm fall back).
- **B29** (run 53255491942, 93 jobs): 8076:8104 7748:7793 7562:7591 6740:6770 6800:6887 9000:9093 3708:3796 4914:5102 274:580
  4120:4290 4548:4786. **B30** (run 53256121873, 13 jobs): 5250:5430. **v8**: their in-between moments (274:580, 3707:3797,
  4120:4290, 4548:4786, 4913:5103, 5249:5431): `python tools/farm.py get v8`, `moveshome.py farm/v8 over`, `movescheck.py`.
- **Still to be ordered:** 8416:8451 and 8463:8491 (when B23 has brought them home with the old button), 1574:1662 (when B28 has:
  the slow phone without "Still loading" once its door is open; the trial is good). `again a b`, then `extra`.
- Lamp surfaces of the stops 504, 3753, 4704 are made again (surfaces/rests).


## 2 JANUARY, 19:10: THE LAST REDRAWS DO NOT WAIT FOR THE OLD ORDERS ANY MORE
- 1574-1661 ("Still loading" gone), 8416-8450 and 8463-8490 (the reminder's button) are drawn by **W2** (`film/w2.txt`, 11 jobs,
  sent like W1 with farm.py, not through rollout.py), so that nothing is left to order at the very end.
- Their OLD versions still come home with B28 (1574-1649) and B23 (8416..., 8463...). So: first wait until these are home, THEN
  `farm.py get W2` and `python tools/layin.py C:/Nerodyn/story-film/farm/W2` (old plates to final/old, new ones in, `look` taken away so that
  gallery.py develops them again). 1650-1661 are at home already in the version of Friday.
- Large-size look through the whole finished film (big4.py, 64 moments from -3.2 s to 159.6 s): nothing to mend.
- The sound played fast, backwards, leaping and with stops at all 35 rests, with the far-off press blows: all PASS, never clips.
- **The Apple round is in seven short parts now** (safari/branch: mac, places, turn, rests, go, away, ipad; all on macos-26, 35 minutes each at most, five at once):
  places = stills at 8 places (the browser's own bars by night, day, dusk and on paper); turn = Play pressed at P 16.5 and 27, a picture every 1.5 s or so (do the bars go
  along?), then `codec=tape`; mac also opens a tab BEHIND the one in front and looks at it a minute later. Packet: `python C:/Nerodyn/story-film/save/tools/mkzip3.py
  <site folder with story/film.json> [tape=<another>]`, then `gh release upload story-test C:/Nerodyn/story-film/safari/site.zip --clobber --repo artinamr/baybymaybe`, then push to
  test/safari (any push starts it). Rehearsed on 2 January at 19:15 with look5 and p3's plain video: run 53258796342.
- `C:/Nerodyn/story-film/save/tools/cells.py`: which of the 104 pieces are packed, could be packed, or wait (two seconds).
- `<scratchpad>/mended/viewer.mjs <port> <dir> <W>x<H> <seconds>`: somebody who presses Play; a picture a second; `viewsheet.py` lays them side by side.
- **The Apple rehearsal (run 53258796342, results in safari/run13): all good, 7 to 16 minutes a part.** The iPhone's own bars go with the film in the built page:
  black by night, light by day, brown in the evening, paper at the end. On the Mac a fast scroll: middle gap 17 ms, 99 in a hundred under 28 ms. The plain video plays on the iPhone
  (its pieces lent by p3 count 30 a second: so picture and words were at different places there; not a fault of the page). "A tab behind" can't be tried there
  (osascript asks for a permission): taken out again. Before the last round only the packet has to be made and uploaded, and the branch pushed.

## 2 JANUARY, 21:40: GROUNDS TO SET WHEN ALL PICTURES ARE HOME
- `cardlight.py 6`, as far as home: inbox main wants `ground` 0.62 instead of 0.56 (its small line is at 5.5 to 1 at 32.72 s, my own bar is 6). All the others hold. Not complete yet:
  website main and beat, you beat, new-website, new-followup both, and the redrawn parts of admin, followup, new-ai, new-platform, new-you. Change all at once:
  timeline.ts in wt/story AND wt/enc, twcheck, build, the watching copy's words again (watch: times.mjs, words.mjs, ends.mjs).
- The new loading wheel (W1) is laid in (final/old/wheel holds the 18 old ones); fade.zip with 5916-5975 is uploaded again with it, so cells 64 and 65 may be packed once 65 is whole.
- Checked and right: 1164-1233, 2790-2801, 6970-7097, 8186-8283, and the joints 1163, 1205, 2789, 6886, 7053, 7097, 8185, 8213.
- The Apple round's `turn` part now takes one picture before Play is pressed (probe.js `play=<ms to wait>`), so that the step from night to day is caught; committed in safari/branch (df9a93b), pushed only for the last round.

## 2 JANUARY, 22:20: A LAST OUTSIDE READING OF THE PLAYER'S CODE; TEN FINDINGS, ALL REAL, ALL MENDED (wt/story)
- Back after two links in a row in the written story loaded the page anew (Next does that for a history entry with a state that lacks its `__NA`): the mark is carried over.
  Back from the form, loaded anew, to the film's end: to the top of what is read. `/story/#contact`: the form is there before any script (story.css `html[data-st="read"] .st-door`).
- The film fails behind somebody who reads: their page doesn't change at all; "Watch the film" then loads the page anew. From the words back to the start: focus on the title.
- `awake(false)` when reading is chosen before the film is there. `--st-wide` has its 1 beside it for older browsers.
- player.ts: `COVERS` (no VideoDecoder: the picture covers the window from the start, as the still does); `openTape(true)` lays down the squeeze and the "Waiting" sign;
  `refused` (shaders that won't link, or anything else that breaks while getting ready: the plain video, not the words); `SAYS` (4 s to say what it can play).
- clock.ts `mood`, run.ts: a film made anew stands still if the reader had paused it.
- New checks in film-faults.mjs: `links`, `reader`, `card`, `paused`: all PASS on 3150. Handbook brought up to date. To do: the whole suites once more, then commit and push story/film.
  None of this is in the files wt/enc needs (timeline.ts, script.ts, reel.ts unchanged).
- 22:33: all of it tested (film-faults whole: 96 + the new parts PASS; story.mjs 108; film-units 73; film-player opens, door) and pushed: story/film **50ad116**.
- 22:35: Apple round 14 (run 53279122326) with the NEWEST page and look5: GitHub has a machine `xcode-27` (macOS 27, Safari 27, iOS 27; standard, free for public repositories) and `macos-15` still has iOS 18 (`IOS=18` in run.sh keeps only those in the list).
  Until now only iOS 26 had been tried. Eight parts: mac, places, turn, go, away, ipad on xcode-27; places, go on macos-15. Results into `safari/run14`.
- 22:45: **`C:/Nerodyn/story-film/save/publish.sh`**: the publishing, one word each (figures, stills, fill, ready, draft | only after the owner's yes: free, out, merge [dry], live, after); message in `publish.txt`. Tried dry: one commit on 0ef15a1, 138 files, exactly story/film's tree.
  Before the yes: `last.sh pack`, `publish.sh figures/stills/fill`, build, commit, push, `ready`, `draft` (private). After it: `free`, `out`, `merge`, `live`, `after`.

## 2 January, 23:16 · older iPhones' titles; a title's rows; the veils
- **iOS 18 (Apple round 14, run 53279122326, part macos-15 places):** everything right but the titles over the film: Safari 18's `text-wrap: balance` with every word its own inline-block broke them after nearly every word. Mended in `app/story/story.css` (`@supports (font: -apple-system-body) and (not (text-wrap: pretty))`: there the words are plain text and a title rises as one). Pushed 917ba24 (story/film).
- **A title's rows now end where its sentences do** (`Title` in `StoryFilm.tsx`, `.st-s`): "Sam waited. / 53 of these 100 didn't.", "This one is Sam's. / A new deck, / 20 square metres." (a gap that never breaks keeps 20 with its square metres: `content/story.ts` and wt/farm `film/cards.py`). `tools/words.py` `title()` does the same for the contrast checks. THE WATCHING COPY's words have to be made again (times.mjs, words.mjs, ends.mjs).
- **Titles tried on iOS 18.5, 26.0, 26.1:** run 53282555386 (test/safari, part `titles`, site18.zip = only h264-720, 112 MB). The matrix of the whole round lies in `safari/matrix_full.txt`; `ZIP` in the workflow says which zip a job takes.
- **`tools/qa/film-grounds.mjs <base> <WxH[@dpr][t]>,… [cards]`** (new, wt/story, not committed yet): the least veil each card needs, measured on the page at any window size (about two minutes a window; `NOT=` cells to leave out). With the final film: run it for 1536x730@1.25, 1440x900, 1920x969, 1180x820, 2560x1080, 844x390@2t and set all `ground`s in timeline.ts once (wt/story AND wt/enc), then story-words.mjs.
- **Checked and right (blinks, changes, finals, flash, words; looked at large):** 905-945, 6732-6892 (nightfall: the writing goes, the three lights come), 7554-7598, 7740-7800, 8088-8110, 8276-8325, 8992-9018; joints 6739|6740, 6769|6770, 6799|6800, 6886|6887, 7561|7562, 7590|7591, 7747|7748, 7792|7793, 8283|8284, 8999|9000.

## 2 January, 23:45 · iOS 27 seen; phones held sideways; the hint; old iPhones on trial
- **Apple round 14, iOS 27 (xcode-27):** mac (Safari 27, 0 errors; its slow virtual machine went over to the lighter film by itself), turn (bars take our tones: black by night, brown in the evening, paper at the end), away (left and come back: goes on, 0 errors, its fast scroll too) all right. `places` had no pictures: the simulator's service fell over (run.sh is more patient now: SLOW=3 on macOS 27, boots again). `go` was never given a machine (cancelled after an hour): `away` covers it.
- **The "Scroll" hint** stood on a title on the simulator (moved by a script, without a hand): now it is over for good past the first composed frame (`run.ts`; film-player `opens`, "no hand").
- **A phone held sideways** (844x390, 734x343 …): the titles lay over bright tiles: in windows up to 480 px low the titles are 8.2vh (36 px at most), begin at 18.5vh, the ground reaches further (`--reach` 54vw 84vh) and is stronger (`--strong`: by night at least 0.62 or 1.7 times the card's, by day at least 0.36); under 440 px the bar has no small film title. Measured with `film-grounds.mjs`: enough everywhere but the stand-ins.
- **film-grounds.mjs now says "needs / has"** for every card and window and ends with 1 if one has too little.
- All of that is NOT committed yet: the fresh reader (a2b8d49a656dae342) is looking over `git diff` and the two commits before it. Tests so far: opens PASS, story.mjs all PASS, breaks the same in Chrome and Firefox.
- **Old iPhones (iOS 17.5 on an XR, 16.4 on an 8 or 14): run 53286175017** (test/safari, part `old`: fetches Apple's own simulator on the free Mac; site18.zip).
- Pictures checked: 1228-1275, 1918-2401, 2430-2486 (badge 1 to 128, the night on the clock, 9:13), 8060-8106 (the whole thank-you); joints 1261|1262, 8075|8076, 8089|8090.

## 3 January, 0:05 · the reader's second look, mended; tablets measured; the packing in three rounds
- Commit **06d59a6** on story/film (pushed): all of the entry before this one, and the fresh reader's second look (three findings, all mended): (1) a film given up behind somebody who reads no longer takes the ink out of their bar (`dom.ts` `clear`); (2) without WebCodecs the picture lies on its still in size AND place (`picture.ts` `windowOn`: one rule for the film, the plain video through the shader and the bare video; `data-st-tape="bare"`); (3) `/story/#contact` has its bar in ink before any script (`lost.ts`). Checks: film-faults `card` (four windows, 0.0 points apart), `reader` (the name's ink), film-units (74 PASS).
- **new-ai's main card ends at P 20.56** (was 20.67): as Sam picks a time; then the camera goes in, and in a tablet's window the bubble came up behind the title. timeline.ts copied to wt/enc and committed there (63b7481, not pushed).
- **Tablets (1180x745, 1024x690, 1376x950) measured** with film-grounds (needs beside has): inbox-main 0.59/0.56, admin-main 0.61 (at P 8.42, 1376 only)/0.34, admin-second 0.29/0.20, admin-third 0.55/0.43, followup-main 0.34/0.31, you-beat 0.51/0.46, turn-main 0.49/0.25, new-ai-main 0.13/0.12, new-platform 0.35/0.34, new-you 0.38/0.36; all else enough. To be set with the final film, once.
- **Packing: three rounds now (E10, E11, E12; last.sh knows E12).** E10 with 25 to 30 pieces in the early morning, E11 about noon, E12 right after the last picture.
- film-player `door` FAILs in its slowed-down half when the owner's own browser is busy (93 to 96 % on time); at a calm moment 100 %.
- **00:10: E10 sent** (20 pieces: 12-15, 21-23, 73-76, 81-88, 96; 11 machines). Bring home: `bash save/last.sh get E10`. Then a new trial film (look6) out of all that is packed.
- **When the grounds are set with the final film** (timeline.ts `ground`, both trees): a card gets what the worst of the usual windows needs (1536x730@1.25, 1440x900, 1920x969, 1180x745, 1024x690, 2560x1080) plus 0.02, at least 0.12. Then in `story.css` the low window's rule by night simply `max(0.7, var(--shade))` (measured: nothing needs more than 0.69 there), by day `max(0.36, var(--shade))` as it is.
- **look6** = the next trial film: after `get E10` and `last.sh missing`: `bash save/tools/join6.sh` (stand-ins from look5), serve it on 3158, then look5 can go.
- **00:35: the phone's window at the slow phone set again** (`tools/meta.py` GATE; the old keys were made for the old camera): Sione, Anika, Simon, Oscar, Isla + Matiu, Blake + Kiri are whole while it is their turn. `film.meta.json` made anew (also follows Sam's fall as it is since 2 Jan, 17:37); nothing to pack again, it goes into film.json at the next join. Tool: `tools/phonenames.py <from s> <to s> <step>`.
- **00:48: iOS 17.5 (iPhone XR, 414x714) is fine**: fetched with `xcodebuild -downloadPlatform` after waking the simulators first; 0 errors, h264-720 through WebCodecs, whole film, the end, titles' rows right, colours as Chrome's (1 to 4 of 255). Pictures in `safari/runold/17.5`. ("Scroll" over a title there: the build of 23:04, mended in 06d59a6.)
- Player checks on the build of 06d59a6 with look5: rests, lean, touch, ends, holds, jumps, alive, black PASS; film-faults all 123 PASS; story.mjs all passed; Firefox h264 PASS.
- **The watching copy at 60 pictures a second works** (`watch.py 0 999 film.mp4 fps=60 h=1080 crf=19 threads=4`): about 13 pictures a second here, so 20 to 25 minutes; about 250 MB. One for the laptop's folder in full, and out of that file with ffmpeg a lighter one for the phone (1080p30 or 720p60, under 100 MB).

## 3 January, 01:00: the older iPhones are through
- iOS 17.5 (iPhone XR), iOS 16.4 (iPhone 8), iOS 18.5 and 26.1 (iPhone 16 Pro): 0 errors, the whole film, titles' rows right everywhere. (26.0 didn't start on the free machine: nothing lost, 26.1, 26.2 and 26.5 are seen.)
- What they showed and is mended (wt/story, `story.css`, `StoryFilm.tsx`): on the smallest phones (375x548, 360x560) the start screen's title lay over the person at the wheel. Now its words are set closer and begin under the picture; "Find your leaks." stands on one line on every phone; in Safari before 17.5 (nothing balances rows there) a title's last two words stay together (`.st-nb`).
- The doubled names on the tiles at P 25.5 in those pictures ("HHemi") come from the stand-in pieces (old preview's pictures with the final film's moves), not from the page. Look there again once cell 91 is the real one.
