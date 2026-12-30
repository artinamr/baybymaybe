## By day (30 December)

The same person in the white half (113.6 to 131 s and 134 to 160 s): a hand on Aroha's card at 118.0, on the Send button at 125.55, the laptop shut at 148.2, the lamp at 150.0, the walk out.
All of it is written in **`film/byday.py`** (`act(t)`; `person.act` hands over to it), on the branch `farm/day`, working copy `C:/Nerodyn/wt/farm-day`. No cloth was worked out again.

- **The folds are borrowed.** The gesture at the lamp (145 to 150.5 s) has its own simulated cloth. Each touch is that same gesture, worked out in the lamp's own place and time (`T = t - touch + 2.7`) and then
  carried with body and folds to where it happens (`Touch.there`, `Touch.here`, `PE.at`). So the hips and the back may only do what they do at the lamp; arm, hand, fingers, head and the way in are free.
- **The ways in** are `Way`: a walk along a bent path whose last step ends in the lamp's own stance. `scan_way.py` and `scan3.py` look for one that keeps the arms and legs long enough and clears the things.
- **Hands on things** are `Flat`: a whole hand laid on a surface; the bend of every finger is worked out from its own skin (`flat_card.py`, `flat_send.py`), `touchskin.py card|send a b step` measures in the film's own pose how
  far each finger is from what it touches (within half a millimetre at both), `cup.py` the heel of the hand against the button's cup.
- **They come in from the side**, never from below: `enter.py a b step` says which parts of the body are in the picture.
- **Only one of them at a time**: the changes of place at 120.3 and 134.0 s happen outside the picture.
- Ironed: the crease at the right sleeve's end between 81.8 and 82.4 s (`Folds.iron` in `person.py`).

The scripts are in `dev/day/` (in git: `film/sims/person/day/`), all without Blender, a few seconds each: `plan.py` (a sketch of any seconds in the film's own camera), `check.py` (speeds, stretch, slipping feet), `clear.py`
(distance to tray and card), `try_key.py` (the camera's speeds with other keys), `pagewords.py` (the page's words over real pictures: contrast, distance to the sheets). `gather.py` now saves into `farm/day`
(`FARM=...` for another working copy); `lab/` holds this newest `person.py` and `byday.py`.

