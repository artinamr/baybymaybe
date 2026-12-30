#!/bin/bash
# the cloud job's own command for cell 4, from a folder with the same relative names, gently
cd /c/Nerodyn/story-film/player/cells/cloud
time python -B C:/Nerodyn/wt/story/tools/film/encode.py --frames plates:room/plates --before 4 --meta room/meta.json --work shelf --out room/site --make 4 --moves room/moves --develop C:/Nerodyn/wt/farm/tools/develop.py --threads 2 --cores 2 "$@"
