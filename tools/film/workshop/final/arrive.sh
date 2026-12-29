#!/bin/bash
# arrive.sh [minutes]: what has come in of the final film goes into the one that can be watched (serve.sh 3141); the newest
# preview stands in for the rest. Safe at any time and as often as you like: only what is new is worked on, one at a time,
# behind everything else the machine does. No new cell of 96 pictures is begun after so many minutes (60).
#   FILL=<folder>  the preview (thirty a second, numbered from the film's start, its depth beside)
#   DOOR=          the lamp's pictures, if they lie elsewhere than in final/door and final/home/door (plates:<folder> if they are plates)
#   (The sharp stills for the rests are the plates themselves: they come by themselves with their cell.
#   The surfaces for the lamp's light at the night's rests are the studio's, all there already.)
S=C:/Nerodyn/story-film
P=$S/player/final
FILL=${FILL:-$S/farm/p3}
if [ -z "$DOOR" ]; then
  # (The final ones as soon as all 65 are there; they are plates unless they are jpgs. The test's until then.)
  # (They are drawn in two places: gathered here, as links, for each is steadied with the two beside it.)
  DOOR=$S/door-test; D=$P/door
  mkdir -p $D
  for f in $S/final/door $S/final/home/door; do
    for g in $f/[0-9]*.jxl $f/[0-9]*.png; do [ -e "$g" ] && { [ "$g" -ef "$D/${g##*/}" ] || ln -f "$g" "$D/${g##*/}"; }; done
  done
  many() { ls $D 2>/dev/null | grep -E "^[0-9]+\.jxl\$" | wc -l; }
  echo "the start screen's lamp: $(many) of its 65 pictures have come"
  [ $(many) = 65 ] && DOOR=plates:$D
fi
cd /c/Nerodyn/wt/story || exit 1
mkdir -p $P/work $P/site/story
time python -B tools/film/encode.py --frames plates:$S/final/plates --develop C:/Nerodyn/wt/farm/tools/develop.py \
  --filler $FILL --meta $S/film.meta.json --door $DOOR \
  --lamp $S/surfaces/rests --lamp-model C:/Nerodyn/wt/farm/tools/handlamp.py \
  --minutes ${1:-60} --work $P/work --out $P/site/story "${@:2}"
