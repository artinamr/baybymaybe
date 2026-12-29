#!/bin/bash
# publish.sh <site/story folder> : what 3140 shows (the last checked build, demo5) from now on: the newest build (demo4), and this film in public/story.
# (New files first, then film.json, then what is no longer used: a page that is open just then keeps finding its files.)
S=${1:?a folder with film.json, film/ and door/}
P=/c/Nerodyn/story-film/player; T=/c/Nerodyn/wt/story/public/story
[ -f "$S/film.json" ] || { echo "no film.json in $S"; exit 1; }
mkdir -p $T/film $T/door
cp -fl $S/film/* $T/film/ 2>/dev/null || cp -f $S/film/* $T/film/
[ -d "$S/door" ] && { cp -fl $S/door/* $T/door/ 2>/dev/null || cp -f $S/door/* $T/door/; }
cp -f $S/film.json $T/film.json.new && mv -f $T/film.json.new $T/film.json
for f in $T/film/*; do [ -e "$S/film/${f##*/}" ] || rm -f "$f"; done
rm -rf $P/demo5.new && cp -rl $P/demo4 $P/demo5.new && mv $P/demo5 $P/demo5.old && mv $P/demo5.new $P/demo5 && rm -rf $P/demo5.old
echo "3140: build of $(date -r $P/demo5/story/index.html +%T), film $(grep -o '"id":"[^"]*"' $T/film.json | head -1), $(du -sm $T | cut -f1) MB"
