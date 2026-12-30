# The moments between two film pictures (29 December 2026)

Today the page fades one film picture into the next. Where the camera is quick (up to 50 points of 1920 from one
picture to the next, half the film over 5) that shows everything twice. From now on both pictures are MOVED to the
moment that is asked for. Nothing is guessed: the camera is known, how near everything is comes with the film
already, and what a thing does by itself is written down by the film itself (`tools/moves.py`).

`tools/between.py` is the whole sum, as a model in numpy: port `find` and `moment` as they stand. Held against
the truly drawn picture between two film pictures (rms of 255; share of the picture plainly wrong):

| second | faded (today) | moved |
|---|---|---|
| 1.5 | 11.5, 8.5 % | 3.2, 0.9 % |
| 43.8 (Sam's tile rides with the camera) | 17.7, 22.8 % | 5.4, 2.8 % |
| 68.8 (the fastest) | 25.6, 43.7 % | 5.7, 3.4 % |
| 88.6 (the storm) | 33.3, 56.6 % | 15.5, 18.1 % |
| 99.2 | 14.5, 17.5 % | 5.6, 2.9 % |
| 152 | 6.0, 3.9 % | 3.0, 0.1 % |

Pictures to test against: `C:/Nerodyn/story-film/farm/y2` (twelve places; t, t + 1/120 truly drawn, t + 1/60; names in
milliseconds; `.jpg` and `.z.png`), their moves in `C:/Nerodyn/story-film/out/mv1n`, what the model makes of them in
`C:/Nerodyn/story-film/out/between`.

## 1. What travels: the colour of the depth strip

The strip's light plane stays what it is. Its two colour planes, grey until now, carry how far each thing goes BY
ITSELF, across (U) and down (V), in points of 1920 in a sixtieth of a second, right and down being more:

    c = sign(v) * sqrt(min(|v| / 256, 1))         ten bits: 512 + 448 c        eight bits: 128 + 112 c

240 x 135 of them (the colour is half as fine as the light), cut into the same four pieces with the same guard rows,
so the same crops. For the small size (320 x 180) the pieces have to be 46 rows, not 45: 2 + 46 = 48 is even, and
the colour is whole. What stretches and softens the depth (`dilation`, `gblur` in `coded_graph`) must touch the LIGHT
plane only. Which value a cell gets: `between.py field`: of the nine cells round it the nearest one's (as the
stretched depth takes the nearest), then of each four the nearest one's. Do that in numpy and hand it to ffmpeg
ready made; no filter may smooth it.

What it costs (measured): nothing to speak of where things stand (+0.09 KB a picture in AV1), +5.2 KB on 49 in the
storm (AV1), +2.5 on 34 (H.264). It arrives well enough: half of the storm's values within 1.7 points.

The moves come from the farm for every picture of the film, `<name>.m.png` with the plates' names, into
`C:/Nerodyn/story-film/final/moves/` (and `final/moves/door/00000.m.png` ... for the start screen: where everything
goes while the lamp swings on by one of its 65 pictures, taken round each of them). They don't need the plates:
they are the film's own geometry. So the preview p3 can carry them at once (p3 has 30 pictures a second:
between two of ITS pictures a thing goes twice as far; so put into film.json what a value is per, 1/60 s, and
let the page multiply by the time between the two pictures it shows).

## 2. The camera

`film.meta.json` now has a camera key every 0.05 s, from -4.05 s (the way in too). Read as straight lines between
keys, the turn was off by up to 4.3 points; so read place, TURN and LENS with the same cubic (the turn: the four
numbers as they are, neighbours on the same side, then made one long again). Then it is right to 0.014 points on
average from one picture to the next (0.13 at the worst hundredth).

## 3. The page's sum

A small pass at the depth picture's size (480 x 270), once a refresh, only when a moment BETWEEN two neighbours is
asked for: three turns of `find` for each of the two pictures (eight looks at depth and moves each), out of it two offsets
and the share of the second. It wants a target with sixteen bits (RGBA16F, two of them at once, or offsets
packed as you like; EXT_color_buffer_float or _half_float; where there is none: today's fade). Then every place that
mixes the two pictures (SHOW, KEEP, GLOW, the depth under dust, lamp and lean) looks each of them up moved by its
offset and mixes by the share. The light plane with a sharp cubic look (it keeps about 90 % of the finest detail; the fade
keeps 80), colour and depth plain linear. Offsets and share are read linearly from the small target.

* Only between neighbours. A film that stands shows ONE whole picture, as now: let it come to rest on the nearest.
* `creep.ts share` is no longer needed where this runs: at every pace the picture is the true one for its moment, so the slow
  drift becomes silky instead of melting from picture to picture. (It stays for the fallback.)
* Scrolled at up to about four pictures a refresh the true moment is right too (it takes the unevenness out of 1.5
  pictures a refresh). Faster: the nearest whole picture.
* The start screen: the same between two of the lamp's 65 pictures. The camera stands; only the moves.
* What the two pictures cover at the picture's edges, when the camera turns: the edge is repeated there. Nothing to do.

## 4. Whole pictures whenever it can be

A moved picture is nearly the true one, a drawn one IS it. So while the film plays by itself at its own pace, see to it
that whole pictures come up: on a screen of 60 a second every refresh one whole picture (today the share simply stays at
whatever it was when it began, for the whole film), on 120 every second refresh. Steer the film's clock, never more than one per cent
off its pace, until the phase is there, and keep it there; the sound follows the film's clock and won't notice. Where
the screen's own beat doesn't divide (144, 75, 50): nothing, the moments between do it.

## 5. To check

1. The twelve places of y2 through the page's own shader, held against the true picture between: within 0.5 of the
   model's numbers above. Look at 43.8, 99.2 and 88.6 yourself, at full size.
2. A whole picture shown while f is 0 is the same picture as before, to the last bit.
3. Cost: the extra pass and the cubic looks together under 2.5 ms at 1920 x 1080 on this laptop's own graphics
   (it is what the film's readers have). If it is more: the cubic look with five instead of nine taps, or only while f is
   further than 0.06 from a whole picture.
4. No picture shown that is older than the one before it; nothing jumps at a cell's end, at a cut, between door and way,
   when the codec changes, or on a machine without float targets.
