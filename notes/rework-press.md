# The three presses (A), and the 53 who leave (C)

## A. The three presses: done

**What one sees now.** Past the owner at the wheel (44.2), to the front of press 1, square and calm: the sign "1", the plate SPREADSHEET, the first blow whole, Sam's card under it (rest 47.4). Along with the card, down to the height of the belt: press 2 near, from its right (rest 51.0). Press 3 from the front, nearest of all: Invoice (rest 54.2), PAID (55.25, rest 56.25). Then straight back and out, INVOICE, the belt that climbs away. No works hang across the picture; Sam's tile is never nearer than 1.36 m; between the machines the picture moves at most one width a second, for a moment 1.2 on the way out (56.9).

**What the machines do.** Each die is lifted slowly and falls by its own weight, like a drop stamp; the lens feels every blow (two knocks, 8 and 4.3 a second, gone after a third of a second); Sam's edge lights up under the die; the hall's lamps tremble on their flexes; dust comes down; the owner's pull ends with every blow. The rims of the little hand wheels are black japan here instead of polished steel, because they pass behind words.

**The seconds that are different from the film of 28 December**
- the camera: 43.08 to 58.6
- the presses themselves (the windows' light in the enamel, dies, lamps, dust): 42.4 to 58.5; after 59.0 not one of their numbers is different (compared at twelve moments up to 107)
- the hand wheels' rims: 43.4 to 58.35 (they turn black and back to steel while none of them is in the picture)
- the hall's lamps trembling: 46.75 to 58.4
- the owner's hands on the wheel (`HAUL` in person.py): 22 to 69, but in that time the owner is in the picture only from 43.9 to 44.9

**Event times moved: none.** Strikes 46.75, 50.25, 53.75, 55.25, the line's stops and the words' windows are what they were. For the ear, if anybody wants it: a die starts to fall 0.47 s before its blow and is up again 0.9 s after it (press 3 comes down for PAID from 54.81).

**To be made again for the player**: the camera (`tools/meta.py`) and the moves, 43.0 to 58.6. The camera's list has a key every 0.05 s; that is too coarse for the knocks, so from each strike to 0.7 s after it it wants one for every picture (1/60 s).

**Checked**
- Words (tools/wordlight.py, on pr4 and on the rests): the white of the words against what is behind it is at least 9.4 to 1 at presses 1 and 2. Two places are lower and stay: 4.9 to 1 at 54.2 (press 3's left rack, grey steel, behind "oice."), and 4.0 to 1 for a third of a second around 57.25, where the plate INVOICE goes past behind "paid." on the way out. To miss it the lens would have to rush (12 m/s2 and more, 30 degrees a second).
- The sign "1": its left edge is at 0.395 of the width or further right from 46.0 until the words have gone (0.389 in their last picture); the words end at 0.348.
- Jumps (tools/jolts.py, 43 to 59, in pr6): only the blows and what they shake; the old drum going past at 43.4, softer than it was (21 pixels instead of 27); one shoe of the climbing belt at the picture's edge at 58.35. Nothing comes or goes in the picture.
- Every joint of the three machines at 3,836 moments: closed to 0.37 mm.
- 73.0 s drawn again (pr3): the same picture as the old one.

**The star of light on Sam's tile: gone, and one rule for the lamps all through the film** (30 December)
- What it was: Cycles keeps a list of everything that glows and aims rays at it. The tile's own amber edge lies right beside its face and can never light it: where a corner of the edge rose above the domed face's shading plane, the rays went there and the light of the real lamp was lost. That made the star with eight points at 51.0. The other tiles stood in the list too, for a glow that is nought: at press 1 they took half of his light.
- What was done: his edge and the tiles beside him are not aimed at from his face (`tile.not_itself`, light linking; hung on once in `World.__init__`, for the new line's Sam in `newline.jobs`), and whatever gives no light, or none worth aiming at, is off the list everywhere (`film/lamplist.py`; `try=list:0` is as it was). A NEW glowing surface stays on the list until its name stands in `lamplist.OFF`.
- The whole film is drawn new with it: a quarter to two fifths less time, and nearer to the right light.
- Measured against slow references without any cut-off: Sam's face at 47.4, 54.2, 56.25 right within 3 %, at 51.0 within 5 %; across the old star's outline the step is 1.02 (it was 1.83); the brightest colour of his face at press 1 is 228 of 255. In the light half his face at six moments from 106.5 to 139.0 within 1 to 2 %, and nine whole pictures from 101.0 to 154.0 within 0.2 of 255 on average.
- The cut-off for direct light (`sample_clamp_direct`, 12 in the old hall, 5 in the clean one) stays. It takes away what the lamps and the low sun mirror in the polished floor; without it a white stripe runs through table and person at 154.0. That is what makes the floor look satin and not wet.

**Pictures**: `C:/Nerodyn/story-film/farm/pr3` (the whole sequence, four a second), `pr4` (45.25 to 53.25 after the last changes), `pr5` (the four rests at final size; developed in `pr5/dev`), `pr6` (the lists of jumps).

**Other people's files changed for A**: film/world.py (`trembling`, the lamps' swing, `PR.edge_light(t)`), film/person.py (`HAUL`, `HAUL_FOR`), film/camera.py (the keys 44.2 to 57.15, `shock`).

**The desk lamp, 142 to 150.1** (30 December; film/evening.py, film/world.py)
- The lamp on the table stands a hand's breadth over the wood, and the wood seldom asked it: Cycles chooses first between all that hangs in the hall and the sun with the sky, by the hall's whole power. An answer that is seldom asked for counts for many, and died at the cut-off for direct light: more than a third of the light on the table was missing; and so it was on the edge of the hand and the strip on the thigh.
- Now a second lamp stands at the same place (`ev.lamp.pull`, 30 kW, `try=pull:0` puts it out) and shines straight up into the shade, at nothing. It lights nothing and is never asked itself; it only weighs on the hall's side of the scales, for the table, what stands on it, and the person (`Evening.at_table`, light linking).
- Measured on the machines against slow references without any cut-off, at 145.7, 148.2 and 149.7: worst patch of the table's top 57 of 255 too dark without it, 41 with 3 kW, 27 with 10, 24 with 30, 23 with 100. What is left is the middle of the pool, which burns out in the reference and stays warm wood in the film. The person: nothing changes but what the lamp lights. No time lost.
- It comes in from 142.0 to 143.0, when neither the table nor the person is in the picture (table 144.4, person 144.3), and goes out with the lamp, 150.0 to 150.1. Before 142 no picture is different.
- If another small lamp ever stands near something that is seen large: this is the cure, not a higher cut-off.

## C. The 53 who leave: done

**What one sees now.** The lens sinks behind the hundred to the lip of the platform, as low as they stand, before the first of them goes (20.62). They turn round, come up to us and go down past us, large, one after another and then two at a time: Sione (21.4), Simon and Oscar (22.0), Isla and Matiu (22.9), Hemi (23.5), Blake and Kiri (24.4). The page of the slow phone stays to the right of the words. The last two go over beside the ones who stay; then in, on to the bare boards: Sam at the edge of them, waiting (rest 25.3).

**What is true still.** 53 of the 100 leave (26 over the near edge, 27 over the far one): who falls when and how is untouched (`film/data/crowd.npz`). No event time moved. The words' windows are what they were.

**The seconds that are different**: pictures 1060 to 1650. The camera 17.67 to 27.5; the names the queue shows 18.0 to 27.5; one soft lamp over the near edge 19.9 to 25.6 (`phone.lip`, 45 W; `try=lip:0` puts it out). Before and after, the camera is the same to 4 thousandths of a millimetre, and whoever can be read there has the same name in the same print.

**The names**: dealt by `tools/names.py` into `film/data/seats.json`, so that none stands in a picture twice (checked every 0.05 s: 58 people can be read at some time, 28 at once at most). If the camera between 17 and 28 s changes, or who falls when: `python tools/names.py`, and commit seats.json; `python tools/names.py check` only looks. The queue prints from its own sheet (`film/tex/jobs-queue.png`, `prints.QUEUE`): the names 19 to 31 there are other ones than on the lines.

**To be made again for the player**: the camera (`tools/meta.py`) and the moves, 17.6 to 27.5.

**Checked**
- The ones that leave are the brightest and the largest thing: their faces 167 of 255 in the middle (144 without the lamp), 0.2 to 0.4 of the picture wide, each about 0.6 s in it.
- Speed: hardly ever over one picture width a second. No tile goes through another, none comes nearer to the lens than 1.16 m (Simon, 22.27).
- Words: at least 11 to 1 against what is behind them (tools/wordlight.py, 34 pictures).
- Jumps (tools/jolts.py, 17.4 to 28.0): none that C brings.
- At 26.9 to 27.15 Sam's tile touches the left edge of the picture, on the lens's way to the gate. Before, he was quite out of it from 26.5 to 27.2; what stands from 27.5 on fixes that swing.

**Pictures**: `C:/Nerodyn/story-film/farm/pr28` (the whole sequence, four a second; four rests at 1440), `pr24` (the two lights that were compared).

**Other people's files changed for C**: film/camera.py (the keys 18.4 to 27.08), film/flow.py (`NAMED`, `SEATS`, the queue's names), film/phone.py (the lamp, the sheet). New: tools/names.py, film/data/seats.json, film/tex/jobs-queue.png.

## Not certain
- Nothing that I know of in A. The enamel's window light and the mechanism are made for the presses' own seconds; another camera there would want a new look at both.
- C has been judged from strips and rests, not from the finished film with its sound.
