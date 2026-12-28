# The person of the film: how they are made, how far it is, how to go on

Written so that somebody who has never seen this work can carry on. Kept up to date at every natural stop.
Last written: 29 December 2026, 00:58 (NZDT), at the stop for the night. Nothing is running. See "Where it stands" for what is finished and what is not.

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
| `data/person/figure.npz` | every part's points, faces and weights: clothes, pockets, belt, boots, hands, head, collar, cuffs, loops (4 MB) |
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
| bake | `bake.py 400` | all takes | `folds.npz` |

A was begun from the end of B, S from the beginning of E: run B before A and E before S. After ANY change of the acting in
`person.py` the takes of that stretch must be run again and everything baked again. After a change of the letting go run
`fall.py save` first.

**If a run is cut off** (power, sleep): nothing is broken, every step writes beside the old file and renames at the end.
`python make.py list` shows the times; go on with `python make.py from=<first step that is missing>`. Long steps (A 7.5
minutes, E 4, S 5, B 2, bake 2) have to begin again from their own beginning. Their words are in `work/final/log/`.

The numbers that only live in `person.py` (found with `grip_fit.py`, `way_fit.py`, `way_fit2.py`, `start_lab.py`): the
closed hand, the open hand, `OUT` and `LIFT` (the hands' way back round the wheel), `LUNGE`.

## Publishing

    copy the five files from lab/ to next/ (same folders)
    python dev/publish.py        writes all beside their places, then renames them together; keeps the set before in work/published_HHMMSS
    python dev/in_place.py       loads the set from the film's folder, times 13 poses

Then tell the coordinator the time. Never commit from here.

## Checking (all from `dev/`, with `NEW=C:/Nerodyn/story-film/person/lab`, always `< /dev/null`)

| what | command | good is |
|---|---|---|
| speed corners at 120 a second | `kinks.py t0 t1 [motion/x.png]` | no spikes in the push but where a hand takes hold |
| speeds of the whole film | `motion_num.py out.npz` (4 min), `motion_look.py out.npz`, `speed_plot.py out.png t0 t1 out.npz` | no corners |
| feet on the floor | `feet_slide.py t0 t1 60` | under 5 mm a step, none in the floor |
| hands on the handles | `grip_check.py`, `open_check.py 81 82.5` | palm -4.3 mm, fingers -0.5 to -0.9 (pressed), slide under 8 mm |
| hands past the wheel | `way_check.py` | "no places" in front of the list |
| falling arms against body and wheel | `fall_near.py 81.6 84.4 0.0667` | about 4 mm or more (large minus numbers only while a hand is far away: the sign is taken from the nearest point) |
| arms never too long | `reach_lg.py`, `reach_check.py` | under 0.985 |
| the acts meet | `joins.py` | under 0.2 mm |
| the head never dead still | `head_px.py t0 t1`, `head_still.py t0 t1` | it moves in every 2 s |
| hands in the trousers | `give_all.py t0 t1 0.0333` | under 4 mm |
| folds that jump | `cloth_jumps.py a:b ...` | nothing over the walk's own |
| quick strips without Blender | `close_strip.py motion/x.png t0 t1 every across x0,y0,x1,y1 scale` (the film's own camera out of `work/cam.npz`; renew that with `tools/bl.py dev/cam_table.py` if `film/camera.py` changes) | look |
| the real thing in motion | `tools/bl.py dev/motion.py -- out=DIR from= to= h=720 parts=hall,board,drive,person` with `NEWP=<lab>` from `C:/Nerodyn/wt/farm` | look |

Blender only through `python tools/bl.py`, one at a time. **Never run `python -` with a heredoc: it hangs.** Write a file.

## Where it stands (29 December, 00:58, everything stopped)

**In the film's folder** (`C:/Nerodyn/wt/farm/film/person.py` + `data/person/`): the set published on 28 December at 22:16.
Whole, checked, accepted ("excellent"). Safe to render from. Nothing newer has been published, nothing is half copied.

**In work, whole but NOT published: `C:/Nerodyn/story-film/person/lab/`** (these five belong together):
`person.py` (00:24), `data/person/moves.npz` (00:26), `folds.npz` (00:47), `figure.npz` and `rig.npz` (unchanged). The clothes in
`folds.npz` were simulated with exactly this `person.py`. The acting (`person.py`, `moves.npz`, `rig.npz`) is also in
git's folder (`film/sims/person/lab`, `kept`); `folds.npz` (41 MB) is only on this laptop and can be made again with
`python make.py from=B` (25 minutes).

What is new in it against the film's set: a living base for the lamp, first steps without a hop, boots that roll on their own
soles (feet neither slide nor sink), no dead stops while standing, knees that do not lock in the pulls, and the letting go
rebuilt for the close-up camera (80.7 to 83.0 s): fingers open one after another, the right arm falls first, the left hangs in the
air and follows about half a second later, the head goes down with the breath, the weight goes to the right foot before the left
steps back.

Checked with numbers and good: joins 0.19 mm at most, grip -4.3 mm palm and -0.5 to -0.9 mm fingers, feet at most 3.7 mm a step,
nothing in the floor, hands through the wheel nowhere, head never still for more than about a second, folds without jumps.

Not done yet:
1. Looked at in the film's own light: only nine frames so far, 80.5 to 81.3 s, in `out/person/motion/go/` (they look good).
2. The speed curves of the whole film with this acting (stopped half way; nothing written).
3. The strips, the 1920 frames, publishing, the report.

## Next steps, in order

1. The rest of the letting go, every third frame (pictures that are there are skipped; about 20 s each). From `C:/Nerodyn/wt/farm` in Git Bash:

       NEWP=C:/Nerodyn/story-film/person/lab FILM_STRICT=1 python tools/bl.py C:/Nerodyn/story-film/person/dev/shot_next.py -- out=C:/Nerodyn/story-film/out/person/motion/go w=1440 spp=12 frames=2415:2521:3 part=0.36,0.04,1,1 parts=hall,board,drive,person < /dev/null

   then side by side: `python dev/strip_jpg.py C:/Nerodyn/story-film/out/person/motion/go C:/Nerodyn/story-film/out/person/motion/go-strip.png 6 0.5 0,0,1,1 2415 2520 3`
2. `NEW=C:/Nerodyn/story-film/person/lab python dev/motion_num.py C:/Nerodyn/story-film/person/work/motion6.npz` (4 minutes), then `motion_look.py` on it: every corner in the curves.
3. The same strips for 4 to 10, 72 to 80, 81 to 87.5 and 148.5 to 156 s (`motion.py`, or `shot_next.py` with `part=`). Every shot
   with the person at least 700 px tall: 73 to 75.5, 80.5 to 84, 87 to 89.5, 145.5 to 151.5, 158.5 to 160 s; the fast moments at 60 a second.
4. Mend what shows; `python make.py from=B` once more at the very end so that all clothes are of one piece; the checks above.
5. Copy the five files from `lab` to `next`, `publish.py`, `in_place.py`; tell the coordinator the time, with the strips and the 1920 frames.
6. `gather.py`, this file brought up to date.

## Weak places

- The figure's trousers are one simulated layer; close up from behind the pocket edges are drawn, not modelled.
- While a hand is let go of at 81.38 the change of push of the forearm is about 11 m/s2 between two 120ths of a second (the
  accepted stroke itself has 28 where a hand takes hold). Not visible in the strips.
