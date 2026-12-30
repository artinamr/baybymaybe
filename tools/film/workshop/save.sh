#!/bin/bash
# save.sh: copy the player's workshop (the scripts kept outside git) into the repository, and the notes with it.
# Then: node tools/qa/twcheck.mjs, git add -A tools/film/workshop, commit. (On a new machine it goes the other way: copy the folder back to C:/Nerodyn/story-film/player.)
P=/c/Nerodyn/story-film/player
W=/c/Nerodyn/wt/story/tools/film/workshop
mkdir -p "$W"/{harness,m2,g1,p2,p3,door,avif,bench,ten,final,trial,lamp,t3,between,cells,critic}
find "$W" -type f -delete
cd "$P" || exit 1
# (Not the numbered edits: each was used once, and what it did is in the commits.)
for f in *.py *.mjs *.sh *.ps1; do case $f in edit[0-9]*|fix[0-9]*|notes[0-9]*|docs[0-9]*) ;; *) cp "$f" "$W/";; esac; done
cp clock.json counts.json rests.txt "$W/"
cp harness/*.mjs harness/*.py harness/*.sh "$W/harness/"
cp m2/*.py m2/*.sh m2/*.mjs "$W/m2/"
cp g1/*.py g1/*.sh "$W/g1/"
cp p2/*.py p2/*.sh "$W/p2/"
cp p3/*.py p3/*.sh "$W/p3/"
cp door/*.py door/*.sh "$W/door/"
cp avif/*.py avif/*.json "$W/avif/"
cp bench/*.html bench/*.mjs "$W/bench/"
cp ten/*.py ten/*.mjs ten/*.html "$W/ten/"
cp final/*.sh "$W/final/"
cp lamp/*.mjs lamp/*.py "$W/lamp/"
cp t3/*.py "$W/t3/"
cp between/*.py between/*.mjs between/*.txt "$W/between/"
for f in cells/*.py cells/*.mjs cells/*.sh cells/*.ps1; do cp "$f" "$W/cells/"; done
for f in critic/*.mjs; do cp "$f" "$W/critic/"; done
cp p1/enc.sh "$W/trial/p1-enc.sh"; cp t1/enc.sh "$W/trial/t1-enc.sh"
cp p1/pair.py t1/times.py t1/tapecheck.py hevc/join.py "$W/trial/"
[ -f ../save/player.md ] && cp ../save/player.md "$W/player.md"
# (A script for bash must keep its line ends when it is taken out again on Windows.)
echo '*.sh text eol=lf' > "$W/.gitattributes"
# (Nobody's name in it: a folder of the person who is signed in would carry one.)
grep -rniE --exclude=save.sh "users[/\\\\]+[a-z]|@gmail|@outlook" "$W" && echo "A NAME IN IT: take it out"
echo "$(find "$W" -type f | wc -l) files, $(du -sk "$W" | cut -f1) KB"
