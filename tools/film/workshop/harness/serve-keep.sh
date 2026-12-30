#!/bin/bash
# The newest build with the preview p3, on 3152; browsers may keep what they get (then they also keep a page that was left).
cd /c/Nerodyn/wt/story || exit 1
exec node tools/qa/serve.mjs C:/Nerodyn/story-film/player/demo4 3152 --keep --over C:/Nerodyn/story-film/player/p3/site
