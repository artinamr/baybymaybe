#!/bin/bash
# windows.sh <tag> <w,h,dpr> [mobile]: every place with words, in a window of that size, on two sheets (shots/<tag>-A.jpg, -B.jpg)
cd /c/Nerodyn/story-film/player
A="0.32,1.44,2.06,3.2,3.75,4.36,5.34,7.49,8.48,9.2,9.84,10.25,11.6,12.62,13.9,14.88"
B="15.38,17.98,18.45,20.27,21.17,22.15,22.82,23.58,24.43,25.55,26.68,27.76,29.25"
MOBILE=${3:+1} nice -n 10 node harness/page.mjs ${BASE:-http://127.0.0.1:3147} "$A,$B" $2 $1 "freeze=1"
cols=${COLS:-3}; wide=${WIDE:-640}
python -B sheetn.py shots/$1-A.jpg $wide $cols $(for p in ${A//,/ }; do echo shots/$1-$p.jpg; done)
python -B sheetn.py shots/$1-B.jpg $wide $cols $(for p in ${B//,/ }; do echo shots/$1-$p.jpg; done)
