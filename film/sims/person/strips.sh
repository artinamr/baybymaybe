#!/bin/bash
# the four stretches the film's maker asked for, from the set as it is in the film's folder: every third picture of 30 a second, side by side. strips.sh TAG [names]
# (TAG: a word for this set, such as the time it was published. motion.py leaves pictures alone that are there already, so every set needs a TAG of its own)
cd /c/Nerodyn/wt/farm
export NEWP=C:/Nerodyn/wt/farm/film FILM_STRICT=1
D=C:/Nerodyn/story-film/person/dev O=C:/Nerodyn/story-film/out/person/motion W=/c/Nerodyn/story-film/person/work
TAG=$1; shift
run() { n=$1 a=$2 b=$3 p=$4 across=$5
  if [ -z "$ONLY" ] || [[ " $ONLY " == *" $n "* ]]; then
    python tools/bl.py $D/motion.py -- out=$O/set/$TAG-$n from=$a to=$b every=3 spp=12 h=480 parts=$p < /dev/null > $W/strips-$n.txt 2>&1
    echo "$TAG-$n $? $(date +%H:%M:%S)" >> $W/strips.txt
    python $D/motion_strip.py $O/set/$TAG-$n $O/set-$TAG-$n.png $a $b 3 $across 190 < /dev/null >> $W/strips.txt 2>&1
  fi; }
ONLY="$*"
run 72 72 80 hall,board,drive,person 13
run 81 81 87.5 hall,board,drive,person 13
run 148 148.5 156 hall,board,person 13
run 4 4 10 hall,board,drive,person 13
echo "$TAG all done" >> $W/strips.txt
