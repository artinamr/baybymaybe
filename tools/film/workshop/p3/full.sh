#!/bin/bash
# p3 whole: the smaller H.264, the plain video in pieces, and the real start screen with its moves. Two cores, low priority.
cd /c/Nerodyn/wt/story
time python -B tools/film/encode.py --quick --fps 30 --gop-h264 24 --quiet \
  --frames C:/Nerodyn/story-film/player/p3/c --depth C:/Nerodyn/story-film/player/p3/z \
  --way C:/Nerodyn/story-film/player/p3/way --way-depth C:/Nerodyn/story-film/player/p3/wayz --way-fps 30 \
  --door plates:C:/Nerodyn/story-film/final/door --door-moves C:/Nerodyn/story-film/final/moves/door --develop C:/Nerodyn/wt/farm/tools/develop.py \
  --lamp C:/Nerodyn/story-film/surfaces/rests --lamp-model C:/Nerodyn/wt/farm/tools/handlamp.py \
  --meta C:/Nerodyn/story-film/film.meta.json \
  --out C:/Nerodyn/story-film/player/p3/site/story --work C:/Nerodyn/story-film/player/p3/work \
  --moves C:/Nerodyn/story-film/final/moves --h264 23 --hevc 30 --h264-720 23 --cores 2 --threads 2 \
  --only h264,hevc,h264-720,posters,tape "$@"
