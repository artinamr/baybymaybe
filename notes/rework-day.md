# The person by day (D 113.6 to 131, F 143.2 to 160)

Branch `farm/day`. **The seven rests at 1440, plain and with the page's words, and all on one sheet: `C:/Nerodyn/story-film/out/day/rests/`** (`dev/day/rests.py` lays them: 116.217 from trial da7, 118.300 from da6, 125.617 and 154.583
from da4, 129.783 from da5, 121.933 and 148.200 from da3). Strips: `C:/Nerodyn/story-film/farm/da2` (all of both scenes), `da3` (what changed after it), `da4` (the arm at card and button), `da7` (the night); as sheets `out/day/da3-a.jpg`,
`da4-b.jpg`, `da7-b.jpg`.

## What happens now

| seconds | |
|---|---|
| 117.0 to 119.0 | With the light the person walks in over the LEFT edge, up beside the tray, turns to it and lays four fingers over the upper edge of Aroha's card (118.0): "Answered 8:05am". The hand comes off as the card goes up (118.4). |
| 123.3 to 131.0 | They walk in over the RIGHT edge under the second sheet, stand from head to foot in the picture, lay a flat hand on the Send button (125.55) and stay, looking up at the sheets. |
| 144.5 to 150.4 | They stand at the lamp from the first picture of it, shut the laptop (148.2) and put the lamp out (150.0; the accepted gesture). |
| 150.4 to 160.0 | The walk out as it was. |

In both the hand lies the way the forearm comes from, the wrist nearly straight at the card and bent back by 36 degrees at the button, as one presses something flat.

Three times the same quiet gesture; nothing else was added. All of it is `film/byday.py`; it borrows the simulated cloth of the lamp (see `person.md`, "By day"). No new data.

## Seconds that look different from the film before

113.6 to 131.0 (camera and person; until 117.0 Sam's tile and its rim), 142.0 to 151.4 (camera, person, laptop), 151.4 to 160.0 (the person's place to the sun: camera keys 158.6 and 160.0), 81.8 to 82.4 (one crease at the right sleeve ironed out).

In the figure itself (`person.py`) two small things are new, for the card and the button only: the seat of the trousers is drawn even between the thighs (`Folds.seat`; a deep dark crease on each side of a pouch,
which nobody saw at the lamp but the lens is 2.9 m away here); and at the card the fold on the outer side of the right elbow is ironed out, where it stood up like a lip (`Folds._ironed`, "elbow"). Every other moment of the film is the same to the last bit (`seat_same.py`).

## Skin through cloth (added on 30 December, evening)

The ironed elbow let the forearm's skin through the sleeve, at the lamp (up to 340 points of the 2880 picture at 149.0; some of it had been there before the iron) and at the card (131 at 118.0, 17 in the rest at 118.300).
Counted over the whole light half the foot of the neck came through the jumper as well (731 points at 117.15, about 80 from 144.6 to 145.2, about 100 near 90.0). From 88.9 on (the neck from 80.5, see below) both are drawn in by 12 mm where the clothes cover them
(`person.slim`, `UNDER`, `SLIM`). Now, over all 712 moments from 88.9 to 160.0, a tenth of a second apart: never more than 3 single points. Of the drawn-in skin at most 7 points are ever in sight (89.9 to 94, from high above, down into the collar); every other point of the figure is where it was,
and before 80.5 everything is the same to the last bit. Counting: `poke_all.py a b step`; it also finds the old faults, with the numbers above.

The dark half, 0 to 88.8, every tenth: over 100 points only as they let go of the wheel, the foot of the neck beside the collar: 201 and 393 at 80.9 and 81.0 (near x 1055, y 1370), 251, 239 and 153 at 81.7, 81.8 and 81.9 (near x 1163, y 1130);
none in the rest at 81.400. The coordinator took the neck's cure from there on as well: `UNDER["head"] = 80.5` (2 points at most are left).

## The lamp scene at the film's real size (added on 30 December, evening)

Seen at 2880 wide, three small things drew the eye at 148.2. Changed for the whole scene, 134.0 (out of sight) to 151.6; outside it no point in sight has moved (`lamp_same.py`):

- **The right elbow.** A lip with a dark hollow stood up on the outline. It is ironed out (`Folds._ironed`, "crook": the card's way, but less far down the forearm, or a dent is left there).
- **The seat of the trousers** is drawn even as at the card and the button (`Folds.seat`).
- **The left hand.** What shone golden between the legs were its fingertips, from 145.7 to 149.05, lit by the lamp. It now hangs before the left thigh (`byday.LEFT`: the arm 6 degrees further back, 4 further out, the elbow 4 straighter)
  and does not cross the gap any more. In all 435 pictures from 144.5 to 151.7 hand, cuff and sleeve stay 23 points of the 2880 picture (3 cm) or more from the open gap (`left_all.py`), 4 cm from the trousers and 28 cm from the table.

Looked at in the film's own light and size (trial da9: 144.6, 147.1, 148.2, 150.0, 151.0, 151.6, the person's part of the picture): lip, hollow and the golden tips are gone, nothing new draws the eye.
The sheet, with 148.2 as it was beside it: `C:/Nerodyn/story-film/out/day/lamp-proof.jpg` (`dev/day/lamp_sheet.py da9` lays it again).

`person.evened(t)` says how far: all of it until 150.9, nothing from 151.6 on, before the first foot lifts (151.65); the walk has its own folds. The evening moves the cloth by at most 24 mm at the elbow and 20 mm at the seat, on the way out by 17.
From one picture to the next no place moves more suddenly than before (`lamp_jolt.py`: change of step at the seat at most 0.91 points against 0.97, at the elbow 2.33 against 2.42; the left hand at most 0.54 m/s against 0.75).

## Times

- A new rest: **118.300** (frame 7098), in `film/rests.txt`.
- `B["fill"]` of the quote 123.60 (agreed earlier). The answered foot of the card is wiped on in 0.28 s instead of 0.42, so that the tick stands at 118.3; the three pills of the sheets are filled in 0.32 s instead of 0.40, so that "Paid online" stands full at the rest 129.783.
- **Sam goes four places on ahead at 117.9** (`SKIP` in `newline.py`; it was 114.75). With the calm camera he stood at the left edge of the picture then and turned into Liam in one frame. From 117.0 to 119.0 the whole line is above
  the picture. So it is Sam's tile, not Liam's, that passes behind Aroha's card (rest 116.217), and at 3:12am his amber rim goes down with the hall's light to an ember (`RIM`), up again out of sight.
- Not moved: card 118.0, send 125.55, stamps, lamp 150.0, the words and their windows.
- The words of the three sheets stand at the UPPER LEFT again (`film/cards.py`: only `("new-ai", "beat")` is still in `LOW`). **In the player the same has to be done with these pictures: `components/story/timeline.ts`, the card
  `new-platform` / `main`, take out `at: "low"`** (its window and its ground of 0.34 stay; that is what was measured).

## Camera keys

114.9 to 129.6 and 146.0 to 160.0 as looked at in da2. Two changed after it, both because of the 1.2 widths a second: 119.8 (-0.9, -7.6, 3.9) to (-1.4, 1.8, 4.1), 52 (was 1.64, now 1.02), and
farm/line's 143.3, look-at x 11.9 and 57 degrees instead of 11.3 and 55 (was 1.24, now 1.12).

## Checks

| | |
|---|---|
| hands on things | all four fingers within 0.6 mm of the card's edge; fingers and thumb within 1 mm of the button's glass, the palm 2 mm over it, the heel on the cup's lip (`touchskin.py`, `cup.py`) |
| her name | free from 117.9 to 118.4: the elbow is raised, or the sleeve hangs before the A (`namefree.py`) |
| speeds | card: body 1.34 m/s, 7.6 m/s2, hand 2.7 m/s, 14 m/s2; button: hand 0.95 m/s, 4.5 m/s2; lamp: hand 0.8 m/s, 3.7 m/s2 |
| feet | slide at most 6.4 mm, while they are outside the picture; standing 0.3 mm |
| clearance | body 175 mm from the tray and its lip, the hand passes the lip at 88 mm, body 350 mm from the button's stalk |
| camera, sideways | at most 1.12 picture widths a second (142 to 150.6), 1.02 (118.2 to 121.4), else under 0.55 |
| words at the upper left | with the page's own rules and veil (`pagewords.py`): least contrast over the whole window 120.4 to 130.0: 4.8 to 1 at 1440 x 900, 4.9 at 1280 x 720, 4.9 at 1920 x 1080 (at 129.78 and at 121.0; 8 and more from 126 to 128.4); the nearest sheet 73, 74 and 116 px or more from the words until 129.8; the words go at 129.95 |
| jolts (`tools/jolts.py`, 113 to 160) | in these seconds only Sam's change of place was in sight, and is not any more; what else it lists lies in the falling leaves (130 to 141) |
| one of them at a time | the changes of place at 120.3 and 134.0 s are outside the picture |

## Not sure of

- The contrast of the words hangs on the light of the hall at dawn (`look.py`): measured on the pictures of da3. If the wall at the upper left gets darker than it is there, measure again (4.5 to 1 is the limit for the small lines).
- The folds at the card and at the button are those of the lamp, carried over. From 2.9 m and 7 m they hold; a closer lens than now would show that the shirt does not know the card.
- While they read the laptop (144.4 to 146.9) the head moves only 7 to 10 mm: breathing, no more.
- At the card one sees a little of the inside of the right sleeve's end. It reads as a turned-up edge.
