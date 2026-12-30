#!/bin/bash
# tiny.sh [more]: a film of 97 pictures and 24 before them, with the real start screen, out of real plates: every step of the encoder
cd /c/Nerodyn/wt/story
P=C:/Nerodyn/story-film/player/cells
time python -B tools/film/encode.py --frames plates:$P/plates --develop C:/Nerodyn/wt/farm/tools/develop.py --moves $P/moves \
  --meta C:/Nerodyn/story-film/film.meta.json --before 0.4 --count 97 --cores ${CORES:-4} --threads 2 \
  --door plates:C:/Nerodyn/story-film/final/door --door-moves C:/Nerodyn/story-film/final/moves/door --work $P/tiny --out $P/tinysite/story "$@"
