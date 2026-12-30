# The things of D, all of E, and the reply at six (branch farm/line)

What each part is, which seconds are different, which times moved, what is not certain. Pictures: `C:/Nerodyn/story-film/farm/li3` to `li6`, `li8` and `li9` (`li7` was called off before it was drawn). The strip of 130 to 143 is `li6/strip-130-143.jpg` (drawn before the wipe of the stars, the limb and the branch behind the words); the two rests as they are now, with words, `li9/133400-words.jpg` and `141750-words.jpg` (and as a 1280 x 720 screen has them, `-1280.jpg`).

## Before 107 s
- 99.24 to 99.60: the phone's page is blank with the grey spinner, button and all; at 99.60 the whole page is there at once (`B["page"]`).
- The glass tray is 9 cm shallower in front, with a slimmer foot and a fine joint round it; Aroha's tile stands in the place right before Sam's.
- Nothing else that is seen before 107.0 is different (compared part by part, every half second).

## D, 113.6 to 131: the things
- 114.10 to 114.75 Aroha's question comes up on her card while the light goes (it no longer rewrites itself in view).
- 116.2 to 117.4 the tray comes down with her card to the height of a hand; 118.0 a hand on it: tick, "Answered 8:05am"; 118.35 to 119.7 up again, 119.64 off the tray, 121.05 back in the line.
- 116.4 to 117.6 the Send button comes up out of the floor (out of the picture), 125.55 it is pressed and gives 4.5 mm, its plane goes, 125.95 the Quote's badge opens, then a tick on the button; 132.0 to 133.2 it goes down again (out of the picture). No light runs anywhere.
- Where a hand touches: `NL.CARD` (-6.92, 0.02, 1.9875) and `NL.SEND` (11.75, -0.85, 1.9875). `NL.tray(t)` says how far the tray is down, `NL.her_at(t)` where her card is while it is not in the line.

## E, 130.6 to 143.2: Sam's deck and the year (`film/deck.py`, `film/tree.py`, camera keys 132.5 to 144.6)
- Five metres by four of new cedar round the jacaranda, one step high: every board sawn from a log of its own, two screws at each joist, an eight-sided trimmer, a bench behind the trunk. Dry and satin. It is there from 110.0 to 143.6 and is never seen to come or go; before that the tree stands in its round bed as it did.
- The second bubble (`say2`) has its point on the right now, over Sam's tile, and is turned 10 degrees to the lens (from 110.0, out of the picture).
- 134.90 to 135.24 the five stars go away with their words, by the same wipe, holes and all; the bubble is empty until 139.85. (They no longer turn back to white: if the sound has a turn there, it goes.) For that third of a second two bubbles stand in the same place, one with stars and one without, each cut off where the wipe is (`half` in newline.py).
- The thick limb that was sawn off right of the bubble goes on: in its own bark up into the crown, with the branch that grew there before, turned away from the bubble (`film/sims/tree/limb.py` -> `film/data/limb.npz`; tree.npz is as it was). It is there with the deck, 110.0 to 143.6, never seen to come or go; the other small saw cuts are as dark as the bark in that time.
- The long low branch on the tree's far side, whose loose clusters showed left of the bubble behind the ends of the words, is not seen by the lens in that time (`film/sims/tree/aside.py` -> `film/data/aside.npz`). Left of 0.41 of the picture and from 0.10 to 0.42 there is now nothing but the wall, at every moment words stand there. Its wood, all its flowers (2,097 of the 36,624) and leaves are still there for the light, so the shade on the floor is what it was. What used to fall out of it falls from the nearest twig one sees, to the same place. Drawn and compared with li8 (li9, both rests at 1440): not one violet pixel left in that corner; everything else is the same picture (1.3 of 255 on average, which is grain; no patch of 24 pixels by more than 4).
- The year on the boards: 135.1 to 136.2 flowers fall, a few stay lying; 137.0 to 138.3 a wind along the boards takes them; 137.6 to 138.3 gold leaves fall, from 138.9 the wind takes those; the wood bleaches slowly. 138.7 to 139.6 it flowers again.
- 139.85 "One year on", 140.3 the one answer under it ("Yes, Wed 2pm"), 141.05 touched, 141.10 to 142.40 the oil runs along the boards: warmer and a little darker, not wet. Sam's tile says "Booked again".
- Camera: both rests (133.5 and 141.5) from the same place; in between forward and down to the deck, almost without turning, and back.

## Six o'clock, 152.9 to 157
- The first bubble answers a late enquiry by itself: 152.90 one slow swell of light in its rim and in the thread under it, 153.20 it begins to write, 154.6 all there: "6:00pm / Hi Nina, thanks for getting in touch. When could we come and measure up?" Nina's tile stands under its point. Its white is a soft pane (`six`, 0.42). The ink on it: 8 to 1 where the letters are large enough to measure (li4); in the 640 wide trials of the lens as it is now they are thinner than a pixel and give 5.

## Times in `B` (newline.py) that are new or moved
page 99.60 (new) · asked (114.10, 114.75) (new) · tray (116.2, 117.4) (new) · card 118.0 (new) · lift (118.35, 119.7) (was the tile's own way back) · fill, the second: 123.60 (was 124.25) · send 125.55 (new) · late 152.90 and evening 153.20 (new) · months: gone. Everything else, all stamps among them, is where it was.

## In other people's files
- `tools/meta.py`: the place for the pointer over the tray goes down with it (`AREAS["shelf"]` less `NL.tray(t)`, 114.4 to 117.0).
- `film/camera.py`: farm/day's key at 143.4 is now two, 143.3 and 144.6, so that the way out of E has no corner.

## Not certain
- `tools/jolts.py` has not been run over E on the farm. By my own sums the lens does at most 5.5 m/s, 7.3 m/s2 and 0.98 widths a second between 130 and 147.
- At 118.6 the hand still covers the start of "Aroha" while the card begins to rise (farm/day's acting).
- The sound was not touched. If anything in it hangs on the stars turning back (135.0 to 135.7), there is nothing to see there any more.
