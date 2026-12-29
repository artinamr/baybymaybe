#!/bin/bash
# arrive.sh [minutes]: what has come in of the final film goes into the one that can be watched (serve.sh 3141); the newest
# preview stands in for the rest. Safe at any time and as often as you like: only what is new is worked on, one at a time,
# behind everything else the machine does. No new cell of 96 pictures is begun after so many minutes (60).
#   FILL=<folder>  the preview (thirty a second, numbered from the film's start, its depth beside)
#   DOOR=, REST=   the lamp's pictures and the sharp stills, if they lie elsewhere (plates:<folder> if they are plates)
S=C:/Nerodyn/story-film
P=$S/player/final
FILL=${FILL:-$S/farm/m2}
[ -z "$DOOR" ] && { DOOR=$S/door-test; [ -d $S/final/door ] && DOOR=$S/final/door; }
[ -z "$REST" ] && [ -d $S/final/rests ] && REST=$S/final/rests
cd /c/Nerodyn/wt/story || exit 1
mkdir -p $P/work $P/site/story
time python -B tools/film/encode.py --frames plates:$S/final/plates --develop C:/Nerodyn/wt/farm/tools/develop.py \
  --filler $FILL --meta $S/film.meta.json --door $DOOR ${REST:+--rest $REST} \
  --minutes ${1:-60} --work $P/work --out $P/site/story "${@:2}"
