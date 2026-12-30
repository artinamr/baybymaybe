#!/bin/bash
# run.sh <what to make> [more]: cells out of the forty finished pictures (fake.py), gently
cd /c/Nerodyn/wt/story
P=C:/Nerodyn/story-film/player/cells
time python -B tools/film/encode.py --frames plates:$P/plates --develop C:/Nerodyn/wt/farm/tools/develop.py --moves $P/moves \
  --meta C:/Nerodyn/story-film/film.meta.json --before ${BEFORE:-4} --make "$1" --cores ${CORES:-4} --threads 2 --work $P/work --out $P/site "${@:2}"
