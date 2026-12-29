#!/bin/bash
# The trial of the plates' way through the encoder: made-up plates, the preview as filler, the film's first nineteen seconds.
cd /c/Nerodyn/story-film/player
time python -B /c/Nerodyn/wt/story/tools/film/encode.py --frames plates:C:/Nerodyn/story-film/player/p1/plates --develop C:/Nerodyn/wt/farm/tools/develop.py --filler C:/Nerodyn/story-film/farm/m2 --meta C:/Nerodyn/story-film/film.meta.json --door C:/Nerodyn/story-film/door-test --count 1152 --out C:/Nerodyn/story-film/player/p1/site/story --work C:/Nerodyn/story-film/player/p1/work "$@"
