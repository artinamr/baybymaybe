#!/bin/bash
# 200 pictures of a preview at 30 a second, through every stream: the quick proof that the encoder's way from pictures still works.
cd /c/Nerodyn/story-film/player
time nice -n 15 python -B /c/Nerodyn/wt/story/tools/film/encode.py --fps 30 --frames t1/c --depth t1/z --meta C:/Nerodyn/story-film/film.meta.json --work t1/work --out t1/site/story "$@"
