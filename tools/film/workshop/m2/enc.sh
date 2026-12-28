#!/bin/bash
# The m2 preview into a scratch film; then into the page's folder by hand, once it has been looked at.
cd /c/Nerodyn/wt/story
time python -B tools/film/encode.py --quick --fps 15 --gop-h264 12 \
  --frames C:/Nerodyn/story-film/player/m2/c --depth C:/Nerodyn/story-film/player/m2/z \
  --way C:/Nerodyn/story-film/player/m2/way --way-depth C:/Nerodyn/story-film/player/m2/wayz \
  --door C:/Nerodyn/story-film/door-test \
  --meta C:/Nerodyn/story-film/film.meta.json \
  --out C:/Nerodyn/story-film/player/m2/site/story --work C:/Nerodyn/story-film/player/m2/work \
  --only h264,h264-720,posters,tape "$@"
