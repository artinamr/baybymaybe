#!/bin/bash
# The whole preview p3 (30 a second) into a film for judging everything on: H.264 in both sizes and HEVC with ten bits.
cd /c/Nerodyn/wt/story
time python -B tools/film/encode.py --quick --fps 30 --gop-h264 24 \
  --frames C:/Nerodyn/story-film/player/p3/c --depth C:/Nerodyn/story-film/player/p3/z \
  --way C:/Nerodyn/story-film/player/p3/way --way-depth C:/Nerodyn/story-film/player/p3/wayz --way-fps 30 \
  --door ${DOOR:-C:/Nerodyn/story-film/door-test} \
  --lamp C:/Nerodyn/story-film/surfaces/rests --lamp-model C:/Nerodyn/wt/farm/tools/handlamp.py \
  --meta C:/Nerodyn/story-film/film.meta.json \
  --out C:/Nerodyn/story-film/player/p3/site/story --work C:/Nerodyn/story-film/player/p3/work \
  --moves C:/Nerodyn/story-film/final/moves --h264 23 --hevc 30 --h264-720 23 --cores 4 \
  --only ${ONLY:-h264,hevc,h264-720,posters,tape} "$@"
