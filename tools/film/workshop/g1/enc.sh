#!/bin/bash
# The m2 preview at 30 a second with the newer stretches in it (g1/link30.py first), for judging motion.
cd /c/Nerodyn/wt/story
time python -B tools/film/encode.py --quick --fps 30 --gop-h264 24 \
  --frames C:/Nerodyn/story-film/player/g1/all/c --depth C:/Nerodyn/story-film/player/g1/all/z \
  --way C:/Nerodyn/story-film/player/m2/way --way-depth C:/Nerodyn/story-film/player/m2/wayz --way-fps 15 \
  --door C:/Nerodyn/story-film/door-test \
  --meta C:/Nerodyn/story-film/film.meta.json \
  --out C:/Nerodyn/story-film/player/g1/site/story --work C:/Nerodyn/story-film/player/g1/work \
  --only h264,posters,tape "$@"
