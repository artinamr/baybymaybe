#!/bin/bash
# Plates that carry their own number, through the whole encoder: does every picture keep its own depth, in every stream?
#   p2/enc.sh [streams]
cd /c/Nerodyn/story-film/player
[ -f p2/plates/n00050.z.png ] || { python -B p2/make.py; sleep 95; }  # (a depth picture that has only just been written may not be whole yet)
rm -rf p2/work p2/site
time python -B /c/Nerodyn/wt/story/tools/film/encode.py --frames plates:C:/Nerodyn/story-film/player/p2/plates --develop C:/Nerodyn/wt/farm/tools/develop.py --filler C:/Nerodyn/story-film/farm/m2 --meta C:/Nerodyn/story-film/film.meta.json --count 192 --only ${1:-h264,hevc,av1,h264-720,av1-720} --out C:/Nerodyn/story-film/player/p2/site/story --work C:/Nerodyn/story-film/player/p2/work
python -B p2/check.py C:/Nerodyn/story-film/player/p2/site/story
