cd /c/Nerodyn/wt/story || exit 1
for i in 1 2 3; do node tools/qa/story-words.mjs http://127.0.0.1:${1:-3143} $i/3 0.2 1440 810 > /c/Nerodyn/story-film/player/words-$i.txt 2>&1; done
date +%T
