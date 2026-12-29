#!/bin/bash
# ab.sh <rounds> <part> <base A> <base B> [CODEC of B]: two builds in turn through the same check; the gaps of each run in a line
cd /c/Nerodyn/wt/story
for i in $(seq 1 $1); do
  for x in A B; do
    [ $x = A ] && b=$3 || b=$4
    l=$(node C:/Nerodyn/story-film/player/harness/load.mjs)
    r=$(CODEC=${5:-h264} node tools/qa/film-player.mjs $b $2 2>&1)
    echo "$x $i  ($l)  $(echo "$r" | grep -o 'others are using [0-9]*%')  $(echo "$r" | grep -o 'p95 [0-9.]*, worst [0-9.]*; over 34 ms: [0-9]*' | tr '\n' '|')  $(echo "$r" | grep -c FAIL) failed"
  done
done
