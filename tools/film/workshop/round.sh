#!/bin/bash
# round.sh <log> <base> <check> ...: one after another. "s:<n>" = story.mjs part n; "p:<part>" = film-player part; "axe:<w>x<h>"; "w:<from>:<to>:<step>" = words
L=$1; B=$2; shift 2
cd /c/Nerodyn/wt/story
: > $L
for c in "$@"; do
  k=${c%%:*}; v=${c#*:}
  echo "=== $c  $(date +%H:%M:%S)  $(node /c/Nerodyn/story-film/player/harness/load.mjs)" >> $L
  case $k in
    s) timeout 240 node tools/qa/story.mjs $B $v >> $L 2>&1 ;;
    p) timeout 400 node tools/qa/film-player.mjs $B $v >> $L 2>&1 ;;
    axe) MSYS_NO_PATHCONV=1 timeout 120 node tools/qa/axe.mjs $B "/story/" ${v%x*} ${v#*x} >> $L 2>&1 ;;
    w) IFS=: read f t s <<< "$v"; FROM=$f TO=$t timeout 600 node tools/qa/story-words.mjs $B 1/1 $s 1440 810 >> $L 2>&1 ;;
  esac
done
echo "=== done $(date +%H:%M:%S)" >> $L
