#!/bin/bash
# the four stretches the film's maker asked for, from the set as it is in the film's folder: every third picture of 30 a second, side by side. strips.sh [names]
cd /c/Nerodyn/wt/farm
export NEWP=C:/Nerodyn/wt/farm/film FILM_STRICT=1
D=C:/Nerodyn/story-film/person/dev O=C:/Nerodyn/story-film/out/person/motion W=/c/Nerodyn/story-film/person/work
run() { n=$1 a=$2 b=$3 p=$4 across=$5
  if [ -z "$ONLY" ] || [[ " $ONLY " == *" $n "* ]]; then
    python tools/bl.py $D/motion.py -- out=$O/set/$n from=$a to=$b every=3 spp=12 h=400 parts=$p < /dev/null > $W/strips-$n.txt 2>&1
    echo "$n $? $(date +%H:%M:%S)" >> $W/strips.txt
    python $D/motion_strip.py $O/set/$n $O/set-$n.png $a $b 3 $across 190 < /dev/null >> $W/strips.txt 2>&1
  fi; }
ONLY="$*"
run 81 81 87.5 hall,board,drive,person 13
run 72 72 80 hall,board,drive,person 13
run 148 148.5 156 hall,board,person 13
run 4 4 10 hall,board,drive,person 13
echo "all done" >> $W/strips.txt
