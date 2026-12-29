# The person of the film: how they are made, how far it is, how to go on

Written so that somebody who has never seen this work can carry on. Kept up to date at every natural stop.
Last written: 29 December 2026, just after the set of 16:16:39 (NZDT) was published. See "Where it stands" for what is finished and what is not.

## What this is

The one human in the film: a white, blank, gender-neutral figure (no face, no hair, skin and clothes the same white
plaster), an ordinary, slightly tired tradesperson in a work shirt, trousers and sturdy boots, 1.75 m tall. They turn the
wheel, let go of it, stand in the storm, look up, put out the lamp and walk out into the evening.

At render time the film only needs these five files (all in `C:/Nerodyn/wt/farm/film/`, in git):

| file | what it is |
|---|---|
| `person.py` | the class `Person`, the skinning (numpy only) and ALL the acting (hand written, every pose is a function of time) |
| `data/person/rig.npz` | 74 bones, the place of a bar in the closed hand (8 KB) |
| `data/person/moves.npz` | tables the acting uses: `helm` (the body's way through one pull), `start` (the lunge the film opens with), `fall_r`, `fall_l` (how each arm falls after letting go) |
| `data/person/figure.npz` | every part's points, faces and weights: clothes, pockets, belt, boots, hands, head, collar, cuffs, loops (4 MB). The cuffs are in it twice: pushed up on the forearm (`V`) and come down (`V2`, `I2`, `W2`); `cuffs_down` in `person.py` says which when |
| `data/person/folds.npz` | the simulated folds of the clothes for every moment, packed into 400 shapes (41 MB) |

They belong together: **always publish all five at once** (`publish.py`), never one alone. If `person.py` moves the body
differently from the folds' simulation, the clothes fit badly.

The rules that are fixed (the owner's): white, blank, neither man nor woman, no face, no hair. Skin and clothes the same
white plaster or bisque. Real folds, trousers that break over the boots, real hands that close round a handle. The
data under 60 MB in all, a pose under about 1.5 s. No frame may depend on the one before.
Only CC0 sources: the body is MakeHuman's base mesh (CC0, the note stands at the top of `source/3dobjs/base.obj`).

Already accepted, do not change: the stroke at the wheel ("exactly like that"), the walk ("the walk that matters most"),
the hand on top of the lamp at 150.0 s.

## Folders under `C:/Nerodyn/story-film/person`

| folder | what is in it | can it be thrown away? |
|---|---|---|
| `lab/` | the version in work: `person.py` + `data/person/` (same shape as the film's folder) | no, until published. A copy of the acting is in git (`film/sims/person/lab`, `kept`) |
| `next/` | what goes to the film next (a plain copy of `lab`, `publish.py` takes it from here) | yes |
| `dev/` | every script: makers, checks, and old one-off edits (`p1.py` ... `p130.py`, `patch*.py`, `fix*.py`, `dbg*.py`) | the old edits yes; the rest is copied to git by `gather.py` |
| `dev/c/` | the cloth solver `cloth.c` (-> `cloth2.dll`) and the small rasteriser `rast.c` (-> `rast.dll`); `build.py` compiles them with Visual Studio 2019 build tools (needs no Windows SDK) | no (in git too) |
| `mpfb/`, `assets/` | MakeHuman's data, unpacked from `story-film/dl/mpfb-2.0.18.zip` | yes: the files that are read are in git (`film/sims/person/source`) |
| `work/final/` | the large files on the way: body, boots, head, garb (sewn clothes), dressed, cloth_w (weights), `take_*.npy` (the simulated clothes, every 30th of a second) | everything can be worked out again (about 30 minutes); keep it if there is room |
| `work/` the rest | trials: `cut*`, `v1`, `before_*`, `next_before`, `published_*` (the sets before each publishing), `tmp*`, `half_*`, `part_*`, `motion*.npz` (speeds), logs | yes, all of it, once the last set is accepted |

Pictures go to `C:/Nerodyn/story-film/out/person/` (`final/` large frames, `motion/` strips and curves).

In git: `C:/Nerodyn/wt/farm/film/sims/person/` holds a copy of every script that is needed (`dev/gather.py` refreshes it),
the source data (`source/`), and what was searched and accepted (`kept/`). The scripts there are the same files as in
`dev/`; work in `dev/`, then run `gather.py`.

## Making it again from nothing

Needs: Python 3.14 with numpy and Pillow (the system's own `python`), no Blender. All steps in order:

    cd C:/Nerodyn/story-film/person/dev        (or the copy in film/sims/person)
    python make.py list                         what each step does and writes, and when it was last written
    python make.py to=figure                    the parts of the figure (about 2 minutes)
    python make.py only=fall                    the falling arms (40 s)
    python make.py from=B                       all the clothes, then packed (about 25 minutes)

Tried on 29 December from the copy in git, in an empty folder: `make.py to=figure` gave `rig.npz` and `figure.npz` exactly
as they are in use, to the last bit (90 seconds in all).

`NEW` (the folder with the person.py in work, default `person/lab`) and `WORKDIR` (large files, default `work/final/`)
choose other folders. If the scripts are run on an empty machine: put `person.py` in `<NEW>/`, `kept/moves.npz` in
`<NEW>/data/person/` and `kept/dressed.npz` in `<WORKDIR>/` first (these three hold what was found by searching or by eye).

| step | script | reads | writes |
|---|---|---|---|
| body | `body.py` | MakeHuman base mesh, targets, bones | `work/body.npz`, `rig.npz` |
| hand, savegrip | `hand.py`, `savegrip.py` | body | `work/grip.npz`, the grip in `rig.npz` |
| boots, head | `boots.py`, `head.py` | body | `work/boots.npz`, `work/head.npz` |
| garments | `garments.py` | body, boots | `work/garb.npz` (panels sewn together) |
| dress (kept) | `take.py dress` | garb | `work/dressed.npz` |
| figure | `figure.py` (with `details.py`, `fuller.py`) | all of the above | `work/cloth_w.npy`, `figure.npz` |
| helm (kept) | `opt_helm.py` | person.py | `helm` in `moves.npz`. The accepted stroke: do not search again |
| start (kept) | `start_fit.py` | person.py | `start` in `moves.npz` |
| fall | `fall.py save` | person.py | `fall_r`, `fall_l` in `moves.npz` |
| B, A, E, S | `chain.py B` / `A` / `E` / `S` | garb, dressed, cloth_w, person.py | `work/take_start`, `take_helm` + `take_off`, `take_end`, `take_stand` |
| steps, splice | `first_step.py d70 0.70 160.3 0.4`, `splice.py try_d70` | take_end | `take_end` from 151.2 s on with softer trouser legs that break over the boots |
| walk (kept) | `keep_walk.py set1355 150.3 151.2 153.0 153.8` | take_end, `work/final/set1355` (the accepted walk's clothes), `work/set1355` (the set they belong to) | `take_end` with the accepted walk's clothes from 151.2 s on. Without those two folders: leave it out, the walk then has the clothes of E and steps, a few millimetres different |
| bake | `bake.py 400` | all takes | `folds.npz` |

A was begun from the end of B, S from the beginning of E: run B before A and E before S. After ANY change of the acting in
`person.py` the takes of that stretch must be run again and everything baked again. After a change of the letting go run
`fall.py save` first.

**If a run is cut off** (power, sleep): nothing is broken, every step writes beside the old file and renames at the end.
`python make.py list` shows the times; go on with `python make.py from=<first step that is missing>`. Long steps (A 7.5
minutes, E 5, steps 2, S 5, B 2, bake 2) have to begin again from their own beginning. Their words are in `work/final/log/`.

**The knitted cuffs.** The sleeve's end is held by a ring at 0.36 of the forearm (`garments.CUFF`). At the wheel the cuff is the short band that shows there. When
an arm hangs, the blouse of the sleeve falls 50 to 65 mm past that ring and hid the cuff, so the sleeve ended like a bell; now a second, long shape of the cuff
(`details.cuff(sd, down=True)`, to 84 mm past the ring) takes over while the arm falls (81 + 1.35 to 2.25 s right, 1.75 to 2.65 s left) and about 28 mm of it show.
**The shirt's tail.** From above (89.6 to 95 s) one could look between belt and shirt into the hollow clothes; a strip from the shirt's held edge down inside the
belt closes it (in `details.loops`). `inside.py` counts such places. **Seams**: the drawn seam line is only allowed where a seam is sewn (point attribute "sewn").

**The way over to the lamp** (147.3 to 150.0 s, `_lamp_state` in `person.py`). Two small steps and a last half one, no wide one: the weight goes on to the left leg, the right foot goes 20 cm
to the side (147.90 to 148.38), the left follows and closes (148.76 to 149.19), the right goes 17 cm to where it always stood (149.26 to 149.60) while the hand is on its way (148.88 to
149.95). Feet never more than 0.46 m apart (the first version: 0.71, which read as a crab's step), the hips at most 14 mm lower than standing. `OVER_TO` holds the feet's steps; how the
hips go between them (`OVER_X`, `OVER_Y`, `OVER_LOW`) is not made by hand: `step_plan.py` finds the gentlest way for which a body on stiff legs would not fall over (the point of the
floor that pushes must lie inside the feet that stand) and writes it into `lab/person.py`. `weight.py t0 t1` measures the same for any stretch: 0.32 s of 3.3 s outside the feet and at
most 5.4 cm, before 1.14 s of 2.2 s and 32.6 cm. From the press at 150.0 s on they stand exactly where they stood in the first version (within 8 mm). For it their feet stand a little
closer together from 121 s on (`EASY`, nobody sees them move: they are out of the picture from 107 to 143 s), and the standing goes slower between 99 and 147 s (`_sway`) so that the
lamp finds the weight on the left leg.
**Past the table** (`PAST` in `person.py`). On the way out the right hand went 3.4 cm into the edge of the table (151.9 to 152.3 s). That arm now stays back a little until it is past it
(at least 11 mm clear of the table and of the leg). Everything else in the walk is the accepted one, to the hundredth of a millimetre, and so are its clothes: `keep_walk.py` eases the
new folds back into the accepted ones between 150.3 and 151.2 s, the right sleeve between 153.0 and 153.8 s.

**The creases in the cloth** (`CREASE` ... in `person.py`, bump only, no new folds needed). They lie across the leg (`CREASE_LIE`: how many to the metre along x, y, z); the same in every
direction they looked like worms. Over the shoulders and the upper back, where the shirt is drawn smooth, only 0.15 of them is left (`CREASE_TAUT`): a crumpled patch between the
shoulder blades showed in the low sun.

**The surface** (`_skin`, `_cloth`, `_knit`, `_belt`, `_boot` in `person.py`): head and hands are plaster finished by hand (not quite even, the marks of the sanding block, patches a
little more matt, a few pinholes); shirt and trousers a fine worn cotton under the same white. The cloth's sheen stays at 0.05: 0.30 was tried and changed 0.07 % of the picture at
159.5 s.

**The line of gold** (`_rim` in `person.py`, from 150.6 s on, when the evening's sun comes in). Against the low sun a thin line of light runs along shoulders, sleeves, head and
legs, as fine fibres would show it. Each surface asks by three rays, begun up to 5 mm to the side, whether the sun would get past just there; where it does, it glows a little, for
the camera only (it lights nothing). It follows the energy of the lamp `ev.sun` by a driver, so by day and at night it is exactly nothing. `RIM` = how strong (0.8; 0 takes it
away altogether, then the surface is as before), `RIM_WIDE` = how far in from the edge, `RIM_ON` = which parts. It only works if a lamp called `ev.sun` stands in the scene.

The numbers that only live in `person.py` (found with `grip_fit.py`, `way_fit.py`, `way_fit2.py`, `start_lab.py`): the
closed hand, the open hand, `OUT` and `LIFT` (the hands' way back round the wheel), `LUNGE`.

## Publishing

    copy the five files from lab/ to next/ (same folders)
    python dev/publish.py        writes all beside their places, then renames them together; keeps the set before in work/published_HHMMSS
    python dev/in_place.py       loads the set from the film's folder, times 13 poses

Then tell the coordinator the time. Never commit from here.

## Checking (all from `dev/`, always `< /dev/null`; `. env.sh` first: it sets `NEW`, `WORKDIR` and goes there)

| what | command | good is |
|---|---|---|
| speed corners at 120 a second | `kinks.py t0 t1 [motion/x.png]` | no spikes in the push but where a hand takes hold |
| speeds of the whole film | `motion_num.py out.npz` (4 min), `motion_look.py out.npz`, `speed_plot.py out.png t0 t1 out.npz` | no corners |
| feet on the floor | `feet_slide.py t0 t1 60` | under 5 mm a step, none in the floor |
| hands on the handles | `grip_check.py`, `open_check.py 81 82.5` | palm -4.3 mm, fingers -0.5 to -0.9 (pressed), slide under 8 mm |
| hands past the wheel | `way_check.py` | "no places" in front of the list |
| falling arms against body and wheel | `fall_near.py 81.6 84.4 0.0667` | about 4 mm or more (large minus numbers only while a hand is far away: the sign is taken from the nearest point) |
| would a body fall over there | `weight.py t0 t1` | the pushing point inside the feet, or a few cm outside for a moment |
| hands against the table | `table_deep.py t0 t1 step`, `pass_try.py` | minus numbers (clear of it) |
| how far new clothes are from old ones | `folds_diff.py set1355 t0 t1 step` | (to know if a mix is harmless) |
| arms never too long | `reach_lg.py`, `reach_check.py` | under 0.985 |
| the acts meet | `joins.py` | under 0.2 mm |
| the head never dead still | `head_px.py t0 t1`, `head_still.py t0 t1` | it moves in every 2 s |
| hands in the trousers | `give_all.py t0 t1 0.0333` | under 4 mm |
| folds that jump | `cloth_jumps.py a:b ...` | nothing over the walk's own |
| quick strips without Blender | `close_strip.py motion/x.png t0 t1 every across x0,y0,x1,y1 scale` (the film's own camera out of `work/cam.npz`; renew that with `tools/bl.py dev/cam_table.py` if `film/camera.py` changes) | look |
| what moves by how many pixels from one film frame to the next, in the film's own camera | `px_jolts.py t0 t1` | no single high value |
| skin through cloth, looks into empty clothes | `through.py t0 t1 step`, `inside.py t0 t1 step` | nothing over about 0.5 % of the figure |
| all the number checks at once (10 minutes) | `bash check_set.sh [names]` -> `work/check/*.txt` | as in the lines above |
| do petals of `film/data/breeze.npz` go through the legs | `petals.py` | "frames with one inside: 0" |
| how far feet, hips, hands and head moved against the set in the film | `way_diff.py t0 t1` | (to know what else must be worked out again) |
| a small place as large as you like | `zoom_at.py T joint K [dx,dz]` prints a camera (`cam=`) for `close.py`: never draw a very wide picture and cut (17 GB) | look |
| how high the person stands in the 1920 picture | `tall.py t0 t1 step` | (to know where to look large) |
| one moment large, 2880 wide, with other surfaces | `tools/bl.py dev/close.py -- out=DIR w=2880 spp=40 parts=.. shots=81.4@0.60:0.36:0.98:0.95,149.9@all mat=skin2` (`mats_try.py` holds the tries) | look |
| before and after side by side | `pair.py out.png scale x0,y0,x1,y1 a.png b.png "a" "b"`, `crop_big.py` | look |
| the real thing in motion | `tools/bl.py dev/motion.py -- out=DIR from= to= h=720 parts=hall,board,drive,person` with `NEWP=<lab>` from `C:/Nerodyn/wt/farm` | look |

Blender only through `python tools/bl.py`, one at a time. **Never run `python -` in any form: it hangs and burns a processor core until it is stopped.** Write a file.

## Where it stands (29 December, 16:16)

**In the film's folder** (`C:/Nerodyn/wt/farm/film/person.py` + `data/person/`): the set published on **29 December at 16:16:39**, all five files, whole, checked, looked at in motion.
Safe to render from. `lab/` and `next/` hold the same files. The set before (29 December, 13:55:22) is kept in `work/set1355/`, the one of 28 December, 22:16 in `work/published_135522/`.

What is new in it against the set of 13:55:22 (nothing else has changed: the wheel, the letting go, the storm and the walk are the same):

- the way over to the lamp in small steps, with the weight where it belongs (147.3 to 150.0 s), its clothes simulated again from 144.9 s on;
- the right hand clears the table on the way out (151.9 to 152.8 s);
- the small creases in the cloth lie across the leg, and there are hardly any over the upper back.

What the set of 13:55:22 brought: a living base for the lamp, first steps without a hop, boots that roll over their own soles, the letting go rebuilt for the close-up camera, the
knitted cuffs under the hanging sleeves, the slit between belt and shirt closed, the hand-finished plaster of head and hands, the line of gold against the evening sun.

All number checks passed (`work/check/*.txt`). Looked at large and in motion in the film's own light: 4 to 10, 72 to 80, 81 to 87.5, 85.2 to 98.6, 147.4 to 156, 157.6 to 160.2
(`out/person/motion/set-*.png`, `strip-*-now.png`), and stills 2880 wide (`out/person/try/still/`). No fault in shirt or trousers in the raking evening light.

## Next steps, in order

1. Whatever the coordinator finds in the final frames.
2. The petals (`film/data/breeze.npz`) go by the person's way: after a new wind or a new walk run `petals.py`.

Tried and advised against: a heavier weave (threads near the size of a pixel would shimmer), a light edge on the pockets (no visible gain in the full frame), ears (a blank head with ears
turns uncanny, and the rule says blank), more sheen on the cloth (cannot be seen), clothes the light shines through (they should stay plaster).

## Weak places

- The figure's trousers are one simulated layer; close up from behind the pocket edges are drawn, not modelled.
- While a hand is let go of at 81.38 the change of push of the forearm is about 11 m/s2 between two 120ths of a second (the
  accepted stroke itself has 28 where a hand takes hold). Not visible in the strips.
