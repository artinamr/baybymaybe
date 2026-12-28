#!/bin/bash
# The rough real film with the stand-in way in and start screen, into a scratch folder.
cd /c/Nerodyn/wt/story
OUT=C:/Nerodyn/story-film/player/door/site/story
mkdir -p "$OUT"
time python -B tools/film/encode.py --quick --fps 30 --only h264,posters,tape \
  --frames C:/Nerodyn/story-film/m1/c --depth C:/Nerodyn/story-film/m1/z \
  --meta C:/Nerodyn/story-film/player/door/meta.json \
  --way C:/Nerodyn/story-film/player/door/way --door C:/Nerodyn/story-film/player/door/pics \
  --out "$OUT" --work C:/Nerodyn/story-film/player/m1 "$@"
