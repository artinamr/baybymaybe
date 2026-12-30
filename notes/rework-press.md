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

**The star of light on Sam's tile: gone** (30 December, after the four rests)
- What it was: Cycles keeps a list of lamps and gives each point's rays to the nearest and brightest of them by whole bundles. The tile's own amber edge lies right beside its face and can never light it: where a corner of the edge rose above the domed face's shading plane, the rays went there and the light of the real lamp was lost. That made the star with eight points at 51.0. The tiles to the left and right on the line stand in the list too, for a glow that is nought: at press 1 they took half of his light.
- What was done: from 37.6 to 59.05 neither his edge nor those tiles are aimed at from his tile (`tile.not_itself`, light linking; hung on in `world.sam_pose`). Nothing else in the picture changes. (To let the edge shine from its front only, or to take only the face off the list, changes nothing: tried.)
- Measured against a slow reference (160 samples, nothing cut off): at 47.4, 54.2 and 56.25 right within 3 %, at 51.0 within 5 %, falling off softly to 0.8 in the upper right corner; across the old star's outline the step is 1.02 (it was 1.83). The brightest colour of his face at press 1 is 228 of 255.
- At 59.0 his tile would have jumped by 5 to 8 of 255 to the film as it is drawn from there on. So from 57.4 on it gives that back softly (`DIM` in world.py, the face's number "dim"), and at 59.0 it is where the film goes on.
- Before 41.2 his tile is not in the picture (from 37.4 on), so nothing steps at the beginning. A machine keeps the scene loaded from picture to picture: no machine's list should go over 59.05 (see "Not certain").

**Pictures**: `C:/Nerodyn/story-film/farm/pr3` (the whole sequence, four a second), `pr4` (45.25 to 53.25 after the last changes), `pr5` (the four rests at final size; developed in `pr5/dev`), `pr6` (the lists of jumps).

**Other people's files changed for A**: film/world.py (`trembling`, the lamps' swing, `PR.edge_light(t)`), film/person.py (`HAUL`, `HAUL_FOR`), film/camera.py (the keys 44.2 to 57.15, `shock`).

## C. The 53 who leave: in the making

The new route is in film/camera.py behind `try=camc:1`; without it the film is what it was. The names are dealt by `tools/names.py` into film/data/seats.json; as long as that file is not there, the queue keeps the old names.
