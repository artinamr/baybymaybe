#!/bin/bash
# save.sh: copy the player's workshop (the scripts kept outside git) into the repository, and the notes with it.
# Then: node tools/qa/twcheck.mjs, git add -A tools/film/workshop, commit. (On a new machine it goes the other way: copy the folder back to C:/Nerodyn/story-film/player.)
P=/c/Nerodyn/story-film/player
W=/c/Nerodyn/wt/story/tools/film/workshop
mkdir -p "$W"/{harness,m2,g1,door,avif,bench}
find "$W" -type f -delete
cd "$P" || exit 1
# (Not the numbered edits: each was used once, and what it did is in the commits.)
for f in *.py *.mjs *.sh *.ps1; do case $f in edit[0-9]*|notes[0-9]*) ;; *) cp "$f" "$W/";; esac; done
cp clock.json counts.json rests.txt "$W/"
cp harness/*.mjs harness/*.py "$W/harness/"
cp m2/*.py m2/*.sh m2/*.mjs "$W/m2/"
cp g1/*.py g1/*.sh "$W/g1/"
cp door/*.py door/*.sh "$W/door/"
cp avif/*.py avif/*.json "$W/avif/"
cp bench/*.html bench/*.mjs "$W/bench/"
[ -f ../save/player.md ] && cp ../save/player.md "$W/player.md"
# (A script for bash must keep its line ends when it is taken out again on Windows.)
echo '*.sh text eol=lf' > "$W/.gitattributes"
# (Nobody's name in it: a folder of the person who is signed in would carry one.)
grep -rniE --exclude=save.sh "users[/\\\\]+[a-z]|@gmail|@outlook" "$W" && echo "A NAME IN IT: take it out"
echo "$(find "$W" -type f | wc -l) files, $(du -sk "$W" | cut -f1) KB"
